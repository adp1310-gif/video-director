"""From your first build to the end card. r = time in the reference; film time = r + 1.24"""
from lib import *
from s2 import flag
import re,glob
from fontTools.svgLib.path import parse_path
from fontTools.pens.basePen import BasePen
BB=dict(font="Bold",track=-.008); W1=lambda s:width(s,1,**BB); INK=0xFF080808; PAPER=0xFFF6F6F6
SA=1144/W1("From your first sale"); SB=1448/W1("to your first investment"); SC_=336/W1("Grow"); SD=1186/W1("Do more with your money")
def words(line): 
    out=[]; w=line.split(" "); 
    for i in range(len(w)): out.append((w[i],W1(" ".join(w[:i]+["x"]))-W1("x") if i else 0.))
    return out
def pill(c,x,y,s,rot,a=1.):
    if s<=.02: return
    c.save(); c.translate(x,y); c.rotate(rot); c.scale(s,s); c.drawRRect(rrect(-66,-41,132,82,38),P(0xFF174D1B,a)); text(c,"+1 user",0,10.5,29,0xFF5BD457,font="inter",wght=480,track=0,alpha=a); c.restore()
FX=[(25.40,170),(25.44,208),(25.52,270),(25.60,323),(25.72,362),(25.84,378),(25.96,384),(26.2,380),(26.4,374),(26.6,354),(26.72,335),(26.80,314)]
FW=[(25.40,1580),(25.44,1500),(25.52,1370),(25.60,1274),(25.72,1200),(25.84,1172),(25.96,1160),(26.76,1144)]
FY=[(25.36,640),(25.40,520),(25.44,405),(25.52,240),(25.60,137),(25.72,60),(25.84,24),(25.96,10),(26.2,2),(26.4,0)]
def first(c,r):
    d=(1160-SA*1160/1144*W1("From your first build"))/2; s=curve(r,FW)/1144*SA; x=curve(r,FX)+d*curve(r,FW)/1160; b=curve(r,[(25.40,24),(25.44,18),(25.60,8.5),(25.72,3),(25.84,.8),(25.92,0)]); sk=curve(r,[(25.40,-.24),(25.60,-.10),(25.84,0)])
    with layer(c,pr(r,25.36,25.46),b):
        c.save(); c.translate(x,580+curve(r,FY)); c.skew(sk,0)
        for w,px in words("From your first build"): text(c,w,px*s,0,s,RED if w=="build" else WHITE,"l",**BB)
        c.restore()
    e=x+s*W1("From your first build")
    for t0,x0,y0,vx,vy,rot,t1,z in((25.84,e+52,415,10,-62,9,26.74,1.0),(25.98,e+22,452,74,-40,20,27.2,.74),(26.16,e-96,372,-46,-34,-3,27.2,.80)):
        if r>t0: q=r-t0; k=out(cl(q/.9),2.2); pill(c,x0+vx*k,y0+vy*k,z*spring(q,2.3,.5)*(1-io(pr(r,t1-.16,t1),2)),rot*(1-.25*k))
def second(c,r):
    r_=r; L=[(26.80,394),(26.84,350),(26.88,330),(26.92,316),(26.96,306),(27.0,296),(27.04,288),(27.08,282),(27.12,278),(27.16,272),(27.20,268),(27.24,240),(27.28,224),(27.32,214),(27.36,206),(27.40,198),(27.48,190),(27.6,184),(27.7,182)]
    Z=[(27.18,1),(27.24,1.036),(27.28,1.049),(27.32,1.055),(27.40,1.066),(27.48,1.070),(27.64,1.0735),(27.9,1.079)]
    z=curve(r,Z); s=SB*z; tot=W1("to your first breach"); x=curve(r,L)+(1448/SB-tot)*s/2; dy=curve(r,[(27.80,0),(27.84,-3),(27.88,-13),(27.92,-37),(27.96,-90)]); b=curve(r,[(27.84,0),(27.88,2),(27.92,8)])
    def d(q):
        for (w,px),t0 in zip(words("to your first breach"),(26.80,26.88,26.96,27.04)):
            if r<t0-.001: continue
            text(c,w,x+px*s+72*math.exp(-(r-t0)/.055),580+(z-1)*54+dy+q,s,RED if w=="breach" else WHITE,"l",**BB)
    if b>0:
        with layer(c,.8,(2,b+3)): d(0)
        for i in range(4): d(b*.7*i/3)
    else: d(0)
def grow(c,r):
    c.clear(PAPER); tot=W1("Grow your skills"); x=curve(r,[(28.3,320),(28.6,315),(28.8,302),(28.92,289),(29.0,277),(29.04,268),(29.08,257),(29.12,244)])+(1278/SC_-tot)*SC_/2; z=curve(r,[(28.2,1),(28.96,1.0135),(29.12,1.017)])
    for (w,px),t0,t1 in zip(words("Grow your skills"),(27.96,28.04,28.12),(29.08,29.12,29.16)):
        if not t0-.001<=r<t1-.001: continue
        dy=46*math.exp(-(r-t0)/.082); a=curve(r,[(t0,.64),(t0+.08,.8),(t0+.12,1)] if w=='skills' else [(t0,.64),(t0+.12,.78),(t0+.2,1)]); c.save(); c.translate(x+px*SC_*z,582+dy); c.skew(0,-.0011*dy); text(c,w,0,0,SC_*z,RED if w=="skills" else INK,"l",alpha=a,**BB); c.restore()
class _SP(BasePen):
    def __init__(s): super().__init__(None); s.p=skia.Path()
    def _moveTo(s,a): s.p.moveTo(*a)
    def _lineTo(s,a): s.p.lineTo(*a)
    def _curveToOne(s,a,b,d): s.p.cubicTo(*a,*b,*d)
    def _closePath(s): s.p.close()
@functools.lru_cache(None)
def logo(n):
    t=open(glob.glob(f"{HERE}/logos/lh_{n}*.svg")[0]).read(); vb=[float(v) for v in re.search(r'viewBox="([^"]+)"',t)[1].split()]; out_=[]
    for m in re.finditer(r"<path[^>]*>",t):
        p=_SP(); parse_path(re.search(r'\sd="([^"]+)"',m[0])[1],p); p.p.setFillType(skia.PathFillType.kEvenOdd if "evenodd" in m[0] else skia.PathFillType.kWinding); f=re.search(r'fill="(#[0-9A-Fa-f]{6})"',m[0]); out_.append((p.p,f[1] if f else None))
    return out_,vb
LG=[("mistral",0xFF141414),("claude",0xFFD97757),("openai",0xFF000000),("gemini",0xFF3C74F0),("deepseek",0xFF4D6BFE)]
def disc(c,i,x,y,R,halo,ha):
    if R<.6: return
    n,col=LG[i]; 
    if ha>0: c.drawCircle(x,y,halo,P(RED,ha))
    c.drawCircle(x,y,R,P(col)); ps,vb=logo(n); s=R*1.16/vb[2]; c.save(); c.translate(x,y); c.scale(s,s); c.translate(-vb[2]/2,-vb[3]/2)
    for p,f in (ps[:1] if n=="gemini" else ps): c.drawPath(p,P(0xFF000000|int(f[1:],16) if n=="mistral" and f else 0xFFFFFFFF))
    c.restore()
def brk(c,r):
    c.clear(PAPER); S=SC_; wB=W1("Break")*S; wl=W1("Br")*S; tot=W1("Break into security")*S; fin=963-tot/2+wl
    ref=curve(r,[(29.16,1040),(29.20,1013),(29.24,992),(29.36,968),(29.52,942),(29.76,930),(29.88,929),(29.92,924),(29.96,914),(30.0,904),(30.04,881),(30.08,853),(30.12,813),(30.16,765),(30.20,721),(30.24,683),(30.28,653),(30.32,629),(30.36,609),(30.40,593),(30.44,581),(30.52,557),(30.6,541),(30.72,525),(30.84,515),(30.96,511),(31.2,504)])
    g0=fin+(ref-511)*(881-fin)/370 if r>30.0 else ref; hg=curve(r,[(29.16,0),(29.20,101),(29.24,145),(29.28,176),(29.36,218),(29.44,243),(29.52,257),(29.64,262),(29.76,259),(29.84,232),(29.88,200),(29.92,92),(29.96,36),(30.0,19),(30.04,8),(30.10,0)])
    text(c,"Br",g0-hg-wl,582,S,RED,"l",**BB); text(c,"eak",g0+hg+wB-wl,582,S,RED,"r",**BB)
    if 29.17<r<29.96:
        for k in(-2,2,-1,1,0):
            t0=29.16+.045*abs(k); u=out(pr(r,t0,t0+.34),2.6); R=46*spring(r-t0,2.2,.62)*(1-pr(r,29.78,29.94)**1.4); h=mix(20,72,u); x=ref+9+93*k*min(1,(hg-30)/150 if hg>30 else 0)
            if abs(x-ref)<hg-14 or hg>200: disc(c,k+2,x,534,R,h,.36*(1-pr(r,t0+.18,t0+.46)))
    for (w,px),t0 in list(zip(words("Break into security"),(0,29.96,30.14)))[1:]:
        if r>=t0-.001: text(c,w,g0-wl+px*S+74*math.exp(-(r-t0)/.075)+(hg*2 if t0<30 else 0),582,S,INK,"l",**BB)
def red(c,r):
    e=curve(r,[(30.94,1080),(31.0,1056),(31.04,1022),(31.08,958),(31.12,800),(31.16,520),(31.20,200),(31.24,138),(31.28,110),(31.32,90),(31.36,74),(31.44,52),(31.52,34),(31.6,22),(31.68,14),(31.76,8),(31.84,0)])
    lite=lerpc(RED,0xFFF7475A,pr(r,33.2,33.4)*.5); c.drawRect(skia.Rect.MakeLTRB(0,e,W,H),P(lite))
    if r<31.06: return
    k=curve(r,[(31.08,1.05),(31.16,1.033),(31.28,1.012),(31.72,1.0),(32.0,.995),(32.5,.975),(33.0,.938),(33.2,.905),(33.32,.871),(33.40,.845)]); y=curve(r,[(31.06,980),(31.10,850),(31.14,730),(31.18,665),(31.22,642),(31.28,621),(31.36,606),(31.48,591),(31.6,584),(31.72,578),(31.9,571),(33.4,566)]); b=1.8*pr(r,33.32,33.36)
    c.save(); c.clipRect(skia.Rect.MakeLTRB(0,e,W,H),False)
    with layer(c,1,b): text(c,"Do more with your Saturday",960,y,SD*k,0xFFFFFFFF,**BB)
    c.restore()
def end(c,r):
    c.clear(PAPER); hot=1-pr(r,33.40,33.62); z=curve(r,[(33.40,1.405),(33.44,1.30),(33.52,1.20),(33.64,1.125),(33.80,1.06),(34.0,1.025),(34.2,1.004),(34.6,.985)]); m=io(pr(r,34.56,35.16),3.2); y=mix(540,424,m); z*=mix(1,1.24,m)*(1+.0075*max(0,r-34.2)); col=lerpc(INK,0xFF4C4C4C,hot)
    S=104; w=width("BREACH CITY",S,font="Bold",track=-.012); fh=104; fw=fh*.72; g=26; x0=-(fw+g+w)/2
    with layer(c,1,1.6*(1-pr(r,33.40,33.5))):
        c.save(); c.translate(960,y); c.scale(z,z); flag(c,x0+fw*.5,0,fh,lerpc(RED,0xFFF66373,hot)); text(c,"BREACH CITY",x0+fw+g,S*.352,S,col,"l",font="Bold",track=-.012); c.restore()
    u=xout(pr(r,34.72,35.42)); a=pr(r,34.72,35.0)
    if a>0: text(c,"9 January, Pune and online",960,574+70*(1-u),60,INK,font="Medium",track=-.005,alpha=a)
    k=spring(r-34.90,1.9,.62); a=pr(r,34.90,35.02)
    if a>0: c.save(); c.translate(960,706+46*(1-xout(pr(r,34.9,35.5)))); c.scale(mix(.72,1,k),mix(.72,1,k)); c.drawRRect(rrect(-176,-46,352,92,46),P(RED,a)); text(c,"Register now",0,14.5,42,0xFFFFFFFF,font="Bold",track=-.004,alpha=a); c.restore()
    text(c,"Hosted by AI Hackers Collective",960,1006,24,0xFF8C8C8A,font="Regular",track=0,alpha=pr(r,33.44,33.80))
def draw(c,r):
    if r<26.78: first(c,r)
    elif r<27.94: second(c,r)
    elif r<29.14: grow(c,r)
    elif r<33.38:
        if r<31.90: brk(c,r)
        if r>30.93: red(c,r)
    else: end(c,r)
def scene(c,T): draw(c,round(T-1.24,3))
