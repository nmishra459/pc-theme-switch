import sys, math; sys.path.insert(0,'/home/claude/tools')
import anim, sdicons as S
from sdtheme import colors
U=S.U; TAU=anim.TAU

def tv(t):        # retro CRT TV, scanline rolls down the screen
    im,d=S.canvas()
    d.line([U(58),U(40),U(44),U(18)],fill=255,width=U(5)); d.line([U(86),U(40),U(100),U(18)],fill=255,width=U(5))
    d.ellipse([U(40),U(14),U(48),U(22)],fill=255); d.ellipse([U(96),U(14),U(104),U(22)],fill=255)
    d.rounded_rectangle([U(20),U(40),U(124),U(118)],radius=U(14),fill=255)
    d.rounded_rectangle([U(30),U(49),U(98),U(109)],radius=U(10),fill=0)
    y=49+((t*60)%60)
    d.rectangle([U(32),U(y),U(96),U(min(y+5,108))],fill=170)
    for k in range(3):
        yy=60+k*16; d.rectangle([U(38),U(yy),U(38+20+((k*23+int(t*N3))%30)),U(yy+3)],fill=90)
    d.ellipse([U(105),U(56),U(117),U(68)],fill=0); d.ellipse([U(105),U(76),U(117),U(88)],fill=0)
    d.rectangle([U(34),U(118),U(46),U(126)],fill=255); d.rectangle([U(98),U(118),U(110),U(126)],fill=255)
    return S.finish(im)
N3=12

def vhs(t):       # cassette tape, reels spin
    im,d=S.canvas()
    d.rounded_rectangle([U(14),U(36),U(130),U(108)],radius=U(8),fill=255)
    d.rounded_rectangle([U(30),U(48),U(114),U(84)],radius=U(16),fill=0)
    for cx in (50,94):
        d.ellipse([U(cx-13),U(66-13),U(cx+13),U(66+13)],fill=255)
        d.ellipse([U(cx-5),U(61),U(cx+5),U(71)],fill=0)
        for k in range(3):
            a=TAU*(t+k/3)
            d.line([U(cx),U(66),U(cx+10*math.cos(a)),U(66+10*math.sin(a))],fill=0,width=U(3))
    d.polygon([(U(44),U(108)),(U(52),U(94)),(U(92),U(94)),(U(100),U(108))],fill=0)
    return S.finish(im)

def bolt(t):      # zig-zag energy bolt inside a ring, ring segment orbits
    im,d=S.canvas()
    d.ellipse([U(18),U(18),U(126),U(126)],fill=255); d.ellipse([U(27),U(27),U(117),U(117)],fill=0)
    a=360*t; d.arc([U(14),U(14),U(130),U(130)],a,a+40,fill=255,width=U(4))
    k=1+0.04*math.sin(TAU*t*2)
    pts=[(80,30),(48,78),(70,78),(60,114),(98,62),(75,62),(88,30)]
    d.polygon([(U(72+(x-72)*k),U(72+(y-72)*k)) for x,y in pts],fill=255)
    return S.finish(im)
