"""0 to the flag: the quiet opening, the pictures, rule two. r = time in the reference; film time = r + .92"""
from lib import *
@functools.lru_cache(40)
def img(k,n): return skia.Image.open(f"{HERE}/pictures/{k}_{max(1,min(24,n)):02d}.jpg")
def pic(c,k,n,z=1.,ox=0,oy=0,gain=1.,off=0.,blur=0,bloom=0,rot=0,box=None,con=1.):
    """a picture from the archive: gain/off = exposure, bloom = light spilling out of the whites"""
    im=img(k,n); x,y,w,h=box or (0,0,W,H); s=max(w/im.width(),h/im.height())*z
    def d(extra,a=1.,mode=None):
        p=skia.Paint(AntiAlias=True); g=gain*con; o=off+.5*(1-con)*gain
        p.setColorFilter(skia.ColorFilters.Matrix([g,0,0,0,o,0,g,0,0,o,0,0,g,0,o,0,0,0,1,0])); p.setAlphaf(a)
        b=blur+extra
        if b>.2: p.setImageFilter(skia.ImageFilters.Blur(b,b,skia.TileMode.kClamp if not box else skia.TileMode.kDecal))
        if mode: p.setBlendMode(mode)
        c.save(); c.clipRect(skia.Rect.MakeXYWH(x-(40 if box and b>2 else 0),y-(40 if box and b>2 else 0),w+(80 if box and b>2 else 0),h+(80 if box and b>2 else 0)),True) if box else None
        c.translate(x+w/2+ox,y+h/2+oy); c.rotate(rot); c.scale(s,s); c.translate(-im.width()/2,-im.height()/2); c.drawImage(im,0,0,skia.SamplingOptions(skia.CubicResampler.Mitchell()),p); c.restore()
    if box and blur<=0:
        c.save(); c.clipRect(skia.Rect.MakeXYWH(x,y,w,h),True); d(0); c.restore()
    else: d(0)
    if bloom: d(28,bloom,skia.BlendMode.kScreen)
# the opening words, one at a time: (word, starts at film time, size)
WORDS=[("The",0,76),("first",.12,80),("rule",.32,96),("of",.56,104),("code",.72,116),("is",1.00,116),("if",1.32,118),("it",1.52,120),("works,",1.68,124)]
END1=2.24
def word_drop(k): return [22,6,2,0][min(k,3)]
def opening(c,T):
    c.clear(0xFF101010); i=max(j for j,w in enumerate(WORDS) if w[1]<=T+1e-6); w,t0,sz=WORDS[i]; k=int(round((T-t0)*FPS)); nxt=WORDS[i+1][1] if i+1<len(WORDS) else END1; left=int(round((nxt-T)*FPS))
    g=flick(T) if k else .62; x=960.; y=540+sz*.36
    if w in("code","works,"):                       # comes in on the right and drifts to the middle, like "investment"
        x+=[190,120,78,52,34,22,13,8,4,2,1][min(k,10)]*(1 if k<11 else 0)
        if w=="works,": x+= -curve(T,[(t0+.3,0),(END1,6)])
    else: y+=word_drop(k)
    if w=="of" and left<=2: x-=[80,30][left-1]       # makes room
    if w in("code","is") and left<=2: y-=[24,9][left-1]
    text(c,w,x,y,sz,grey(g),font="Bold",track=-.012)
DW=[(1.32,.31),(1.36,.60),(1.40,.72),(1.44,.80),(1.48,.853),(1.52,.893),(1.56,.92),(1.64,.95),(1.76,.968),(2.04,.99)]
def donttouch(c,r,color=WHITE,blend=None,trail=True):
    def d(q):
        s=curve(q,DW)*1500/width("don’t touch it",1,font="Bold",track=-.014); text(c,"don’t touch it",960,540+s*.36,s,color,font="Bold",track=-.014,paint=P(color,blend=blend))
    n=5 if trail and r<1.55 else 0
    if n: [d(r-.026*i/n) for i in range(n,-1,-1)]
    else: d(r)
def body(c,blur,color,z=1.,ox=0):
    """the man of the next shot as one shape of light"""
    p=skia.Path(); p.addOval(skia.Rect.MakeLTRB(950,60,1210,430)); q=skia.Path(); q.moveTo(1000,380); q.lineTo(1180,380); q.quadTo(1360,450,1420,640); q.lineTo(1450,920); q.lineTo(870,920); q.lineTo(890,640); q.quadTo(900,470,1000,380); q.close()
    c.save(); c.translate(960+ox,540); c.scale(1.2*z,1.2*z); c.translate(-800,-450)
    for a in(p,q): c.drawPath(a,P(color,blur=blur))
    c.restore()
#  time: (picture, frame, zoom, ox, oy, exposure, bloom, blur)
FAST={1.56:("a",2,1.1,0,0,6,.9,6),1.60:("a",4,1.1,0,0,2.6,.7,2),1.64:("a",6,1.1,-6,0,1.5,.35,0),1.68:("g",2,1.35,120,60,3.4,.8,3),1.72:("g",4,1.35,116,60,1.6,.4,0),1.76:("g",6,1.35,112,60,1.05,.1,0),
      1.80:("d",20,1.2,0,0,2.4,.6,2),1.84:("d",22,1.2,0,0,1.15,.1,0),1.88:("a",14,1.7,-420,200,1.9,.4,0),1.92:("g",12,1.0,0,0,.62,0,0),1.96:("a",18,1.25,60,-90,.9,0,0),2.00:("g",16,1.15,-60,40,1.25,.2,0)}
def pictures(c,r):
    f=round(r,2)
    if r<2.02:
        k,n,z,ox,oy,g,bl,b=FAST[f]; pic(c,k,n,z,ox,oy,g,0,b,bl)
        if f==1.92: body(c,26,0xFFA6A6A6)
        if f==2.00: body(c,24,WHITE)
        if f<1.98: donttouch(c,r,blend=skia.BlendMode.kDifference)
    elif f==2.04:
        c.clear(0xFF000000); body(c,20,WHITE); donttouch(c,r,blend=skia.BlendMode.kDifference)
    elif r<2.50:                                       # the man: nothing but light, then he is there
        i=int(round((r-2.08)*FPS)); g=[7.5,4.2,1.7,.75,.62,.95,.55,.9,.7,1.0,.8][i]; o=[.42,.16,.03,0,0,0,0,0,0,0,0][i]
        x=-curve(r,[(2.08,0),(2.2,10),(2.36,50),(2.52,150)]); pic(c,"b",3+i,1.12+.03*i/10,x+30,20,g,o,[2,1,0,0,0,0,0,0,0,0,1][i],[.8,.6,.3,0,0,0,0,0,0,0,0][i])
    elif r<2.98:                                       # framed pictures, each its own size, floating up
        j=int(round((r-2.52)*FPS)); i,q=j//4,j%4; k,w,h,n=[("d",1250,850,21),("e",980,800,6),("b",900,900,10)][i]; k2={"b":1.5}.get(k,1.05)
        c.clear(0xFF101010); y=(H-h)/2-q*5+8; e=[(.5,9,0),(2.6,5,.6),(1.25,0,.15),(1.0,0,0)][q]
        if i==2 and q==3: e=(2.6,12,.8)
        pic(c,k,n+q,k2,-300 if i==2 else 0,190 if i==2 else 0,e[0],0,e[1],e[2],box=((W-w)/2,y,w,h))
    elif r<3.30:                                       # full frame, from glare to sharp, sliding left
        u=(r-3.0)/.28; x=curve(r,[(3.0,240),(3.08,120),(3.16,40),(3.28,-40)]); z=curve(r,[(3.0,1.75),(3.12,1.5),(3.28,1.38)])
        i=int(round((r-3.0)*FPS)); pic(c,"c",2+i*2,z,x,-60,[2.2,1.7,1.25,1.05,.85,1.05,.7,1.][i],0,[16,10,4,1,0,0,0,2][i],[.8,.6,.4,.15,0,0,0,0][i],rot=-7)
    elif r<3.42: whip(c,int(round((r-3.32)*FPS)))
    elif r<3.55:
        i=int(round((r-3.44)*FPS)); pic(c,"f",4+i*3,1.25,[140,20,-30][i],30,[1.8,1.1,1.0][i],0,[7,1,0][i],[.6,.2,0][i])
        for y in range(0,H,9):
            a=((y*73+i*31)%17)/17
            if a>.55: c.drawRect(skia.Rect.MakeXYWH(((y*131)%900)-200,y,300+((y*57)%1500),1.6),P(WHITE,.28*a*(1+i)))
        if i==2: smear(c,c.getSurface().makeImageSnapshot(),130,.55)
    elif r<4.02:                                       # close on the sign, slow push
        i=int(round((r-3.56)*FPS)); z=curve(r,[(3.56,2.05),(3.72,2.32),(4.04,2.62)]); b=[22,13,6,2,0,0,0,0,0,0,0,0][i]
        pic(c,"h",3+i,z,-346*1.2*z,(188-10*i/11)*1.2*z,[.62,.66,.56,.58,.70,.50,.68,.58,.70,.52,.66,.92][i],0,b,[.10,.10,.05,0,0,0,0,0,0,0,0,.3][i],con=1.2)
    elif r<4.06: glitch(c)
    else:
        c.clear(0xFF000000); c.drawRect(skia.Rect.MakeLTRB(0,646,W,H),P(0xFFE0E0E0)); c.drawRect(skia.Rect.MakeLTRB(1180,0,1240,646),P(0xFF1A1A1A))
def smear(c,im,bx,mixa=1.):
    p=skia.Paint(); p.setAlphaf(mixa); p.setImageFilter(skia.ImageFilters.Blur(bx,.01,skia.TileMode.kClamp)); c.drawImage(im,0,0,skia.SamplingOptions(),p)
def whip(c,i):
    s=skia.Surface(W,H); d=s.getCanvas(); pic(d,"c" if i==0 else "f",10+i,1.4,[-300,500,160][i],-40,[1.5,2.6,2.0][i],[0,.12,0][i],0,.5,rot=-7 if i==0 else 0); smear(c,s.makeImageSnapshot(),[190,420,150][i])
    if i==1:
        g=skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(300,0),skia.Point(1100,0)],[0x00E8E8E8,0xFFE8E8E8])); g.setBlendMode(skia.BlendMode.kScreen); c.drawRect(skia.Rect.MakeXYWH(0,230,W,560),g)
def glitch(c):
    s=skia.Surface(48,27); d=s.getCanvas(); d.scale(48/W,27/H); pic(d,"h",14,2.62,-1088,560,1.1); im=s.makeImageSnapshot(); c.drawImageRect(im,skia.Rect.MakeWH(W,H),skia.SamplingOptions(skia.FilterMode.kNearest))
    snap=c.getSurface().makeImageSnapshot()
    for j,(y,h,dx) in enumerate([(120,46,260),(300,120,-420),(470,40,620),(590,90,-180),(760,60,380),(900,110,-560)]):
        c.save(); c.clipRect(skia.Rect.MakeXYWH(0,y,W,h)); c.drawImage(snap,dx,0); p=skia.Paint(); p.setImageFilter(skia.ImageFilters.Blur(180,.01,skia.TileMode.kClamp)); p.setAlphaf(.75); c.drawImage(snap,dx,0,skia.SamplingOptions(),p); c.restore()
# rule two. (words, from r, width in px): the line gets smaller with every word, always in the middle
STEPS=[("Don’t",4.12,688),("Don’t",4.20,540),("Don’t forget",4.48,808),("Don’t forget the",4.72,910),("Don’t forget the first",4.88,964),("Don’t forget the first rule",5.08,1030)]
SHR=[(5.26,1.),(5.32,.992),(5.36,.975),(5.40,.95),(5.44,.914),(5.48,.86),(5.52,.79),(5.56,.70)]
def ruletwo(c,r):
    c.clear(0xFF101010); s,t0,w=[x for x in STEPS if x[1]<=r+1e-6][-1]; f=dict(font="Bold",track=-.004); sz=w/width(s,1,**f); g=grey(flick(r))
    def d(q): z=sz*curve(q,SHR); text(c,s,960,548+z*.33,z,g,**f)
    if r>5.38: [d(r-.06*i/6) for i in range(6,-1,-1)]
    else: d(r)
def scene(c,T):
    r=round(T-.92,3)
    if r<1.31: opening(c,T)
    elif r<1.55: c.clear(0xFF101010); donttouch(c,r,grey(flick(r,1.0)*([.7,.95,.95,.66,.82,.66][int(round((r-1.32)*FPS))])))
    elif r<4.10: pictures(c,r)
    else: ruletwo(c,r)
