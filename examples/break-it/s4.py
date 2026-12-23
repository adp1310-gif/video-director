"""the menu that rises, the new line in it, the click, the list. r = time in the reference; film time = r + 1.24"""
from lib import *
import s3
from s2 import flag,hand
I=dict(font="inter",track=0)
def fade_mask(c,y0,y1,a0,a1):
    """multiplies what is in the current layer by a vertical gradient"""
    p=skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0,y0),skia.Point(0,y1)],[int(255*cl(a0))<<24,int(255*cl(a1))<<24])); p.setBlendMode(skia.BlendMode.kDstIn); c.drawRect(skia.Rect.MakeLTRB(-6000,-6000,9000,9000),p)
# ---------- icons, drawn on a 100 grid around the centre ----------
def _p(d):
    p=skia.Path()
    for k in d:
        {"M":p.moveTo,"L":p.lineTo,"C":p.cubicTo,"Q":p.quadTo,"Z":p.close}[k[0]](*k[1:])
    return p
HOME=_p([("M",-7,-46),("C",-3,-50,3,-50,7,-46),("L",40,-19),("C",45,-15,48,-9,48,-2),("L",48,34),("C",48,42,42,48,34,48),("L",16,48),("L",16,20),("C",16,-1,-16,-1,-16,20),("L",-16,48),("L",-34,48),("C",-42,48,-48,42,-48,34),("L",-48,-2),("C",-48,-9,-45,-15,-40,-19),("Z",)])
FOLD=_p([("M",-44,-24),("C",-44,-32,-39,-36,-32,-36),("L",-12,-36),("L",0,-22),("L",32,-22),("C",40,-22,44,-18,44,-10),("L",44,24),("C",44,32,40,36,32,36),("L",-32,36),("C",-40,36,-44,32,-44,24),("Z",)])
MSG=_p([("M",-20,18),("C",-26,-8,-8,-42,20,-40),("C",44,-37,52,-8,40,10),("L",44,28),("L",26,24),("C",18,28,8,28,0,24)]); MSG2=_p([("M",-22,-6),("C",-42,-6,-50,14,-41,28),("L",-46,43),("L",-28,39),("C",-8,45,4,26,-4,10)])
BRK=_p([("M",-26,44),("L",-26,-44)]); BRK2=_p([("M",-26,-38),("C",-6,-48,10,-24,38,-36),("L",38,8),("C",10,20,-6,-6,-26,6)])
TEAM=_p([("M",-40,40),("C",-40,2,16,2,16,40)]); 
def icon(c,k,x,y,s,col,al=1.):
    c.save(); c.translate(x,y); c.scale(s/100,s/100); q=P(col,al,stroke=7.6)
    if k=="home": c.drawPath(HOME,P(col,al))
    elif k=="flag": c.drawPath(BRK,q); c.drawPath(BRK2,q)
    elif k=="fold": c.drawPath(FOLD,q)
    elif k=="msg": c.drawPath(MSG,q); c.drawPath(MSG2,q)
    elif k=="team": c.drawPath(TEAM,q); c.drawCircle(-12,-18,17,q); c.drawArc(skia.Rect.MakeLTRB(14,-34,42,-6),-110,220,False,q)
    c.restore()
# ---------- the menu ----------
S=[(16.36,.74),(16.48,.70),(16.60,.676),(16.72,.655),(16.88,.645),(17.04,.638),(17.24,.638),(17.36,.648),(17.44,.667),(17.60,.752),(17.68,.84),(17.76,.93),(17.84,.98),(18.0,.998),(18.7,1.012)]
CY=[(16.36,1700),(16.48,1227),(16.60,848),(16.72,595),(16.88,441),(17.04,377),(17.24,359),(17.44,350),(17.60,311),(17.68,274),(17.76,242),(17.86,229),(18.0,226),(18.7,222)]
G=[(16.36,1.35),(16.88,1.10),(17.36,1.0),(17.6,.55),(17.76,0.)]
def cam(r):
    s,cy,g=curve(r,S),curve(r,CY),curve(r,G)*1e-4; cx=790+213*s; v=1-.03*min(1,g*1e4)
    m=skia.Matrix(); m.setAll(s-0*g,-g*cx,cx+g*226*cx,0,s*v-g*cy,cy-s*v*226+g*226*cy,0,-g,1+g*226); a=skia.Matrix.Translate(-1004,0); m.preConcat(a); return m
CL=18.32
def menu(c,r):
    # words above it: dark climbs from their feet while they lift away
    if r<16.64:
        with layer(c,1):
            c.save(); c.translate(0,curve(r,[(16.04,0),(16.16,-1),(16.32,-9),(16.48,-44),(16.6,-96)])); s3.breakit(c,min(r,16.2)); c.restore()
            fade_mask(c,452,632,1-pr(r,16.42,16.60),1-pr(r,16.14,16.50))
    if r<16.38: return
    lay=1-pr(r,18.92,19.14); c.save(); c.concat(cam(r))
    # the light that runs up the left edge, behind the panel
    top=curve(r,[(16.60,1900),(16.72,480),(16.84,-500),(17.4,-900)]); bot=curve(r,[(16.7,2400),(17.04,1900),(17.24,1220),(17.44,760),(17.56,-200)]); ga=pr(r,16.62,16.80)*(1-pr(r,17.44,17.62))
    if ga>0 and bot>top:
        for w,b,a,col in((230,95,.42,0xFF6E0C14),(105,50,.62,0xFF9A1019),(30,20,.62,0xFFC81C2C)): c.drawRect(skia.Rect.MakeLTRB(300-w,top,340,bot),P(col,a*ga*curve(r,[(16.6,.7),(17.0,1),(17.4,.8)]),b))
    c.drawRect(skia.Rect.MakeLTRB(-3000,-3000,310,6000),P(0xFF070707,pr(r,17.46,17.74)))
    c.drawRRect(rrect(299,-447,4200,4200,150),P(0xFF070707)); ln=P(0xFF222222,1-pr(r,17.5,17.74),stroke=3.4)
    flag(c,620,-226,190,RED,1-pr(r,17.46,17.6)); c.drawLine(447,-50,4000,-50,ln); c.drawLine(2123,-50,2123,3200,ln)
    ins=io(pr(r,17.02,17.42),2.4); slot=323; ex=curve(r,[(18.72,0),(18.84,.10),(18.92,.34),(19.0,.80),(19.08,1.35)])
    # box: under Home first, slides to the new line, takes the click, grows and swallows the screen
    sl=curve(r,[(17.62,0),(17.70,.14),(17.76,.40),(17.84,.78),(17.94,.97),(18.04,1)]); hw=curve(r,[(17.5,713),(17.62,660),(17.76,500),(17.9,484),(18.0,486)]); bx=447+hw; by=226+slot*sl; hh=curve(r,[(17.5,118),(17.76,136),(18.0,148)]); hit=curve(r,[(CL-.04,1),(18.36,.92),(18.40,.908),(18.48,.96),(18.56,1.0),(18.62,1.01),(18.8,1.045)]) if r>18.2 else 1
    hot=curve(r,[(CL,0),(18.36,.42),(18.40,.62),(18.52,.92),(18.60,.85),(18.72,.60),(18.80,.38),(18.92,.09),(19.0,0)]); fill=lerpc(0xFF191919,0xFFD8202F,hot*.92)
    c.drawRRect(rrect(bx-hw*hit*(1+.34*ex),by-hh*hit*(1+.80*ex),2*hw*hit*(1+.34*ex),2*hh*hit*(1+.80*ex),74*(1+.3*ex)),P(fill,lay))
    items=[("home","Home",0),("fold","Projects",1+ins),("msg","Messages",2+ins),("team","Team",3+ins)]
    for k,l,n in items:
        up=-60*ex if n==0 else 44*ex; col=lerpc(0xFFD0D0D0,WHITE,1 if n==0 else 0); a=cl(1-ex*.72); y=226+slot*n+up; icon(c,k,634,y,150,col,a); text(c,l,791,y+42,118,col,"l",wght=510,alpha=a,**I)
    k=pop=spring(r-17.10,2.0,.62) if r>17.10 else 0
    if k>0:
        a=pr(r,17.10,17.20)*cl(1-ex*.70); y=226+slot*mix(.55,1,ins); z=hit*(1+.22*ex); c.save(); c.translate(bx if r>18.2 else 800,y); c.scale(z,z); c.translate(-(bx if r>18.2 else 800),-y); icon(c,"flag",634,y,150*mix(.5,1,min(k,1.1)),0xFFD8D8D8,a); text(c,"Break",791,y+42,118,0xFFD8D8D8,"l",wght=510,alpha=a,**I); c.restore()
    c.restore()
    if 17.66<r<19.04:
        hx=curve(r,[(17.66,1392),(17.76,1374),(17.88,1330),(18.0,1319),(18.24,1319),(18.40,1270),(18.6,1277),(18.72,1275),(18.80,1268),(18.92,1238),(19.0,1215)]); hy=curve(r,[(17.66,1160),(17.76,903),(17.86,640),(18.0,555),(18.24,519),(18.32,540),(18.40,571),(18.6,525),(18.72,490),(18.80,408),(18.92,157),(19.0,-330)]); hs=curve(r,[(17.66,250),(18.0,262),(18.28,268),(18.40,226),(18.58,232),(18.8,232),(18.92,200),(19.0,170)])
        hand(c,hx,hy,hs,curve(r,[(17.66,-26),(17.76,-22),(17.9,-9),(18.1,-5)]),fold=curve(r,[(17.66,.45),(17.76,.52),(17.88,.88),(18.0,1)]))
    v=pr(r,18.80,19.0)                                  # the dark closes in from top and bottom
    if v>0:
        for y0,y1 in((0,330),(H,H-330)): c.drawRect(skia.Rect.MakeXYWH(0,min(y0,y1),W,330),skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0,y0),skia.Point(0,y1)],[int(200*v)<<24|0x0C0C0C,0x000C0C0C])))
    if r>18.98: c.drawPaint(P(BG,pr(r,19.03,19.11)))
# ---------- the list ----------
GRN,CORAL=0xFF4FBF8B,0xFFE8565A
TX=[245,700,1165,1609]; TN=["All","Round 1","Round 2","Scores"]
ROWS={1:[("?",0xFFF2A03A,0xFFD9762B,"Look around","Click everything","100","Easy",GRN),("</>",0xFF6E93FF,0xFF3E63E6,"Read the code","Something is off","300","Hard",CORAL),("…",0xFF8A8A8A,0xFF555555,"Ask the AI","It talks a lot","200","Easy",GRN)],
      2:[("F",0xFFF2293F,0xFFC21330,"Get the flag","It is in there","500","Hard",CORAL),("!",0xFFF2A03A,0xFFD9762B,"Prove it","Show what happened","250","Easy",GRN),("…",0xFF6E93FF,0xFF3E63E6,"Fix it","Close the hole","400","Hard",CORAL)],
      3:[("F",0xFF151515,0xFF1D1D1D,"Your team","4 people","1,450","+250 points",GRN),("O",0xFF16202A,0xFF1B2733,"Night Owls","3 people","1,420","−30 points",CORAL),("T",0xFF9A1C22,0xFF7A1016,"Tab Hoarders","5 people","1,180","+80 points",GRN)]}
def badge(c,k,x,y,r_,a,b):
    q=skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeLinear([skia.Point(x-r_,y-r_),skia.Point(x+r_,y+r_)],[a,b])); c.drawCircle(x,y,r_,q)
    if k=="F": flag(c,x+r_*.06,y,r_*1.05,WHITE if a!=0xFF151515 else RED)
    else: text(c,k,x,y+r_*(.34 if len(k)<2 or k=="…" else .28),r_*(1.0 if len(k)<2 else .78),WHITE,font="Bold",track=0)
def row(c,d,y,al=1.,b=0.,z=1.,sub=0xFFD6D6D6):
    k,a1,b1,t,s,n,g,col=d; c.save(); c.translate(960,y); c.scale(z,z); c.translate(-960,-y)
    with layer(c,al,b): badge(c,k,220,y,74,a1,b1); text(c,t,344,y-10,79,WHITE,"l",wght=640,**I); text(c,s,344,y+76,60,sub,"l",wght=400,**I); text(c,n,1697,y-10,79,WHITE,"r",wght=640,**I); text(c,g,1697,y+76,58,col,"r",wght=400,**I)
    c.restore()
CK=21.50
def lst(c,r):
    z=curve(r,[(19.12,.56),(19.24,.68),(19.32,.76),(19.40,.838),(19.52,.915),(19.64,.956),(19.8,.982),(19.96,1.0),(20.4,1.011),(21.2,1.035),(22.04,1.06),(22.10,1.075),(22.2,1.16)]); b=curve(r,[(19.12,11),(19.24,8.5),(19.32,5.5),(19.40,3),(19.56,1),(19.66,0)]); al=pr(r,19.13,19.36); dx=curve(r,[(22.02,0),(22.10,30),(22.2,190)])
    def draw(q):
        c.save(); c.translate(960+curve(q,[(22.02,0),(22.10,30),(22.2,190)]),420); c.scale(z,z); c.translate(-960,-420)
        for i,(n,x) in enumerate(zip(TN,TX)): text(c,n,x,152,68,0xFFB4B4B4,wght=570,**I)
        c.drawLine(36,226,1830,226,P(0xFF242424,stroke=3)); u=curve(r,[(20.16,1),(20.22,1.12),(20.30,1.75),(20.40,1.98),(20.5,2),(20.68,2),(20.74,2.10),(20.82,2.62),(20.92,2.95),(21.04,3)]); i=int(min(u,2.999)); x=mix(TX[i],TX[min(3,i+1)],u-i); c.drawLine(x-207,222,x+207,222,P(0xFF1C50C8,stroke=9,cap=False))
        for tab,t0,t1 in((1,19.10,20.14),(2,20.20,20.80),(3,20.84,99)):
            if not t0<=q<t1+.12: continue
            for j,d in enumerate(ROWS[tab]):
                y=492+296*j; s0=t0+(.10+.07*j if tab==1 else .05+.10*j); e=xout(pr(r,s0,s0+(.62 if tab==1 else .44))); a=pr(r,s0,s0+.16)*(1-pr(r,t1,t1+.10)); 
                if a<=0: continue
                bl=(1-e)*9; zz=mix(.80 if tab==1 else .93,1,e); yy=y+(1-e)*(40 if tab==1 else 90)
                if tab==3 and j==0:
                    hov=pr(r,21.16,21.36)*(1-0*r); k=curve(r,[(CK-.04,1),(21.56,.87),(21.60,.846),(21.68,.87),(21.80,.915),(21.92,.965),(22.04,1.0),(22.12,1.0)]); c.save(); c.translate(930,yy-68); c.scale(k,k); c.translate(-930,-(yy-68)); rr=rrect(30,yy-208,1800,277,58)
                    c.drawRRect(rr,P(0xFF111111,hov)); hot=pr(r,CK,CK+.06)*(1-io(pr(r,21.84,22.14),1.6)); rad=curve(r,[(CK,60),(21.60,560),(21.72,1050),(21.9,2100)])
                    if hot>0: c.save(); c.clipRRect(rr,True); hh=curve(r,[(CK,1),(21.8,.86),(22.04,.5)]); g=skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeRadial(skia.Point(1066,yy-40),rad,[0xFFB01424,0xFF8E101E,0x00A01020],[0,.5,1])); g.setAlphaf(hot); c.drawRect(skia.Rect.MakeXYWH(0,yy-300,W,500),g); c.restore()
                    c.translate(0,-68); row(c,d,yy,a,bl,zz,0xFF7C7C7C); c.restore(); continue
                row(c,d,yy-(68 if tab==3 else 0),a,bl,zz,0xFF7C7C7C if tab==3 else 0xFFD6D6D6)
        c.restore()
    if r>22.04:
        with layer(c,1,(2,0)): [draw(r-.012*i/5) for i in range(5,-1,-1)]
    else:
        with layer(c,al,b): draw(r)
    c.drawRect(skia.Rect.MakeXYWH(0,850,W,230),skia.Paint(Shader=skia.GradientShader.MakeLinear([skia.Point(0,850),skia.Point(0,1062)],[0x000C0C0C,0xFF0C0C0C])))
    if 20.7<r<21.99:
        hx=curve(r,[(20.72,1230),(20.80,1208),(20.96,1150),(21.2,1102),(21.44,1096),(21.60,1066),(21.8,1072),(21.98,1090)]); hy=curve(r,[(20.72,1000),(20.80,888),(20.92,640),(21.04,500),(21.2,429),(21.44,441),(21.6,450),(21.8,448),(21.98,462)]); hand(c,hx,hy,curve(r,[(20.72,230),(21.0,252),(21.46,240),(21.6,176),(21.84,168),(21.92,110),(21.98,6)]),curve(r,[(20.72,-24),(20.9,-16),(21.1,-6)]),alpha=pr(r,20.72,20.86),fold=curve(r,[(20.72,.55),(20.96,.8),(21.1,1)]))
def scene(c,T):
    r=round(T-1.24,3); menu(c,r) if r<19.11 else lst(c,r)
