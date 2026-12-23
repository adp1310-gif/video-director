"""Drawing engine: every frame is worked out from its time alone. Skia for drawing, HarfBuzz for real letter spacing."""
import skia, numpy as np, math, functools, os
import uharfbuzz as hb
HERE=os.path.dirname(os.path.abspath(__file__)); W,H=1920,1080; FPS=25
BG=0xFF0C0C0C; WHITE=0xFFF6F6F6; RED=0xFFF2293F; BLUE=0xFF1E5BC6
# ---------- letters ----------
@functools.lru_cache(None)
def _font(name,wght=None):
    p=f"{HERE}/fonts/{name}.{'ttf' if name=='inter' else 'otf'}"
    if not os.path.exists(p): p=f"{HERE}/fonts/geist.ttf"; wght=wght or {"Bold":700,"Medium":500}.get(name,400)      # the film's own font is a paid one; this is a free one with a similar build
    f=hb.Font(hb.Face(hb.Blob.from_file_path(p)))
    if wght: f.set_variations({"wght":wght,"opsz":32 if wght>=600 else 20})
    return f
class _Pen:
    def __init__(s): s.p=skia.Path()
@functools.lru_cache(None)
def _funcs():
    d=hb.DrawFuncs()
    d.set_move_to_func(lambda x,y,p:p.moveTo(x,-y)); d.set_line_to_func(lambda x,y,p:p.lineTo(x,-y))
    d.set_cubic_to_func(lambda a,b,c,e,x,y,p:p.cubicTo(a,-b,c,-e,x,-y)); d.set_quadratic_to_func(lambda a,b,x,y,p:p.quadTo(a,-b,x,-y))
    d.set_close_path_func(lambda p:p.close()); return d
@functools.lru_cache(None)
def shape(text,font="Medium",track=0.0,wght=None):
    """[(char, path in em, x in em, advance in em)], total width. Kerning included."""
    f=_font(font,wght); up=f.face.upem; b=hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(f,b,{"kern":True,"liga":False})
    out=[];x=0
    for i,p in zip(b.glyph_infos,b.glyph_positions):
        q=skia.Path(); f.draw_glyph(i.codepoint,_funcs(),q); m=skia.Matrix.Scale(1/up,1/up); q.transform(m)
        out.append((text[i.cluster],q,x+p.x_offset/up,p.x_advance/up)); x+=p.x_advance/up+track
    return out,x-track
def width(text,size,**k): return shape(text,**k)[1]*size
@functools.lru_cache(None)
def textpath(text,font="Medium",track=0.0,wght=None):
    P=skia.Path()
    for c,p,x,a in shape(text,font,track,wght)[0]: P.addPath(p,x,0)
    return P
def text(c,s,x,y,size,color=WHITE,align="c",font="Medium",track=-.01,wght=None,alpha=1.,paint=None,xs=1.):
    """y = baseline"""
    w=width(s,size,font=font,track=track,wght=wght)*xs; x0=x-w/2 if align=="c" else (x-w if align=="r" else x)
    c.save(); c.translate(x0,y); c.scale(size*xs,size); c.drawPath(textpath(s,font,track,wght),paint or P(color,alpha)); c.restore(); return x0,w
def P(color=WHITE,alpha=1.,blur=0,blend=None,stroke=None,cap=True):
    p=skia.Paint(AntiAlias=True,Color=color); p.setAlphaf(max(0,min(1,alpha))*((color>>24)/255))
    if blur>0: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    if blend: p.setBlendMode(blend)
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
# ---------- speed graphs ----------
def cl(x,a=0.,b=1.): return a if x<a else b if x>b else x
def pr(t,a,b): return cl((t-a)/(b-a))
def out(p,n=3): return 1-(1-p)**n
def inn(p,n=3): return p**n
def io(p,n=3): return (2**(n-1))*p**n if p<.5 else 1-((-2*p+2)**n)/2
def xout(p): return 1 if p>=1 else (1-2**(-10*p))/(1-2**-10)
def xin(p): return 0 if p<=0 else (2**(10*p-10)-2**-10)/(1-2**-10)
def back(p,s=1.7): q=p-1; return 1+(s+1)*q**3+s*q*q
def spring(t,f=2.6,z=.42):
    """0 to 1, overshoots a little and settles; t in seconds"""
    if t<=0: return 0
    w=2*math.pi*f; d=w*math.sqrt(1-z*z); return 1-math.exp(-z*w*t)*(math.cos(d*t)+z*w/d*math.sin(d*t))
def mix(a,b,p): return a+(b-a)*p
def bez(x1,y1,x2,y2):
    def f(p):
        if p<=0: return 0.
        if p>=1: return 1.
        lo,hi=0.,1.
        for _ in range(24):
            m=(lo+hi)/2; x=3*(1-m)**2*m*x1+3*(1-m)*m*m*x2+m**3
            lo,hi=(m,hi) if x<p else (lo,m)
        return 3*(1-m)**2*m*y1+3*(1-m)*m*m*y2+m**3
    return f
def curve(t,pts):
    """One smooth line through measured points [(time,value)...]: monotone cubic, so speed never jumps and nothing overshoots."""
    n=len(pts)
    if t<=pts[0][0]: return pts[0][1]
    if t>=pts[-1][0]: return pts[-1][1]
    d=[(pts[i+1][1]-pts[i][1])/(pts[i+1][0]-pts[i][0]) for i in range(n-1)]; m=[0.]*n; m[0]=d[0]; m[-1]=d[-1]
    for i in range(1,n-1):
        if d[i-1]*d[i]<=0: m[i]=0
        else:
            h0,h1=pts[i][0]-pts[i-1][0],pts[i+1][0]-pts[i][0]; w1,w2=2*h1+h0,h1+2*h0; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    for i in range(n-1):
        a,b=pts[i][0],pts[i+1][0]
        if t<=b:
            h=b-a; s=(t-a)/h; return pts[i][1]*(2*s**3-3*s*s+1)+m[i]*h*(s**3-2*s*s+s)+pts[i+1][1]*(-2*s**3+3*s*s)+m[i+1]*h*(s**3-s*s)
_FL=[1,.93,1,.78,1,.9,.66,1,.97,.84,1,.72,.95,1,.62,1,.88,1,.75,.98,.9,1,.68,.96,1]
def flick(t,depth=1.):
    """The projector flicker of the reference: brightness changes every frame, irregular, never repeating evenly."""
    i=int(round(t*FPS)); v=_FL[(i*7+i//5*3)%len(_FL)]; return 1-(1-v)*depth
def grey(v): g=int(round(cl(v)*0xF6)); return 0xFF000000|g<<16|g<<8|g
def lerpc(a,b,p):
    r=0
    for s in(24,16,8,0): r|=int(round(mix(a>>s&255,b>>s&255,cl(p))))<<s
    return r
# ---------- 3D ----------
def persp(cx,cy,rx=0,ry=0,rz=0,z=0,d=1500.,s=1.,dx=0,dy=0):
    """Matrix that turns the picture in space round (cx,cy); degrees; d = distance of the eye"""
    a,b,g=[math.radians(v) for v in(rx,ry,rz)]
    X=np.array([[1,0,0,0],[0,math.cos(a),-math.sin(a),0],[0,math.sin(a),math.cos(a),0],[0,0,0,1]]); Y=np.array([[math.cos(b),0,math.sin(b),0],[0,1,0,0],[-math.sin(b),0,math.cos(b),0],[0,0,0,1]]); Z=np.array([[math.cos(g),-math.sin(g),0,0],[math.sin(g),math.cos(g),0,0],[0,0,1,0],[0,0,0,1]])
    T=np.eye(4); T[:3,3]=(-cx,-cy,0); S=np.diag([s,s,s,1]); U=np.eye(4); U[:3,3]=(dx,dy,z); V=np.eye(4); V[3,2]=-1/d; B=np.eye(4); B[:3,3]=(cx,cy,0)
    M=B@V@U@X@Y@Z@S@T; return skia.Matrix(np.array([[M[0,0],M[0,1],M[0,3]],[M[1,0],M[1,1],M[1,3]],[M[3,0],M[3,1],M[3,3]]],dtype=np.float32))
# ---------- layers and effects ----------
class layer:
    """with layer(c, alpha, blur=(x,y)): draw … -> the whole group faded and blurred together"""
    def __init__(s,c,alpha=1.,blur=0,blend=None,bright=None): s.c=c; s.a=alpha; s.b=blur; s.m=blend; s.br=bright
    def __enter__(s):
        p=skia.Paint(); p.setAlphaf(cl(s.a)); bx,by=s.b if isinstance(s.b,tuple) else (s.b,s.b)
        if bx>.15 or by>.15: p.setImageFilter(skia.ImageFilters.Blur(max(bx,.01),max(by,.01),skia.TileMode.kDecal))
        if s.m: p.setBlendMode(s.m)
        if s.br is not None:
            k,o=s.br; p.setColorFilter(skia.ColorFilters.Matrix([k,0,0,0,o,0,k,0,0,o,0,0,k,0,o,0,0,0,1,0]))
        s.c.saveLayer(None,p)
    def __exit__(s,*a): s.c.restore()
def echo(draw,t,n=6,span=.04,**k):
    """The reference's trail: solid copies of the last n sub-steps, drawn oldest first."""
    for i in range(n,-1,-1): draw(t-span*i/n,**k)
def mblur(c,draw,t,n=8,shutter=.5):
    """True motion blur: n moments inside the shutter, averaged."""
    for i in range(n):
        with layer(c,1/(i+1)): c.clear(BG); draw(t-shutter/FPS*(i/(n-1)))
def rrect(x,y,w,h,r): return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x,y,w,h),r,r)
def frame(): return skia.Surface(W,H)
