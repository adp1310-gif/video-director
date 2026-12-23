"""How this film's sound was made. Read it, don't run it: snd/ (the original's sound, the separated voice, our takes) isn't in the skill.
   The original's own music and effects under our picture, with our voice.
   T 0-2.22: its pad (stretched) + its word clicks on OUR words | 2.22-6.1: its bed without the voice, on our pictures | from 6.1: its sound untouched"""
import numpy as np,subprocess,re,sys
from scipy import signal as sg, ndimage as nd
SR=48000; N=int(39.4*SR); S="snd/"
def load(p,af="anull",ss=0,t=60): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-ss",str(ss),"-t",str(t),"-i",p,"-af",af,"-ac","2","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout,np.float32).reshape(-1,2).astype(float)
def run(a,af): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-f","f32le","-ar",str(SR),"-ac","2","-i","-","-af",af,"-f","f32le","-"],input=a.astype(np.float32).tobytes(),capture_output=True).stdout,np.float32).reshape(-1,2).astype(float)
def save(a,n): subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(SR),"-ac","2","-i","-","-c:a","pcm_s24le",n],input=a.astype(np.float32).tobytes())
def fade(a,i=.01,o=.01):
    a=a.copy(); n,m=int(i*SR),int(o*SR); a[:n]*=np.sin(np.linspace(0,np.pi/2,n))[:,None]; a[len(a)-m:]*=np.cos(np.linspace(0,np.pi/2,m))[:,None]; return a
def put(b,a,t,g=1.):
    i=int(round(t*SR)); n=min(len(a),N-i); b[i:i+n]+=a[:n]*g
cut=lambda a,x,y:a[int(round(x*SR)):int(round(y*SR))]
def split(a):                                     # steady part / clicks
    f,t,Z=sg.stft(a.T,SR,nperseg=2048,noverlap=1536); m=np.abs(Z); h=nd.median_filter(m,(1,1,41)); p=nd.median_filter(m,(1,41,1)); w=h**2/(h**2+p**2+1e-12)
    return [sg.istft(Z*k,SR,nperseg=2048,noverlap=1536)[1].T[:len(a)] for k in(w,1-w)]
ref,rest,voc=load(S+"ref.wav"),load(S+"sep/htdemucs_ft/head/no_vocals.wav"),load(S+"sep/htdemucs_ft/head/vocals.wav")
bed=rest.copy(); i,j=int(1.655*SR),int(2.95*SR); bed[i:j]+=fade(voc[i:j],.03,.2)          # the whoosh the separator filed under "voice"
steady,_=split(cut(rest,.12,1.30)); _,clicks=split(cut(rest,2.2,3.0))
hf=np.abs(sg.sosfilt(sg.butter(4,2500,"high",fs=SR,output="sos"),clicks.mean(1))); pk=[k for k in sg.find_peaks(hf,height=hf.max()*.3,distance=int(.09*SR))[0]]; print("clicks in the original at",[round(2.2+k/SR,2) for k in pk])
c0=pk[1]; click=fade(clicks[c0-int(.006*SR):c0+int(.075*SR)],.003,.04)
_,early=split(cut(rest,.05,1.25)); lv=np.abs(early).max()*.8/np.abs(click).max()
B=np.zeros((N,2)); X=2.22; pad=run(steady,f"atempo={len(steady)/SR/(X+.12):.4f}"); put(B,fade(pad[:int((X+.06)*SR)],.05,.06),0)
for t in(0.0,.12,.32,.56,.72,1.0,1.32,1.52,1.68): put(B,click,t+.004,lv)
A=6.10; put(B,fade(cut(bed,X-.92-.06,A-.92+.05),.06,.05),X-.06)
q=5.17                                              # voice is over: from here the original as it is
put(B,fade(cut(bed,A-1.24-.05,q+.03),.05,.03),A-.05); put(B,fade(cut(ref,q,37.48),.03,.3),q+1.24)
# our voice: (take, [(from, to, film time, speed)])
TAKES={"nathan":("nathan2",[(0,1.42,0,1.),(1.50,2.30,1.30,1.),(2.42,3.36,2.20,1.),(3.56,4.80,4.00,1.05),(5.02,6.5,5.04,.93)]),
       "chris":("chris2",[(0,1.50,0,1.06),(1.60,2.46,1.29,1.06),(2.58,3.62,2.20,1.05),(3.94,5.2,3.98,1.08),(5.40,6.9,5.04,.95)]),
       "hank":("hank1",[(0,1.50,0,1.06),(1.58,2.40,1.29,1.05),(2.54,3.50,2.20,1.03),(3.78,5.2,3.96,1.1),(5.42,6.95,5.04,.96)])}
def voice(k):
    f,ph=TAKES[k]; a=load(S+f"v/{f}.mp3","highpass=f=75,equalizer=f=250:t=q:w=1:g=-1.5,equalizer=f=3500:t=q:w=1:g=2.5,acompressor=threshold=-22dB:ratio=3:attack=6:release=110:makeup=2"); V=np.zeros((N,2))
    for x,y,t,sp in ph: put(V,fade(run(cut(a,x,min(y,len(a)/SR)),f"atempo={sp}"),.008,.03),t)
    e=np.sqrt(np.maximum(nd.uniform_filter1d((V**2).mean(1),int(.05*SR)),0)); on=e>e.max()*.1; return V*(10**(-9.3/20)/np.sqrt((V[on]**2).mean()))     # as loud as theirs
LU=lambda f:[float(re.findall(k+r":\s+(-?[\d.]+)",subprocess.run(["ffmpeg","-hide_banner","-i",f,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr)[-1]) for k in("I","Peak")]
save(B*.5,S+"bed.wav")
def loud(a): save(a,S+"_l.wav"); return LU(S+"_l.wav")[0]
goal=loud(cut(ref,0,5.1))-loud(cut(ref,5.7,20))          # how far their spoken opening sits under their music
body=loud(cut(ref,5.7,20))
for k in TAKES:
    v=voice(k); g=0.
    for _ in range(4): g+=goal-(loud(cut(B+v*10**(g/20),0,6.02))-body)
    print(k,"voice moved by",round(g,1),"dB; opening against music, theirs",round(goal,1))
    save((B+v*10**(g/20))*10**(-3.6/20),S+"_p.wav"); subprocess.run(["ffmpeg","-v","error","-y","-i",S+"_p.wav","-af","aresample=192000,alimiter=limit=0.80:attack=2:release=50:level=0,aresample=48000","-c:a","pcm_s24le",S+f"mix_{k}.wav"]); print(k,"loudness, peak",LU(S+f"mix_{k}.wav"))
print("original",LU(S+"ref.wav"))
