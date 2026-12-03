import sys, math, random; sys.path.insert(0,'/home/claude/tools')
import anim, sdicons as S
from anim import sparkle
U=S.U; TAU=anim.TAU
ANG=math.radians(-28)            # train climbs up-right
CA,SA=math.cos(ANG),math.sin(ANG)
def P(u,v,ox=72,oy=78):          # u along track, v perpendicular (down = +)
    return (U(ox+u*CA-v*SA), U(oy+u*SA+v*CA))

def express(t):
    im,d=S.canvas()
    # planet: ring outline behind the train
    d.ellipse([U(46),U(18),U(122),U(94)],fill=70)                     # planet, dim disc behind
    d.arc([U(46),U(18),U(122),U(94)],150,330,fill=130,width=U(3))      # lit rim
    # drifting stars
    for i,(sx,sy) in enumerate(((20,24),(40,12),(18,58),(132,104),(110,126),(130,92))):
        k=0.3+0.7*(0.5+0.5*math.sin(TAU*t+i*1.7))
        d.ellipse([U(sx-1.8*k),U(sy-1.8*k),U(sx+1.8*k),U(sy+1.8*k)],fill=int(255*k))
    # cars (back to front), small gaps between
    for a,b in ((-64,-40),(-37,-13)):
        d.polygon([P(a,-7),P(b,-7),P(b,7),P(a,7)],fill=255)
        for w in range(3):
            c=a+4+w*7; d.polygon([P(c,-3),P(c+5,-3),P(c+5,0),P(c,0)],fill=0)
    # locomotive with pointed nose
    d.polygon([P(-12,-9),P(26,-9),P(40,-2),P(40,4),P(26,9),P(-12,9)],fill=255)
    d.polygon([P(18,-6),P(30,-6),P(36,-1),P(18,-1)],fill=0)          # cab window
    # headlight + pulsing beam
    hx,hy=40,-2; k=0.6+0.4*(0.5+0.5*math.sin(TAU*t*2))
    beam=[P(hx,hy),P(hx+24,hy-8*k),P(hx+24,hy+4*k)]
    d.polygon(beam,fill=int(150*k))
    sparkle(d,72+hx*CA-hy*SA,78+hx*SA+hy*CA,9*k+3,thin=0.25)
    return S.finish(im)
