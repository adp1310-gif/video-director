"""the row becomes a title, the score climbs, the card opens, Submit. r = time in the reference; film time = r + 1.24"""
from lib import *
from s2 import flag,hand
from s4 import badge,I,GRN
K=3.019
LX=[(22.18,150),(22.24,205),(22.32,192),(22.48,187),(22.56,205),(22.68,262),(22.84,256),(23.0,184),(23.24,154),(23.48,142),(23.60,134),(24.0,70),(24.4,-80)]
LY=[(22.18,525),(22.48,517),(22.56,506),(22.68,471),(22.76,400),(22.84,314),(23.0,199),(23.12,164),(23.24,148),(23.48,136),(23.6,130),(24.0,90),(24.4,-60)]
LS=[(22.18,1.10),(22.24,1.05),(22.32,1.01),(22.48,1.0),(22.56,.975),(22.68,.905),(22.76,.76),(22.84,.61),(23.0,.485),(23.12,.44),(23.24,.422),(23.48,.41),(24.4,.44)]
def title(c,r,alpha=1.,b=0):
    sm=(1-pr(r,22.18,22.44))**1.3
    def d(q,sg):
        x,y,s=curve(r,LX),curve(r,LY),curve(r,LS); c.save(); c.translate(x+sg*20*sm*(1-q)*(1 if q<1 else 0),y); c.scale(s,s); badge(c,"F",-sg*20*sm*(1-q)/s if q<1 else 0,0,82,0xFF151515,0xFF1D1D1D); w=235
        for t,col,wg,sz,gap in(("Your team",WHITE,680,112,66),("1,450",WHITE,680,112,44),("+250",lerpc(GRN,0xFF7CF0C0,sm),420,96,0)): 
            c.save(); c.translate(sg*(1-q)*sm*20*((w-900)/900),0); text(c,t,w-82-18,39 if sz>100 else 34,sz,col,"l",wght=wg,**I); c.restore(); w+=width(t,sz,wght=wg,**I)+gap
        c.restore()
    with layer(c,alpha,b):
        if sm>0.02:
            with layer(c,cl(sm*1.3),(4,22*sm+3)): d(1,0); d(1,0)
            for i in range(6): d(i/6,1); d(i/6,-1)
        d(1,0)
@functools.lru_cache(None)
def score():
    """a climb in steps with small shakes on each flat part, 1476 wide, 580 high"""
    rng=np.random.default_rng(11); steps=[(0,.0),(.215,.0),(.225,.22),(.43,.22),(.44,.40),(.64,.40),(.655,.72),(.86,.72),(.872,1.0),(1.0,1.0)]; pts=[]
    for i in range(0,len(steps),2):
        (a,v),(b,_)=steps[i],steps[i+1]; n=13; 
        for j in range(n):
            u=j/(n-1); w=rng.normal(0,.011)+.035*math.sin(u*math.pi*1.1); w=w*(1.8 if i==0 and j in(1,2) else 1); w=[0,.075,-.05][j] if i==0 and j<3 else w; pts.append((a+(b-a)*u,v+w))
    p=skia.Path(); p.moveTo(pts[0][0]*1600,-pts[0][1]*560)
    for x,y in pts[1:]: p.lineTo(x*1600,-y*560)
    p.offset(0,0); m=skia.PathMeasure(p,False); return p,m,m.getLength(),pts
ZC=[(22.60,2.4),(22.68,2.0),(22.76,1.72),(22.84,1.45),(23.0,1.135),(23.12,1.05),(23.24,1.0),(23.48,.965),(23.6,.96),(23.9,.98),(24.12,1.02),(24.24,1.13),(24.40,1.36),(24.64,1.42),(25.4,1.43)]
CX=[(22.60,262),(22.68,248),(22.84,232),(23.0,166),(23.24,139),(23.48,127),(23.6,118),(23.92,60),(24.12,-20),(24.24,-120),(24.40,-330),(24.64,-390),(25.4,-395)]
CYY=[(22.60,960),(22.68,915),(22.84,880),(23.0,872),(23.24,868),(23.48,858),(23.92,850),(24.12,860),(24.40,930),(24.96,925),(25.08,870),(25.2,775),(25.32,610),(25.44,300)]
def chart(c,r,al=1.,b=0.):
    if r<22.62: return
    p,m,L,pts=score(); u=curve(r,[(22.61,0),(22.68,.055),(22.76,.12),(22.84,.225),(22.92,.43),(23.0,.65),(23.08,.78),(23.24,.91),(23.48,1)]); x=curve(r,CX); y=curve(r,CYY); z=curve(r,ZC)
    # u is a share of the width: find the matching length
    lo,hi=0,L
    for _ in range(18):
        k=(lo+hi)/2; lo,hi=(k,hi) if m.getPosTan(k)[0].x()<u*1600 else (lo,k)
    q=skia.Path(); m.getSegment(0,hi,q,True); e=m.getPosTan(hi)[0]; f=skia.Path(q); f.lineTo(e.x(),260); f.lineTo(0,260); f.close(); c.save(); c.translate(x,y); c.scale(z,z)
    with layer(c,al,b):
        glow=skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(max(180,e.x()*.62),-150*u),420+900*u,[0x3A1B49C8,0x161B49C8,0x001B49C8],[0,.5,1])); c.drawRect(skia.Rect.MakeLTRB(-900,-1400,3000,1300),glow)
        c.drawPath(f,skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeLinear([skia.Point(0,-560*u-60),skia.Point(0,150)],[0xD01E48C4,0x001E48C4])))
        c.drawPath(q,P(0xFF2B6BFF,.75,14,stroke=15)); c.drawPath(q,P(0xFF3F86FF,.9,4,stroke=8)); c.drawPath(q,P(0xFF77B2FF,stroke=4.4))
        a=pr(r,23.02,23.30)
        if a>0:
            for i in range(6): text(c,f"{400+i*210:,}",1718,14-i*112,22,0xFF5E5E5E,"r",wght=400,alpha=a,**I)
            c.drawLine(0,-222,1600,-222,P(0xFF2A2A2A,a*.7,stroke=1.4))
    c.restore()
SC=[(23.54,.78),(23.60,.818),(23.72,.918),(23.84,.952),(23.92,.964),(24.12,1.0),(24.18,1.045),(24.24,1.129),(24.32,1.28),(24.40,1.382),(24.52,1.42),(24.64,1.436),(24.84,1.443),(25.4,1.45)]
BY=[(23.54,262),(23.60,266),(23.72,278),(23.92,282),(24.12,283),(24.18,281),(24.24,273),(24.32,262),(24.40,255),(24.64,252),(24.84,250),(24.96,243),(25.02,235),(25.08,224),(25.20,192),(25.32,133),(25.38,70),(25.44,-24),(25.5,-160)]
OP=[(23.54,.40),(23.60,.60),(23.66,.735),(23.72,.84),(23.84,.93),(23.92,.957),(24.10,1)]
CK=24.76; FL="flag{it_was_fine}"
def cardc(c,r):
    s=curve(r,SC)*K; by=curve(r,BY)*K; op=curve(r,OP); a=pr(r,23.52,23.58); X=960; b=curve(r,[(25.12,0),(25.20,2.4),(25.32,9),(25.44,17)]); out_=1-pr(r,25.28,25.5)
    g=curve(r,[(CK,0),(24.84,1),(24.96,.80),(25.08,.42),(25.2,0)]); tl=lambda t0:pr(r,t0,t0+.12)
    gd=curve(r,[(23.54,1),(24.12,.9),(24.4,.62),(25.0,.52),(25.2,.36),(25.44,.25)])
    with layer(c,a*out_,b):
        c.save(); c.translate(X,by); c.scale(s,s); c.translate(-140,-244)
        cy0=136-136*op; h=272*op; box=rrect(0,cy0,280,h,8)
        for sp,bl,al,col in((14,40,.50*gd,0xFF173A9C),(2,14,.40*gd,0xFF1F48C0)): c.drawRRect(rrect(-sp,cy0-sp*.4,280+2*sp,h+2*sp,18),P(col,al,bl))
        if g>0: c.drawRRect(rrect(40,cy0+h-14,200,34,18),P(0xFF23B044,.6*g,16))
        c.drawRRect(box,P(0xFF0B0B0B)); c.save(); c.clipRRect(box,True)
        c.drawRect(skia.Rect.MakeWH(280,272),skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(100,125),110,[0x28204CD0,0x00204CD0])))
        q=tl(23.62); c.drawRRect(rrect(15,14,251,30,4),P(0xFF161616,q)); c.drawRRect(rrect(18,17,123,24,3),P(0xFF3A3A3A,q)); text(c,"I found it",79,32.4,9.6,0xFF5FCB4E,wght=520,alpha=q,**I); text(c,"I’m stuck",202,32.4,9.6,0xFF8A8A8A,wght=460,alpha=q,**I)
        q=tl(23.66); text(c,"What did you find?",15,66,8.4,0xFFBDBDBD,"l",wght=460,alpha=q,**I); text(c,"Round 2",266,66,8.4,0xFF858585,"r",wght=420,alpha=q,**I)
        c.drawRRect(rrect(15,75,251,31,4),P(0xFF050505)); c.drawRRect(rrect(15,75,251,31,4),P(0xFF242424,stroke=.8)); n=int(curve(r,[(23.62,0),(23.72,3),(23.92,9),(24.12,14),(24.24,16),(24.36,17)])); x,w=text(c,FL[:n] or " ",31,94.6,11.4,0xFFD8D8D8,"l",wght=430,**I); 
        if n and r<24.5: c.drawRect(skia.Rect.MakeXYWH(x+w+1.5,84,1,13),P(0xFF4A8CFF))
        text(c,"FLAG",258,93.4,7.6,0xFFCFCFCF,"r",wght=600,alpha=tl(23.66),**I)
        v=curve(r,[(23.60,0),(23.72,.36),(23.92,.76),(24.12,.93),(24.24,.98),(24.4,1)]); c.drawRRect(rrect(15,122.8,251,4.6,2.3),P(0xFF262626)); e=15+251*v
        if v>0: c.drawRRect(rrect(15,121,max(3,251*v),8,4),P(0xFF1E6CFF,.8,5)); c.drawRRect(rrect(15,122.8,max(3,251*v),4.6,2.3),P(0xFF3C98F4))
        c.drawCircle(min(e,263),125.1,5.4,P(0xFFECECEC))
        for i,t in enumerate(("Not sure","","","","Very sure")): 
            if t: text(c,t,[15,0,0,0,266][i],147.6,8,0xFF7C7C7C,"l" if i==0 else "r",wght=420,**I)
        q=tl(23.64)
        for i in range(63): c.drawLine(15+i*4,166.5,17+i*4,166.5,P(0xFF333333,q,stroke=.8,cap=False))
        if g>0: gg=skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(140,246),120,[0x9022A02E,0x3022A02E,0x0022A02E],[0,.5,1])); gg.setAlphaf(g); c.drawRect(skia.Rect.MakeWH(280,272),gg)
        q=tl(23.68)
        for y,l,m in((189.6,"This one is worth","250"),(211.4,"Your score","1,450")): text(c,l,15,y,9.4,0xFFD2D2D2,"l",wght=420,alpha=q,**I); text(c,m,267,y+.6,9.4,WHITE,"r",wght=680,alpha=q,**I)
        k=curve(r,[(CK-.03,1),(24.80,.955),(24.84,.938),(24.96,.957),(25.08,.985),(25.18,1)]) if r>24.7 else 1; c.save(); c.translate(140,244); c.scale(k,k); rr=rrect(-125.5,-15,251,30,5); c.drawRRect(rr,P(lerpc(0xFF1C1C1C,0xFF2A2A2A,pr(r,25.0,25.2)),q))
        if r>CK and g>0: c.save(); c.clipRRect(rr,True); rad=curve(r,[(CK,8),(24.84,98),(24.96,185),(25.08,330)]); gp=skia.Paint(Shader=skia.GradientShader.MakeRadial(skia.Point(0,0),rad,[0xFF3BD043,0xFF34C03C,0x0034C03C],[0,.55,1])); gp.setAlphaf(cl(g*1.12)); c.drawRect(skia.Rect.MakeLTRB(-130,-20,130,20),gp); c.restore()
        c.drawRRect(rr,P(0xFF3B3B3B,q,stroke=.9)); text(c,"Submit",0,3.6,10.4,lerpc(0xFFBDBDBD,0xFFF2FFF0,g),wght=460,alpha=q,**I); c.restore(); c.restore(); c.restore()
def scene_in(c,r):
    d=pr(r,23.50,23.76); al=mix(1,.52,d)*(1-pr(r,25.2,25.46)); b=curve(r,[(23.50,0),(23.60,2.2),(23.72,6),(23.92,8.5),(24.4,11)])
    chart(c,r,al,b); 
    if r<24.36: title(c,r,mix(1,.40,d)*(1-pr(r,24.1,24.34)),b)
    if r>23.52: cardc(c,r)
    if 24.06<r<25.32:
        x=curve(r,[(24.06,370),(24.12,368),(24.24,366),(24.40,372),(24.64,374),(24.84,363),(25.08,366),(25.2,371),(25.3,376)])*K; y=curve(r,[(24.06,382),(24.12,355),(24.24,300),(24.32,262),(24.40,246),(24.64,235),(24.76,234),(24.84,243),(24.96,230),(25.08,213),(25.20,189),(25.3,160)])*K; hand(c,x,y,curve(r,[(24.06,150),(24.24,164),(24.40,250),(24.72,262),(24.84,192),(25.0,186),(25.10,172),(25.20,108),(25.3,6)]),curve(r,[(24.06,-20),(24.3,-10),(24.5,-6)]),fold=curve(r,[(24.06,.7),(24.3,.95),(24.4,1)]))
def scene(c,T): scene_in(c,round(T-1.24,3))
