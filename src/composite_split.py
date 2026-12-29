from PIL import Image, ImageDraw, ImageFont
import subprocess
W,H=1280,560
def font(s,bold=False):
    p='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc' if bold else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    return ImageFont.truetype(p,s)
segs=[(0.05,0.5,'F#5',0,2),(0.65,1.3,'B5',0,7),(1.5,2.12,'F#5',0,2),(2.62,2.95,'G#4',2,6),(3.0,4.32,'A5',0,5),(4.32,4.7,'G#5',0,4),(4.85,5.07,'F#5',0,2),(5.12,5.45,'E5',0,0),(5.62,5.77,'D5',1,5),(5.77,6.27,'C#5',1,4),(6.35,7.02,'B4',1,2),(7.17,7.42,'C#5',1,4),(7.42,7.82,'D5',1,5),(7.82,8.55,'C#5',1,4),(8.67,9.7,'B4',1,2),(9.87,10.02,'A4',1,0),(10.22,10.4,'D5',1,5),(10.4,12.42,'C#5',1,4),(12.49,13.04,'B4',1,2),(13.22,13.37,'A4',1,0),(13.37,13.84,'A5',0,5),(13.84,14.54,'G#5',0,4),(14.67,15.39,'F#5',0,2),(15.47,15.77,'B5',0,7),(15.89,16.12,'A5',0,5),(16.24,16.49,'E5',0,0),(16.54,16.82,'F#5',0,2),(16.99,17.27,'G#5',0,4),(17.27,17.59,'A5',0,5),(17.72,17.97,'E5',0,0),(18.04,18.34,'C#5',1,4),(18.42,18.69,'B4',1,2),(18.74,19.07,'C#5',1,4),(19.07,19.42,'D5',1,5),(19.54,19.72,'B4',1,2),(20.47,20.69,'E4',2,2),(20.77,21.07,'D4',2,0),(21.19,21.44,'B3',3,4),(21.69,23.86,'A3',3,2),(23.94,24.66,'B3',3,4),(24.86,25.49,'D4',2,0),(25.59,27.01,'C#4',3,6),(27.54,27.96,'D4',2,0),(28.09,28.74,'F#4',2,4),(28.91,30.31,'E4',2,2),(30.44,31.06,'F#4',2,4),(31.31,32.19,'A4',1,0),(32.31,32.59,'G4',2,5),(32.74,32.91,'B4',1,2),(33.11,33.28,'A4',1,0),(33.36,33.63,'G4',2,5),(33.63,33.98,'F#4',2,4),(34.16,34.33,'E4',2,2),(34.43,34.71,'F#4',2,4),(34.71,35.01,'G4',2,5),(35.08,35.41,'A4',1,0),(35.51,35.73,'B4',1,2),(35.88,36.16,'C#5',1,4),(36.16,36.43,'D5',1,5),(36.53,37.46,'E5',0,0)]
strings=[('E',76),('A',69),('D',62),('G',55)]
names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def nname(m): return f"{names[m%12]}{m//12-1}"
finger={1:(1,(66,135,245)),2:(1,(66,135,245)),3:(2,(52,168,83)),4:(2,(52,168,83)),5:(3,(251,188,4)),6:(0,(170,170,170)),7:(4,(234,67,53))}
nut_x=1000; scale=7.2
def x_of_semi(s):
    return nut_x+55 if s==0 else nut_x-328*(1-2**(-s/12))*scale
def draw(cur):
    img=Image.new('RGB',(W,H),(250,247,240)); d=ImageDraw.Draw(img)
    d.text((40,38),'虚拟指板 · 第一把位（与视频同向：右琴枕←左琴桥）',font=font(30,True),fill=(40,30,20),anchor='lm')
    if cur:
        _,_,note,si,s=cur
        fg=finger[s][0] if s else 0
        lab=f'当前音 {note} · {strings[si][0]}弦'+('空弦（推断）' if s==0 else (f'{fg}指' if fg else '指法待确认'))
        d.text((W-40,38),lab,font=font(30,True),fill=(200,40,30),anchor='rm')
    top,bot=110,470
    d.polygon([(nut_x,top+30),(30,top),(30,bot),(nut_x,bot-30)],fill=(45,38,34))
    d.rectangle([nut_x,top+20,nut_x+14,bot-20],fill=(235,225,205))
    d.text((nut_x+7,bot+28),'琴枕',font=font(22),fill=(110,95,80),anchor='mm')
    d.text((90,bot+28),'琴桥方向 ←',font=font(22),fill=(110,95,80),anchor='rm')
    def sy(i,x):
        tt=(nut_x-x)/(nut_x-30); tp=top+30-30*tt; bt=bot-30+30*tt
        return tp+(bt-tp)*(i+0.5)/4
    for i,(sn,midi) in enumerate(strings):
        d.line([(nut_x,sy(i,nut_x)),(30,sy(i,30))],fill=(210,210,215),width=5-i)
        d.text((nut_x+80,sy(i,nut_x)),f'{sn}弦',font=font(26,True),fill=(40,30,20),anchor='lm')
    for s in range(0,8):
        x=x_of_semi(s)
        if s>0: d.line([(x,sy(0,x)-42),(x,sy(3,x)+42)],fill=(90,80,72),width=1)
        for i,(sn,midi) in enumerate(strings):
            y=sy(i,x); r=36
            if s==0: col=(240,240,240); tc=(60,60,60)
            else:
                fg,col=finger[s]; tc=(30,30,30) if col==(251,188,4) else (255,255,255)
            if cur and cur[3]==i and cur[4]==s:
                d.ellipse([x-r-11,y-r-11,x+r+11,y+r+11],outline=(230,30,30),width=7)
            d.ellipse([x-r,y-r,x+r,y+r],fill=col,outline=(255,255,255),width=3)
            d.text((x,y-12),nname(midi+s),font=font(24,True),fill=tc,anchor='mm')
            lab='空弦' if s==0 else (f'{finger[s][0]}指' if finger[s][0] else '待定')
            d.text((x,y+17),lab,font=font(19),fill=tc,anchor='mm')
    d.text((40,H-26),'落点由音频音高+第一把位常见指法推断，空弦/四指与灰色位待老师确认',font=font(21),fill=(130,115,100),anchor='lm')
    return img.tobytes()
cache={}
def frame(cur):
    key=cur[2:] if cur else None
    if key not in cache: cache[key]=draw(cur)
    return cache[key]
dur=39.39; fps=10
out='bottom_strip.mp4'
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-preset','veryfast','-crf','23','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
for k in range(int(dur*fps)):
    t=k/fps
    cur=next((s for s in segs if s[0]<=t<s[1]),None)
    proc.stdin.write(frame(cur))
proc.stdin.close(); proc.wait()
print('bottom done', proc.returncode)
