"""逆向验证：落指标记 -> 逆向生成乐曲 -> 与原谱对照。

原则见 docs/逆向验证原则.md：先盲重构、再对照；差异即误差清单。
输入音段格式（JSON 列表）：[{"start":0.05,"end":0.5,"note":"F#5","string":"E","finger":1}, ...]
原谱格式相同（note/start/end 必填，string/finger 可选）。
用法：python reverse_verify.py segments.json [score.json] [--midi out.mid]
无原谱时只生成逆向乐曲（MIDI + 音符清单），不做对照、不臆测对错。
"""
import json, sys, math

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

def note_to_midi(note):
    name = note.rstrip('0123456789')
    octave = int(note[len(name):])
    return NAMES.index(name) + (octave + 1) * 12

def write_midi(segments, path, bpm=100):
    """极简 MIDI 写出（单轨，无第三方依赖）。"""
    def vlq(n):
        out = [n & 0x7F]; n >>= 7
        while n: out.insert(0, (n & 0x7F) | 0x80); n >>= 7
        return bytes(out)
    tpq = 480; sec_per_tick = 60 / bpm / tpq
    events = []
    for s in segments:
        m = note_to_midi(s['note'])
        events.append((int(s['start'] / sec_per_tick), 0x90, m, 80))
        events.append((int(s['end'] / sec_per_tick), 0x80, m, 0))
    events.sort(key=lambda e: (e[0], e[1]))
    track = b''; last = 0
    for tick, status, note, vel in events:
        track += vlq(tick - last) + bytes([status, note, vel]); last = tick
    track += vlq(0) + b'\xFF\x2F\x00'
    header = b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + (1).to_bytes(2, 'big') + tpq.to_bytes(2, 'big')
    with open(path, 'wb') as f:
        f.write(header + b'MTrk' + len(track).to_bytes(4, 'big') + track)

def compare(segments, score):
    """逐音对齐（按顺序），返回误差清单。盲重构在前，对照在后。"""
    errors = []
    for i in range(max(len(segments), len(score))):
        if i >= len(segments):
            errors.append(f"漏音 #{i+1}: 原谱 {score[i]['note']} @{score[i]['start']:.2f}s 未识别")
        elif i >= len(score):
            errors.append(f"多写 #{i+1}: 识别 {segments[i]['note']} @{segments[i]['start']:.2f}s 原谱无")
        else:
            a, b = segments[i], score[i]
            if a['note'] != b['note']:
                dm = note_to_midi(a['note']) - note_to_midi(b['note'])
                kind = '八度错误' if abs(dm) % 12 == 0 and dm != 0 else '音高错误'
                errors.append(f"{kind} #{i+1}: 识别 {a['note']} vs 原谱 {b['note']} @{b['start']:.2f}s")
            if 'string' in b and a.get('string') not in (None, b['string']):
                errors.append(f"弦位推断错 #{i+1}: {a['note']} 识别 {a.get('string')}弦 vs 原谱 {b['string']}弦")
            if 'finger' in b and a.get('finger') not in (None, b['finger']):
                errors.append(f"指法推断错 #{i+1}: {a['note']} 识别 {a.get('finger')}指 vs 原谱 {b['finger']}指")
    aligned = sum(1 for a, b in zip(segments, score) if a['note'] == b['note'])
    return aligned, errors

if __name__ == '__main__':
    segs = json.load(open(sys.argv[1], encoding='utf-8'))
    midi_path = 'reverse_generated.mid'
    if '--midi' in sys.argv: midi_path = sys.argv[sys.argv.index('--midi') + 1]
    write_midi(segs, midi_path)
    print(f"逆向乐曲已生成: {midi_path}（{len(segs)} 个音）")
    print('音符序列:', ' '.join(s['note'] for s in segs))
    score_path = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
    if score_path:
        score = json.load(open(score_path, encoding='utf-8'))
        aligned, errors = compare(segs, score)
        print(f"对齐 {aligned}/{len(score)}，误差 {len(errors)} 处:")
        for e in errors: print(' -', e)
    else:
        print('未提供原谱：只做盲重构，不做对照结论。')
