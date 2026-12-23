"""You shipped it, the pop-ups, the count, Now you can, Break it. r = time in the reference; film time = r + 1.24"""
from lib import *
from s2 import flag,FLAG,B,wordx
def fit(c,words,x0,x1,base,size,cols,skip=(),font="Bold"):
    """words set to an exact width by opening or closing the letter spacing"""
    n=sum(len(w) for w in words)-len(words); w0=sum(width(w,size,font=font) for w in words); sp=.235*size
    tr=(x1-x0-w0-sp*(len(words)-1))/max(1,n)/size; k=1.
    if tr>.0: k=1; 
    x=x0
    for i,w in enumerate(words):
        if i not in skip: text(c,w,x,base,size,cols[i],"l",font=font,track=tr)
        x+=width(w,size,font=font,track=tr)+sp
SX=[(8.92,640,1300),(8.96,510,1410),(9.0,462,1456),(9.04,442,1478),(9.12,404,1516),(9.2,376,1544),(9.28,356,1564),(9.36,338,1582),(9.44,326,1596),(9.56,312,1610),(9.72,302,1620),(9.88,292,1628),(9.96,280,1640),(10.0,270,1652),(10.04,256,1664),(10.08,220,1702)]
SW=["You","shipped","it"]
def shipped(c,r):
    f=lambda q,i:curve(q,[(a[0],a[i]) for a in SX]); b=curve(r,[(8.92,20),(8.96,11),(9.0,4),(9.06,0)]); hot=1-pr(r,8.94,9.2); red=lerpc(RED,0xFFFF8A78,hot)
    def d(q): fit(c,SW,f(q,1),f(q,2),540+S1*.37,S1*curve(q,[(8.92,.90),(9.2,.96),(9.9,1.0),(10.1,1.04)]),[WHITE,red,red])
    n=6 if r<9.4 or r>9.93 else 0; sp=.085 if r<9.4 else .036
    with layer(c,cl((r-8.88)/.04),(b*1.6,b)):
        if n: [d(r-sp*i/n) for i in range(n,-1,-1)]
        else: d(r)
S1=1326/(sum(width(w,1,font="Bold") for w in SW)+.47)
PPL=[("New user: Riya 🎉","Found your app on a friend’s","phone • stayed for an hour","R",(0xFFFF9A62,0xFFE4572E)),("New user: Kabir 🎉","Tried your app on the train •","told four people about it","K",(0xFF7FB2FF,0xFF2F5BD8)),("New user: Meera 🎉","Moved her whole team in •","twelve people in one go","M",(0xFF7BE0A8,0xFF1E9E62))]
_emo=skia.Typeface("Apple Color Emoji")
def card(c,i,cx,cy,w,h,alpha=1.,bright=0.):
    """drawn once at 893x185, then scaled: width and height separately, so it can squash like the reference"""
    t,a,b,ini,g=PPL[i]; c.save(); c.translate(cx,cy); c.scale(w/893,h/185); c.translate(-893/2,-185/2)
    with layer(c,alpha):
        c.drawRRect(rrect(0,0,893,185,44),P(lerpc(0xFF171717,0xFF1C1C1C,bright))); c.drawRRect(rrect(.7,.7,891.6,183.6,43),P(0xFF3A3A3A,stroke=1.4))
        q=skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeLinear([skia.Point(48,40),skia.Point(150,146)],list(g))); c.drawCircle(98,92,51,q); text(c,ini,98,92+20,56,WHITE,font="Bold",track=0)
        c.drawRRect(rrect(120,113,31,31,8),P(RED)); flag(c,136,129,19,WHITE)
        s=t.replace(" 🎉",""); x,ww=text(c,s,196,63,33.5,WHITE,"l",font="inter",wght=560,track=0); c.drawString("🎉",x+ww+12,62,skia.Font(_emo,31),skia.Paint(AntiAlias=True))
        for k,l in enumerate((a,b)): text(c,l,196,108+k*35,27.5,0xFFE9E9E9,"l",font="inter",wght=400,track=0)
        text(c,"now",825,58,24,0xFF9A9A98,"r",font="inter",wght=400,track=0)
    c.restore()
def side(c,r):
    x=curve(r,[(10.12,196),(10.2,176),(10.4,162),(10.88,139),(11.26,124)]); x2=curve(r,[(10.12,1668),(10.2,1690),(10.4,1705),(10.88,1732),(11.26,1744)]); s=S1*1.02
    text(c,"You",x,540+s*.37,s,WHITE,"l",**B); text(c,"it",x2,540+s*.37,s,RED,"r",**B)
def pop(t,f=2.7,z=.40): return max(.02,spring(t,f,z))
def popups(c,r):
    if r<11.28:
        side(c,r); k=curve(r,[(10.08,.30),(10.12,.70),(10.16,.90),(10.20,1.0),(10.28,1.03),(10.36,1.02),(10.44,.98),(10.52,.90),(10.60,.87),(10.68,.92),(10.76,.98),(10.84,1.0),(11.26,.98)]); up=curve(r,[(10.70,0),(10.80,14),(10.92,34),(11.06,-90),(11.16,-104),(11.26,-107)])
        up=560*0+curve(r,[(10.72,535),(10.84,552),(10.92,562),(11.0,520),(11.1,446),(11.18,434),(11.27,430)])
        if r>10.76:
            q=pop(r-10.78,2.4,.5); card(c,1,1036,curve(r,[(10.78,860),(10.88,772),(11.0,716),(11.1,640),(11.18,626),(11.27,623)]),mix(500,800,q),165*mix(.35,1.,pop(r-10.80,2.0,.5)))
        card(c,0,1034,up,893*k*mix(1,.965,pr(r,10.8,11.2)),185*k)
        return
    # the jump in: same cards 1.8 times bigger, one more pushes up from below, everything keeps floating
    y=curve(r,[(11.28,310),(11.36,286),(11.5,240),(11.64,222),(11.8,196),(11.96,160),(12.08,96)]); q=pop(r-11.24,2.2,.42); w2=1596*mix(1,.992,pr(r,11.3,11.6)); gap=curve(r,[(11.28,316),(11.4,326),(11.62,332),(11.8,358),(11.96,378),(12.06,392)])
    b=curve(r,[(11.92,0),(12.08,1)]); g=curve(r,[(11.98,1),(12.08,1.5)])
    with layer(c,1,(0,curve(r,[(11.96,0),(12.08,9)])),bright=(g,0)):
        card(c,0,938,y-gap-8,1596,336,bright=b); card(c,2,940,y+gap,1640*mix(.80,1.,q),350*mix(.62,1.,pop(r-11.26,1.9,.45)),bright=b); card(c,1,938,y,w2,342,bright=b)
def num(r):
    v=curve(r,[(12.04,12),(12.4,1460),(12.6,2890),(12.8,4300),(13.0,5644),(13.3,8300),(13.56,9340),(13.8,9465)]); return f"{int(round(v)):,}"
def balance(c,r):
    """the words and the number sit on one card in space: it lands, shrinks, turns away"""
    y=curve(r,[(12.08,150),(12.12,122),(12.16,84),(12.24,56),(12.4,30),(12.6,10),(12.84,0),(13,0)]); hot=1-pr(r,12.08,12.36); b=curve(r,[(12.08,16),(12.16,9),(12.28,3),(12.4,0)])
    s=curve(r,[(12.84,1),(12.88,.985),(12.92,.922),(12.96,.815),(13.0,.746),(13.08,.68),(13.16,.645),(13.24,.63),(13.4,.60),(13.6,.555),(13.8,.54),(14.3,.532),(14.44,.545)])
    ry=curve(r,[(13.0,0),(13.16,-6),(13.28,-22),(13.40,-40),(13.52,-50),(13.7,-55),(14.0,-57),(14.3,-59),(14.44,-64)]); cx=curve(r,[(13.12,960),(13.24,925),(13.36,740),(13.48,570),(13.6,510),(13.8,490),(14.3,474),(14.44,520)])
    def d(q,e=1.):
        s_=curve(q,[(12.84,1),(12.88,.985),(12.92,.922),(12.96,.815),(13.0,.746),(13.08,.68),(13.16,.645),(13.24,.63),(13.4,.60),(13.6,.555),(13.8,.54),(14.3,.532),(14.44,.545)]); ry_=curve(q,[(13.0,0),(13.16,-6),(13.28,-22),(13.40,-40),(13.52,-50),(13.7,-55),(14.0,-57),(14.3,-59),(14.44,-64)]); cx_=curve(q,[(13.12,960),(13.24,925),(13.36,740),(13.48,570),(13.6,510),(13.8,490),(14.3,474),(14.44,520)])
        c.save(); c.translate(cx_-960-72*io(pr(q,13.12,13.6),2),0); c.concat(persp(960,560,ry=ry_,d=980,s=s_)); c.translate(0,y)
        text(c,"People using it",236,330,96,WHITE,"l",font="Regular",track=-.005); text(c,num(r),200,700,446,WHITE,"l",font="Bold",track=-.004); text(c,"Today",236,846,96,lerpc(0xFF8A8A84,0xFFB9B9B6,hot),"l",font="Light" if 0 else "Regular",track=-.005); c.restore()
    move=13.28<r<13.72 or r>14.28; n=6 if move or r<12.3 else 0
    if hot>0 or move:
        a=max(hot*.9,.75*math.exp(-((r-13.52)/.12)**2),pr(r,14.28,14.4))
        with layer(c,a,(2,14 if hot>0 else 9)): d(r); d(r)
    with layer(c,1,(0,b)): 
        if n: [d(r-(.045 if r>14.3 else .012 if r>13 else .03)*i/n) for i in range(n,-1,-1)]
        else: d(r)
    line(c,r)
LN=[(0,0),(45,-4),(87,-34),(140,-29),(197,-54),(258,-50),(315,-84)]
@functools.lru_cache(None)
def linepath():
    p=skia.Path(); L=[(x*2.133,y*2.133) for x,y in LN]; p.moveTo(*L[0])
    for i in range(1,len(L)-1):                    # straight runs with rounded corners, like the reference
        a,b,d=L[i-1],L[i],L[i+1]; f=lambda u,v,k:(u[0]+(v[0]-u[0])*k,u[1]+(v[1]-u[1])*k); r1=min(.45,34/math.dist(a,b)); r2=min(.45,34/math.dist(b,d)); p.lineTo(*f(b,a,r1)); p.quadTo(*b,*f(b,d,r2))
    p.lineTo(*L[-1]); return p,skia.PathMeasure(p,False)
def line(c,r):
    if r<13.30: return
    p,m=linepath(); u=curve(r,[(13.30,0),(13.40,.06),(13.56,.40),(13.76,.60),(14.0,.74),(14.24,.86),(14.36,1.0),(14.46,1.14)]); x=curve(r,[(13.30,900),(13.40,940),(13.56,940),(13.8,900),(14.3,876),(14.46,850)]); s=curve(r,[(13.30,.55),(13.4,.82),(13.56,.86),(13.8,.94),(14.3,1.0),(14.46,1.08)])
    L=m.getLength(); q=skia.Path(); m.getSegment(0,L*min(u,1),q,True); pos,tan=m.getPosTan(L*min(u,1)); c.save(); c.translate(x,617); c.scale(s,s); ex=max(0,u-1)*900; pos=skia.Point(pos.x()+ex,pos.y()-ex*.55)
    if ex: q.lineTo(pos)
    c.drawPath(q,P(BLUE,stroke=mix(9,17,pr(r,13.5,14.4)))); rad=curve(r,[(13.30,6),(13.36,20),(13.56,22),(14.0,28),(14.3,36),(14.36,40),(14.46,66)]); c.drawCircle(pos,rad,P(BLUE)); c.restore()
# ---- words on a plane: the four corners are measured, the plane does the rest
def plane(c,box,quad,draw):
    m=skia.Matrix(); m.setPolyToPoly([skia.Point(*p) for p in((box[0],box[1]),(box[2],box[1]),(box[2],box[3]),(box[0],box[3]))],[skia.Point(*p) for p in quad]); c.save(); c.concat(m); draw(); c.restore()
NC=["Now","you","can"]
#       r     x-left x-right  left cap,base   right cap,base
NQ=[(14.60,278,1150,500,640,330,560),(14.64,286,1236,500,640,315,556),(14.72,304,1384,498,637,290,550),(14.80,314,1452,497,636,275,546),(14.96,326,1526,495,634,261,542),(15.04,344,1544,497,634,252,540),(15.12,378,1550,502,634,236,538),(15.20,438,1538,510,632,210,534),(15.24,486,1512,516,630,190,530),(15.28,620,1440,522,628,150,524)]
def nowcan(c,r):
    f=lambda q,i:curve(q,[(a[0],a[i]) for a in NQ]); k=2 if r>14.62 else (1 if r>14.58 else 0)
    if r<14.62:
        i=int(round((r-14.48)*FPS)); c.clear([0xFFF6F6F6,BG,0xFFF6F6F6,BG][i]); col=[0xFF0C0C0C,RED,0xFF0C0C0C,RED][i]
    else: col=grey(mix(.93,1,flick(r)))
    def d(q):
        S=300; tr=curve(q,[(14.60,-.05),(14.8,-.028),(15.0,-.012),(15.24,0)]); ws=[width(w,S,font="Bold",track=tr) for w in NC]; sp=curve(q,[(14.6,.13),(14.8,.17),(15.0,.21)])*S; tot=sum(ws)+2*sp
        def dr():
            x=0
            for j,w in enumerate(NC):
                if j<=k and not(r<14.62 and i%2==0): text(c,w,x,216,S,col,"l",font="Bold",track=tr)
                x+=ws[j]+sp
        plane(c,(0,0,tot,216),[(f(q,1),f(q,3)),(f(q,2),f(q,5)),(f(q,2),f(q,6)),(f(q,1),f(q,4))],dr)
    if r>15.22: [d(r-.022*i/6) for i in range(6,-1,-1)]
    else: d(r)
BQ=[(15.26,790,1150,250,430,560,705),(15.28,768,1182,264,446,548,700),(15.32,602,1268,345,580,490,650),(15.36,565,1290,364,574,482,644),(15.44,528,1332,392,586,470,640),(15.52,514,1354,412,606,464,634),(15.60,512,1370,430,618,460,630),(15.72,514,1382,444,626,456,628),(15.88,518,1392,450,628,452,628),(16.04,520,1396,452,628,452,628)]
@functools.lru_cache(None)
def morph_pts():
    """outline of the flag and of the B, walked round with the same number of steps"""
    def walk(p,n=360):
        m=skia.PathMeasure(p,True); L=m.getLength(); a=np.array([[q.x(),q.y()] for q in (m.getPosTan(L*i/n)[0] for i in range(n))]); s=np.argmin(a[:,0]+a[:,1]*1.0); a=np.roll(a,-s,0); ar=np.sum(a[:,0]*np.roll(a[:,1],-1)-np.roll(a[:,0],-1)*a[:,1]); return a if ar>0 else np.vstack([a[:1],a[:0:-1]])
    b=textpath("B","Bold",0.); cs=[]; it=skia.PathMeasure(b,True)
    while True:
        q=skia.Path(); L=it.getLength(); it.getSegment(0,L,q,True); q.close(); cs.append((L,q))
        if not it.nextContour(): break
    cs.sort(key=lambda z:-z[0]); f=skia.Path(); f.moveTo(6,2); f.lineTo(21,2); f.lineTo(21,16); f.cubicTo(45,0,62,24,98,10); f.lineTo(98,70); f.cubicTo(62,86,45,62,21,76); f.lineTo(21,128); f.lineTo(6,128); f.close(); return walk(f),walk(cs[0][1]),[walk(q) for _,q in cs[1:]]
def bflag(c,u,base,size,color,tall):
    f,b,holes=morph_pts(); bb=b*size; bb[:,1]+=base; H0,H1=bb[:,1].min(),bb[:,1].max(); h=H1-H0; ff=np.stack([(f[:,0]-6)/92*(bb[:,0].max()-bb[:,0].min())*1.0+bb[:,0].min(),(f[:,1]-2)/126*h*tall+H0-h*(tall-1)*.62],1); p=skia.Path(); p.addPoly([skia.Point(*map(float,v)) for v in ff*(1-u)+bb*u],True)
    for q in holes:
        a=q*size; a[:,1]+=base; ce=a.mean(0); a=ce+(a-ce)*cl(u*1.6-.6)
        if u>.4: p.addPoly([skia.Point(*map(float,v)) for v in a[::-1]],True)
    p.setFillType(skia.PathFillType.kEvenOdd); c.drawPath(p,P(color))
def breakit(c,r,dark=0.):
    f=lambda q,i:curve(q,[(a[0],a[i]) for a in BQ]); S=300; hot=math.exp(-((r-15.33)/.075)**2) if r<15.62 else 0
    b=dict(font="Bold",track=-.004); wB=width("B",S,**b); rest="reak"; wr=width("Break",S,**b); tot=wr+.235*S+width("it",S,**b); u=io(pr(r,15.88,16.04),2); tall=curve(r,[(15.28,.8),(15.4,.92),(15.6,1.16),(15.8,1.24),(15.9,1.18),(16.04,1)])
    def d(q,w=WHITE,rd=RED):
        def dr():
            bflag(c,u,216,S,lerpc(rd,w,pr(u,.55,1)),tall); x=wB+(shape("Br","Bold",-.004)[0][1][2]-shape("Br","Bold",-.004)[0][0][3])*S*0
            text(c,"reak",wr-width("reak",S,**b),216,S,w,"l",**b); text(c,"it",tot,216,S,w,"r",**b)
        plane(c,(0,0,tot,216),[(f(q,1),f(q,3)),(f(q,2),f(q,5)),(f(q,2),f(q,6)),(f(q,1),f(q,4))],dr)
    if hot>.05:
        with layer(c,hot*.85,(3,15)): d(r,WHITE,0xFFFF6A60); d(r,WHITE,0xFFFF6A60)
    if r<15.56: [d(r-.036*i/6) for i in range(6,-1,-1)]
    else: d(r)
def scene(c,T):
    r=round(T-1.24,3)
    if r<10.11: shipped(c,r)
    elif r<12.07: popups(c,r)
    elif r<14.47: balance(c,r)
    elif r<15.27: nowcan(c,r)
    else: breakit(c,r)
