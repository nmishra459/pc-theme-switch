import sys, math; sys.path.insert(0,'/home/claude/tools')
import anim, sdicons as S
U=S.U; TAU=anim.TAU
from anim import sparkle

def gem(t):          # Genshin A: faceted elemental gem in a ring, a glint sweeps its facets
    im,d=S.canvas()
    d.ellipse([U(16),U(16),U(128),U(128)],fill=255); d.ellipse([U(24),U(24),U(120),U(120)],fill=0)
    top,mid,bot=(72,34),(72,72),(72,112)
    L,R=(44,62),(100,62)
    d.polygon([U(p) if False else (U(p[0]),U(p[1])) for p in (top,R,bot,L)],fill=255)
    # facet lines
    for a,b in ((L,R),(top,mid),(mid,bot)):
        d.line([U(a[0]),U(a[1]),U(b[0]),U(b[1])],fill=0,width=U(3))
    g=(t*1.6)%1
    if g<0.6:
        x=44+56*g/0.6; d.line([U(x),U(40),U(x-14),U(106)],fill=0,width=U(5))
    sparkle(d,106,30,8*(0.4+0.6*(0.5+0.5*math.sin(TAU*t))))
    return S.finish(im)

def wish(t):         # Genshin B: shooting star arcing across, trail fades
    im,d=S.canvas()
    for i in range(14):
        s=(t-i*0.012)%1
        x=20+104*s; y=100-60*math.sin(math.pi*s)
        r=max(1.5,12-i*0.6); c=int(255*(1-i/16))
        d.ellipse([U(x-r),U(y-r),U(x+r),U(y+r)],fill=c)
    s=t%1; x=20+104*s; y=100-60*math.sin(math.pi*s)
    sparkle(d,x,y,22,thin=0.22)
    for (sx,sy,ph) in ((36,40,0),(108,108,2),(64,118,4)):
        sparkle(d,sx,sy,9*(0.3+0.7*(0.5+0.5*math.sin(TAU*t+ph))))
    return S.finish(im)

def train(t):        # HSR A: steam locomotive rolling past stars, puffs drift up
    im,d=S.canvas()
    for i,(sx,sy) in enumerate(((20,30),(60,22),(100,34),(128,18),(40,50))):
        x=(sx-140*t)%150
        d.ellipse([U(x-2),U(sy-2),U(x+2),U(sy+2)],fill=200)
    bob=1.5*math.sin(TAU*t*4)
    y0=70+bob
    d.rounded_rectangle([U(26),U(y0),U(98),U(y0+30)],radius=U(6),fill=255)        # boiler
    d.rectangle([U(80),U(y0-18),U(112),U(y0+30)],fill=255)                       # cab
    d.rectangle([U(86),U(y0-12),U(106),U(y0)],fill=0)                            # window
    d.rectangle([U(38),U(y0-14),U(48),U(y0)],fill=255)                           # chimney
    d.polygon([(U(26),U(y0+30)),(U(12),U(y0+38)),(U(26),U(y0+38))],fill=255)     # cowcatcher
    for wx in (40,64,96):
        d.ellipse([U(wx-9),U(y0+28),U(wx+9),U(y0+46)],fill=255)
        d.ellipse([U(wx-3),U(y0+34),U(wx+3),U(y0+40)],fill=0)
    for k in range(3):
        p=(t+k/3)%1; r=4+8*p; c=int(255*(1-p))
        d.ellipse([U(43-r+10*p),U(y0-18-34*p-r),U(43+r+10*p),U(y0-18-34*p+r)],fill=c)
    return S.finish(im)

def const(t):        # HSR B: constellation path, a light travels star to star
    im,d=S.canvas()
    pts=[(22,104),(48,78),(74,90),(96,56),(122,34)]
    for a,b in zip(pts,pts[1:]):
        d.line([U(a[0]),U(a[1]),U(b[0]),U(b[1])],fill=150,width=U(5))
    for i,(x,y) in enumerate(pts):
        sparkle(d,x,y,11 if i<4 else 20,thin=0.22)
    s=t*(len(pts)-1); i=int(s); f=s-i
    a,b=pts[i],pts[min(i+1,len(pts)-1)]
    x=a[0]+(b[0]-a[0])*f; y=a[1]+(b[1]-a[1])*f
    d.ellipse([U(x-7),U(y-7),U(x+7),U(y+7)],fill=255)
    return S.finish(im)
