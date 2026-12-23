"""render.py out.mp4 first last [scale]: frames piped straight into the encoder"""
import sys,subprocess,time
from lib import *; import film
o,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); s=frame(); t0=time.time()
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s","1920x1080","-r","25","-i","-","-vf","format=yuv420p","-c:v","libx264","-preset","medium","-crf","12","-threads","3",o],stdin=subprocess.PIPE)
for f in range(a,b):
    c=s.getCanvas(); c.save(); c.resetMatrix(); c.clear(BG); film.scene(c,round(f/25,3)); c.restore(); p.stdin.write(s.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
p.stdin.close(); p.wait(); print(o,b-a,"frames",round(time.time()-t0),"s")
