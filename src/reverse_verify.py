"""逆向验证 v2：落指标记 -> 逆向生成乐曲 -> 与原谱对照。

原则见 docs/逆向验证原则.md。v2 按 Gemini+GPT 评审（2026-12-29/30）修改：
- MIDI 写入 Tempo Meta Event，时间与计算一致；保留绝对时间。
- 动态规划序列对齐（编辑距离），漏音/多音不再连锁错位。
- 音名支持降号与等音异名（Bb == A# 按 MIDI 号比较）。
- 弦位/指法分开统计：推断错误 / 未推断（覆盖不足）/ 未验证，不虚高准确率。
- 输入校验：负时间、end<=start、空输入直接报错，不静默通过。
输入 JSON：[{"start":0.05,"end":0.5,"note":"F#5","string":"E","finger":1,
             "confidence":0.92,"status":"recognized"}, ...]
用法：python reverse_verify.py segments.json [score.json] [--midi out.mid] [--bpm 100]
无原谱时只盲重构，不宣称识别准确。
"""
import argparse, json, sys

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FLAT = {'Db': 'C#', 'Eb': 'D#', 'Gb': 'F#', 'Ab': 'G#', 'Bb': 'A#'}

def note_to_midi(note):
    name = note.rstrip('0123456789')
    octave = int(note[len(name):])
    name = FLAT.get(name, name)
    if name not in NAMES:
        raise ValueError(f'无法解析音名: {note}')
    return NAMES.index(name) + (octave + 1) * 12

def validate(segs, label):
    if not segs:
        raise ValueError(f'{label}为空输入')
    for i, s in enumerate(segs):
        if s['start'] < 0 or s['end'] <= s['start']:
            raise ValueError(f'{label}第{i+1}段 时间非法: {s["start"]}..{s["end"]}')
        note_to_midi(s['note'])

def write_midi(segments, path, bpm=100):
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
    us_per_beat = int(60_000_000 / bpm)
    track = vlq(0) + b'\xFF\x51\x03' + us_per_beat.to_bytes(3, 'big')  # Tempo Meta Event
    last = 0
    for tick, status, note, vel in events:
        track += vlq(tick - last) + bytes([status, note, vel]); last = tick
    track += vlq(0) + b'\xFF\x2F\x00'
    header = b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + (1).to_bytes(2, 'big') + tpq.to_bytes(2, 'big')
    with open(path, 'wb') as f:
        f.write(header + b'MTrk' + len(track).to_bytes(4, 'big') + track)

def align(segments, score):
    """动态规划对齐：返回 [(seg或None, score或None), ...]，允许漏音/多音。"""
    n, m = len(segments), len(score)
    INF = float('inf')
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if dp[i][j] == INF: continue
            if i < n and j < m:
                same = note_to_midi(segments[i]['note']) == note_to_midi(score[j]['note'])
                dp[i+1][j+1] = min(dp[i+1][j+1], dp[i][j] + (0 if same else 1))
            if i < n: dp[i+1][j] = min(dp[i+1][j], dp[i][j] + 1)   # 多写
            if j < m: dp[i][j+1] = min(dp[i][j+1], dp[i][j] + 1)   # 漏音
    pairs, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            same = note_to_midi(segments[i-1]['note']) == note_to_midi(score[j-1]['note'])
            if dp[i][j] == dp[i-1][j-1] + (0 if same else 1):
                pairs.append((segments[i-1], score[j-1])); i -= 1; j -= 1; continue
        if i > 0 and dp[i][j] == dp[i-1][j] + 1:
            pairs.append((segments[i-1], None)); i -= 1; continue
        pairs.append((None, score[j-1])); j -= 1
    return pairs[::-1]

def compare(segments, score):
    errors, aligned = [], 0
    cov = {'string_checked': 0, 'string_unknown': 0, 'finger_checked': 0, 'finger_unknown': 0}
    onset_err = []
    for a, b in align(segments, score):
        if a is None:
            errors.append(f"漏音: 原谱 {b['note']} @{b['start']:.2f}s 未识别"); continue
        if b is None:
            errors.append(f"多写: 识别 {a['note']} @{a['start']:.2f}s 原谱无"); continue
        if note_to_midi(a['note']) == note_to_midi(b['note']):
            aligned += 1
        else:
            dm = note_to_midi(a['note']) - note_to_midi(b['note'])
            kind = '八度错误' if dm % 12 == 0 else '音高错误'
            errors.append(f"{kind}: 识别 {a['note']} vs 原谱 {b['note']} @{b['start']:.2f}s")
        onset_err.append(abs(a['start'] - b['start']))
        for field in ('string', 'finger'):
            if field not in b: continue
            if a.get(field) is None:
                cov[field + '_unknown'] += 1
            else:
                cov[field + '_checked'] += 1
                if a[field] != b[field]:
                    errors.append(f"{'弦位' if field=='string' else '指法'}推断错: {b['note']} 识别 {a[field]} vs 原谱 {b[field]} @{b['start']:.2f}s")
    return aligned, errors, cov, onset_err

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('segments'); ap.add_argument('score', nargs='?')
    ap.add_argument('--midi', default='reverse_generated.mid'); ap.add_argument('--bpm', type=float, default=100)
    args = ap.parse_args()
    segs = json.load(open(args.segments, encoding='utf-8'))
    validate(segs, '识别音段')
    write_midi(segs, args.midi, args.bpm)
    print(f"逆向乐曲已生成: {args.midi}（{len(segs)} 个音，{args.bpm:g} BPM，含速度事件）")
    print('音符序列:', ' '.join(s['note'] for s in segs))
    if args.score:
        score = json.load(open(args.score, encoding='utf-8'))
        validate(score, '原谱')
        aligned, errors, cov, onset = compare(segs, score)
        print(f"对齐 {aligned}/{len(score)}，误差 {len(errors)} 处:")
        for e in errors: print(' -', e)
        if onset: print(f"起音时间偏差 平均 {sum(onset)/len(onset)*1000:.0f}ms 最大 {max(onset)*1000:.0f}ms")
        print(f"弦位 已核 {cov['string_checked']} 未推断 {cov['string_unknown']}；"
              f"指法 已核 {cov['finger_checked']} 未推断 {cov['finger_unknown']}（未推断不计入正确）")
    else:
        print('未提供原谱：只做盲重构，能证明可重构，不能证明识别准确。')
