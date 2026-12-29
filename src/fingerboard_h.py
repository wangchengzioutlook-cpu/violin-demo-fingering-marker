from PIL import Image, ImageDraw, ImageFont
W,H=1920,900
img=Image.new('RGB',(W,H),(250,247,240)); d=ImageDraw.Draw(img)
def font(s,bold=False):
    p='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc' if bold else '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    return ImageFont.truetype(p,s)
d.text((60,48),'小提琴虚拟指板图 · 第一把位（横版）',font=font(40,True),fill=(40,30,20),anchor='lm')
d.text((60,98),'左琴枕 → 右琴桥 · 上 E 弦下 G 弦 · 位置按弦长 328mm 公式计算',font=font(24),fill=(110,95,80),anchor='lm')
# board trapezoid: nut left narrow, bridge right wider
nut_x,bridge_x=260,1780
nut_top,nut_bot=300,620
br_top,br_bot=210,710
d.polygon([(nut_x,nut_top),(bridge_x,br_top),(bridge_x,br_bot),(nut_x,nut_bot)],fill=(45,38,34))
d.rectangle([nut_x-16,nut_top-10,nut_x+2,nut_bot+10],fill=(235,225,205))
d.text((nut_x-8,nut_bot+42),'琴枕',font=font(24),fill=(110,95,80),anchor='mm')
d.line([(bridge_x,br_top-14),(bridge_x,br_bot+14)],fill=(160,120,80),width=6)
d.text((bridge_x,br_bot+42),'琴桥',font=font(24),fill=(110,95,80),anchor='mm')
strings=[('E',76),('A',69),('D',62),('G',55)]  # top to bottom
names=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def nname(m): return f"{names[m%12]}{m//12-1}"
def sy(i,x):
    t=(x-nut_x)/(bridge_x-nut_x)
    top=nut_top+(br_top-nut_top)*t; bot=nut_bot+(br_bot-nut_bot)*t
    return top+(bot-top)*(i+0.5)/4
L=328.0
def x_of_semi(s):
    dist=L*(1-2**(-s/12))
    return nut_x+(bridge_x-nut_x)*dist/L, dist
finger={1:(1,(66,135,245)),2:(1,(66,135,245)),3:(2,(52,168,83)),4:(2,(52,168,83)),5:(3,(251,188,4)),6:(0,(170,170,170)),7:(4,(234,67,53))}
for i,(sn,midi) in enumerate(strings):
    d.line([(nut_x,sy(i,nut_x)),(bridge_x,sy(i,bridge_x))],fill=(210,210,215),width=6-i)
    d.text((nut_x-70,sy(i,nut_x)),f'{sn}弦 {nname(midi)}',font=font(28,True),fill=(40,30,20),anchor='rm')
for s in range(1,8):
    x,dist=x_of_semi(s)
    t=(x-nut_x)/(bridge_x-nut_x)
    top=nut_top+(br_top-nut_top)*t; bot=nut_bot+(br_bot-nut_bot)*t
    d.line([(x,top),(x,bot)],fill=(90,80,72),width=1)
    d.text((x,bot+42),f'{dist:.0f}mm',font=font(21),fill=(130,115,100),anchor='mm')
    fg,col=finger[s]
    for i,(sn,midi) in enumerate(strings):
        y=sy(i,x); r=40
        d.ellipse([x-r,y-r,x+r,y+r],fill=col,outline=(255,255,255),width=3)
        tc=(30,30,30) if col==(251,188,4) else (255,255,255)
        d.text((x,y-13),nname(midi+s),font=font(26,True),fill=tc,anchor='mm')
        d.text((x,y+19),f'{fg}指' if fg else '待定',font=font(20),fill=tc,anchor='mm')
ly=838; x=60
for label,col in [('1指',(66,135,245)),('2指',(52,168,83)),('3指',(251,188,4)),('4指',(234,67,53)),('指法待老师定',(170,170,170))]:
    d.ellipse([x,ly-16,x+32,ly+16],fill=col)
    d.text((x+42,ly),label,font=font(24),fill=(40,30,20),anchor='lm')
    x+=42+len(label)*26+40
d.text((W-60,ly),'手指为常见指法，实际以老师为准',font=font(23),fill=(130,115,100),anchor='rm')
out='fingerboard_h.png'
img.save(out); print(out)
