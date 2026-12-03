import sys, math; sys.path.insert(0,'/home/claude/tools')
import anim, sdicons as S
U=S.U; TAU=anim.TAU

def arch(d, x0, x1, ytop, ybot, fill):
    w=x1-x0; d.rectangle([U(x0),U(ytop+w/2),U(x1),U(ybot)],fill=fill)
    d.pieslice([U(x0),U(ytop),U(x1),U(ytop+w)],180,360,fill=fill)

def door(t):     # floating arched door between two pillars; light breathes, clouds drift
    im,d=S.canvas()
    # pillars
    for px in (18,112):
        d.rectangle([U(px),U(30),U(px+14),U(112)],fill=150)
        d.rectangle([U(px-3),U(26),U(px+17),U(32)],fill=170); d.rectangle([U(px-3),U(108),U(px+17),U(114)],fill=170)
    # door frame + inner panel
    arch(d,44,100,22,112,255)
    d.rectangle([U(40),U(48),U(104),U(54)],fill=255)            # shoulder ledge
    k=0.5+0.5*math.sin(TAU*t)
    arch(d,52,92,32,106,int(40+70*k))          # glowing panel breathes
    # mirrored ornament on the panel (vase / hourglass outline)
    half=[(0,44),(7,50),(11,60),(6,70),(3,76),(9,86),(12,96),(0,102)]
    pts=[(72+x,y) for x,y in half]+[(72-x,y) for x,y in reversed(half)]
    d.line([(U(x),U(y)) for x,y in pts],fill=235,width=U(2.2),joint='curve')
    d.polygon([(U(72),U(68)),(U(76),U(73)),(U(72),U(78)),(U(68),U(73))],fill=255)   # small gem in the middle
    # platform
    d.polygon([(U(30),U(112)),(U(114),U(112)),(U(124),U(122)),(U(20),U(122))],fill=220)
    return S.finish(im)
