"""the flag, You built it, the button, the 3D app, You shipped it. r = time in the reference; film time = r + 1.24"""
from lib import *
B=dict(font="Bold",track=-.006)
FL=[("M",27,12),("C",45,0,62,24,94,10),("C",97,9,98,11,98,14),("L",98,66),("C",98,69,97,71,94,72),("C",62,86,45,62,27,74),("Z",)]
def flagpath():
    p=skia.Path(); p.addRRect(rrect(6,2,15,126,7.5))
    for k in FL:
        if k[0]=="M": p.moveTo(*k[1:])
        elif k[0]=="L": p.lineTo(*k[1:])
        elif k[0]=="C": p.cubicTo(*k[1:])
        else: p.close()
    return p
FLAG=flagpath()
def flag(c,x,y,h,color=RED,alpha=1.,blur=0,paint=None):
    s=h/130; c.save(); c.translate(x,y); c.scale(s,s); c.translate(-52,-65); c.drawPath(FLAG,paint or P(color,alpha,blur/s if blur else 0)); c.restore()
FH=[(5.24,300),(5.28,250),(5.32,216),(5.36,200),(5.40,192),(5.48,187),(5.54,187),(5.60,204),(5.64,262),(5.68,470),(5.72,2600)]
def logo(c,r):
    c.clear(BG); h=curve(r,FH); w=1-pr(r,5.27,5.34); col=lerpc(RED,0xFFFFFFFF,w)
    if w>0: flag(c,960,540,h,0xFFFFD9D0,.9*w,34); flag(c,960,540,h,0xFFFFFFFF,.8*w,12)
    if r>5.6: [flag(c,960,540,curve(r-.03*i/5,FH),col) for i in range(5,-1,-1)]
    else: flag(c,960,540,h,col)
# ---- You built it
def wordx(words,size): 
    out=[];x=0
    for w in words: out.append(x); x+=width(w,size,**B)+.235*size
    return out,x-.235*size
YB=["You","built","it"]; S0=247.
def built_words(c,q,size,x0,base,color=WHITE):
    xs,_=wordx(YB,size)
    for w,x in zip(YB,xs): text(c,w,x0+x,base,size,color,"l",**B)
def built_in(c,r):
    """each word arrives from below left with a solid stepped trail, red first, then white"""
    red=r<5.79
    c.clear(RED if red else BG); q_=1+.016*max(0,r-5.9); c.translate(960,540); c.scale(q_,q_); c.translate(-960,-540); xs,tot=wordx(YB,S0); X=960-tot/2
    if red:
        k=r>5.74; text(c,"You",X+[208,130][k],[690,684][k]-4,S0*[.74,.92][k],WHITE,"l",**B); return
    sp=[(5.70,5.80),(5.755,5.90),(5.835,5.98)]
    for j in (2,1,0):
        t0,tw=sp[j]; col=WHITE if r>=tw+.01 or j==0 else RED
        if r<t0: continue
        def one(q,j=j,t0=t0):
            q=max(q,t0)
            u=xout(pr(q,t0,t0+.62)); dy=(1-u)*[110,130,150][j]; dx=(1-u)*[150,4,-10][j]; z=mix(.86,1,u); L=0
            for i,(ch,p,x,a) in enumerate(shape(YB[j],"Bold",-.006)[0]):
                ui=xout(pr(q,t0+i*.018,t0+.62+i*.018)); c.save(); c.translate(X+xs[j]+dx+x*S0*z,640+dy+(1-ui)*9*(i+1)); c.rotate((1-ui)*-4); c.scale(S0*z,S0*z); c.drawPath(p,P(col)); c.restore()
        if r<6.2: [one(r-.052*i/7) for i in range(7,-1,-1)]
        else: one(r)
# one long camera move: scale and left edge of the words, measured
ZB=[(6.32,.908),(6.48,.908)]
XL=[(6.50,330),(6.56,326),(6.64,316),(6.72,300),(6.80,274),(6.84,254),(6.88,222)]
def cam(r):
    """scale of the words, their left edge, scale of the button"""
    if r<6.90: return (.972*(1+.012*pr(r,6.5,6.9)) if r>=6.50 else .908*(1+.03*(r-6.32))),(curve(r,XL) if r>=6.50 else 960-S0*.908*(1+.03*(r-6.32))*wordx(YB,1)[1]/2)
    k=curve(r,[(6.92,1.66),(7.0,1.72),(7.2,1.765),(7.7,1.79)]); tot=wordx(YB,S0*k)[1]
    right=curve(r,[(6.92,1010),(6.96,890),(7.04,775),(7.12,715),(7.2,683),(7.4,647),(7.7,618)]); return k,right-tot
def hand(c,x,y,s,rot=0,alpha=1.,fold=1.):
    """the pointing hand of the reference: white, thick black outline; (x,y) = the finger tip, s = height"""
    p=skia.Path(); p.moveTo(32,4); p.cubicTo(38,1,45,5,46,12); p.lineTo(52,50); p.cubicTo(55,43,65,44,67,51); p.cubicTo(70,45,79,46,81,53); p.cubicTo(84,48,92,49,94,56); p.cubicTo(100,70,103,84,98,98); p.cubicTo(93,113,78,121,64,120); p.cubicTo(48,119,40,110,32,97); p.lineTo(8,64); p.cubicTo(3,56,12,47,20,53); p.lineTo(33,66); p.lineTo(26,14); p.cubicTo(25,9,28,5,32,4); p.close()
    k=s/120; c.save(); c.translate(x,y); c.rotate(rot); c.scale(k,k*fold); c.translate(-33,-3)
    with layer(c,alpha):
        q=P(0xFF000000,stroke=17); c.save(); c.translate(1,5); c.drawPath(p,q); c.restore(); c.drawPath(p,P(0xFF000000,stroke=14)); c.drawPath(p,P(0xFFF8F8F4))
        for a,b,d in((67,51,60),(81,53,64),(53.5,52,63)): c.drawLine(a,b,a+1.6,b+15,P(0xFF000000,stroke=4.2))
    c.restore()
def button(c,x,y,s,fill=0xFF1D1D1C,ring=None,plus=1.):
    c.drawRRect(rrect(x-s/2,y-s/2,s,s,s*.24),P(fill))
    if ring:
        g,w,a=ring; c.drawRRect(rrect(x-s*g/2,y-s*g/2,s*g,s*g,s*g*.26),P(RED,a,stroke=w))
    q=P(0xFFC9C9C6,plus,stroke=max(2,s*.018)); a=s*.155; c.drawLine(x-a,y,x+a,y,q); c.drawLine(x,y-a,x,y+a,q)
def tip(c,x,y,h,label,alpha=1.):
    sz=h*.56; w=width(label,sz,font="Bold",track=0)+h*.72; c.drawRRect(rrect(x-w/2,y-h/2,w,h,h*.17),P(WHITE,alpha)); text(c,label,x,y+sz*.30,sz,0xFF111111,font="Bold",track=0,alpha=alpha)
# ---- the little app, a real box in space
def app3d(c,cx,cy,s,rx,ry,rz,light=1.):
    a,b,g=[math.radians(v) for v in(rx,ry,rz)]; ca,sa,cb,sb,cg,sg=math.cos(a),math.sin(a),math.cos(b),math.sin(b),math.cos(g),math.sin(g)
    Rm=np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[cg,-sg,0],[sg,cg,0],[0,0,1]]); w,h,d=1.0,.78,.34; F=4.2
    def pj(v): q=Rm@np.array(v,float); z=F/(F-q[2]); return skia.Point(cx+q[0]*z*s,cy+q[1]*z*s),q[2]
    def face(o,u,v,col,items=()):
        o,u,v=map(np.array,(o,u,v)); n=Rm@np.cross(u,v); ctr=Rm@(o+(u+v)/2)
        if np.dot(n,np.array([0,0,F])-ctr)<=0: return
        sh=.62+.38*max(0,n[2]/np.linalg.norm(n)); 
        def quad(x0,y0,x1,y1,cl_,e_=0):
            e=np.array(n0)*e_; pts=[pj(o+u*a_+v*b_+e)[0] for a_,b_ in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]; p=skia.Path(); p.addPoly(pts,True); k=sh*light; p2=P(0xFF000000|int((cl_>>16&255)*k)<<16|int((cl_>>8&255)*k)<<8|int((cl_&255)*k)); c.drawPath(p,p2); c.drawPath(p,P(p2.getColor(),stroke=.8)) if not e_ else None
        n0=np.cross(u,v); n0=-n0/np.linalg.norm(n0); quad(0,0,1,1,col)
        for it in items: quad(*it)
    x,y,z=w/2,h/2,d/2
    fr=[(.0,.0,1,.17,0xF2293F),(.05,.06,.085,.11,0xFFFFFF),(.115,.06,.15,.11,0xFFFFFF),(.18,.06,.215,.11,0xFFFFFF),(.08,.28,.48,.62,0x2A3FA6),(.56,.30,.92,.37,0x141414),(.56,.43,.84,.48,0xB9B9B6),(.56,.53,.78,.58,0xB9B9B6),(.08,.74,.92,.89,0xF2293F),(.40,.79,.60,.84,0xFFFFFF)]
    dark=[(.1,.1,.9,.9,0x2B2B2B)]
    face((-x,-y,z),(w,0,0),(0,h,0),0xF6F6F4,fr); face((x,-y,-z),(-w,0,0),(0,h,0),0xDADAD6,dark); face((x,-y,z),(0,0,-d),(0,h,0),0xF0F0EC,[(0,0,1,.17,0xC21F33),(.3,.4,.7,.6,0x141414)]); face((-x,-y,-z),(0,0,d),(0,h,0),0xF0F0EC,[(0,0,1,.17,0xC21F33)]); face((-x,-y,-z),(w,0,0),(0,0,d),0xF2293F); face((-x,y,z),(w,0,0),(0,0,-d),0x3A3A3A)
CLICK=7.72
def built_scene(c,r):
    if r<5.70: logo(c,r); return
    if r<6.31: built_in(c,r); return
    c.clear(BG); k,x0=cam(r); size=S0*k; base=540+size*.37
    if r<6.90:
        def d(q): _,x=cam(q); built_words(c,q,size,x,base)
        if r>6.76: [d(r-.034*i/6) for i in range(6,-1,-1)]
        else: d(r)
        return
    tilt=curve(r,[(CLICK-.02,0),(7.9,7),(8.08,24),(8.24,42),(8.44,51),(8.7,55),(8.96,58)]); blur=curve(r,[(8.64,0),(8.72,5),(8.8,17),(8.96,34)]); push=curve(r,[(7.9,1),(8.08,1.04),(8.24,1.12),(8.56,1.19),(8.72,1.36),(8.84,1.72),(8.92,2.35),(9.0,3.3),(9.12,5.2)]); fade=1-pr(r,8.94,9.12)
    bx=curve(r,[(6.92,1390),(6.96,1262),(7.04,1130),(7.12,1072),(7.2,1039),(7.4,1002),(7.7,976)]); bs=curve(r,[(6.92,215),(7.0,268),(7.2,320),(7.4,368),(7.62,392),(7.72,392)])
    if r>CLICK: bs=392*(1-.09*math.sin(math.pi*pr(r,CLICK,CLICK+.2)))
    down=curve(r,[(7.8,0),(8.24,150),(8.7,205),(8.84,330),(8.96,700),(9.12,1500)])
    with layer(c,fade,blur*1.2):
        c.save(); c.concat(persp(980,563,rx=tilt,d=1700,dy=down,s=push))
        def d(q): kk,x=cam(q); built_words(c,q,S0*kk,x,540+S0*kk*.37)
        d(r)
        g=pr(r,CLICK,CLICK+.04)*(1-io(pr(r,7.80,8.12),2)); ring=None
        if r>=CLICK and r<8.12: u=out(pr(r,CLICK,8.10),3); ring=(1.04+.42*u,mix(15,1.2,u),1-pr(r,8.0,8.12))
        button(c,bx,563,bs,lerpc(0xFF1D1D1C,RED,g),ring)
        th=72*spring(r-7.10,3.0,.62)+30*io(pr(r,7.1,7.6),2); ty=563-bs/2-curve(r,[(6.9,60),(7.2,80),(7.6,78),(7.8,62)])-th/2
        if r>7.10: tip(c,bx,ty,th,"Build an app",1-.96*io(pr(r,7.86,8.72),2))
        c.restore()
    if r>7.04 and r<8.24:                              # the hand: rises turned away, straightens, taps, leaves
        hx=bx+curve(r,[(7.0,90),(7.04,78),(7.12,64),(7.2,76),(7.28,95),(7.4,112),(7.7,118)]); hy=curve(r,[(7.0,1180),(7.04,1012),(7.12,832),(7.2,700),(7.28,622),(7.36,585),(7.48,563),(7.7,556)]); s=250*curve(r,[(7.0,.95),(7.3,1.),(7.64,1.03),(7.72,.88),(7.84,.90),(8.0,.84),(8.1,.6),(8.2,.18),(8.24,0)]); hand(c,hx+curve(r,[(7.72,0),(8.2,26)]),hy+curve(r,[(7.72,0),(7.84,26),(8.2,40)]),s,curve(r,[(7.0,-34),(7.12,-28),(7.2,-14),(7.32,-7),(7.7,-4)]),fold=curve(r,[(7.0,.6),(7.12,.72),(7.24,.95),(7.36,1)]))
    if r>7.78:                                          # the app tumbles out of the plus and grows
        u=pr(r,7.76,8.36); g=out(u,2.2); s=curve(r,[(7.74,6),(7.80,60),(7.84,115),(7.92,235),(8.08,290),(8.24,352),(8.5,372),(8.64,388),(8.72,430),(8.80,560),(8.92,960),(9.02,1500)]); y=curve(r,[(7.76,556),(7.96,490),(8.12,418),(8.3,356),(8.56,318),(8.68,300),(8.76,240),(8.84,70),(8.92,-120),(9.02,-900)]); x=curve(r,[(7.76,980),(8.1,985),(8.7,1000),(8.92,1040)])
        with layer(c,1,blur*1.0): app3d(c,x,y,s,curve(r,[(7.76,-150),(7.96,-60),(8.16,-20),(8.36,-14),(8.7,-13)]),curve(r,[(7.76,-190),(7.96,-120),(8.16,-22),(8.3,14),(8.5,27),(8.64,36),(8.72,50),(8.80,66),(8.92,82)]),curve(r,[(7.76,120),(7.96,38),(8.16,8),(8.4,3),(8.8,6)]))
def scene(c,T): built_scene(c,round(T-1.24,3))
