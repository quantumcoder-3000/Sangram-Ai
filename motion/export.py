exec(open("studio.py",encoding="utf8").read())
import base64
import imageio_ffmpeg as ff
mode={'Reels':'v','YouTube':'h','Square':'s'}[sys.argv[1]]
def encode(name,frames,audio=False):
 options=['-i','sound.wav','-c:a','aac','-b:a','256k'] if audio else ['-an']
 proc=subprocess.Popen([ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0',*options,'-c:v','libx264','-preset','veryfast','-threads','2','-crf','16','-maxrate','20M','-bufsize','30M','-g','48','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',name],stdin=subprocess.PIPE)
 for j in range(frames):
  im=sample(j)
  proc.stdin.write(memoryview(im))
  if j%100==0:print(j,round(time.monotonic()-startTime,1),flush=True)
 proc.stdin.close()
 assert proc.wait()==0
 cap=cv2.VideoCapture(name)
 assert cap.isOpened() and int(cap.get(7))==frames and cap.get(3)==W and cap.get(4)==H
 assert abs(cap.get(5)-24)<.001
 print('verified',name,W,H,frames,'frames')
 cap.release()

def sound_design():
 import wave
 from scipy import signal
 sr=48000
 length=632/24
 track=np.zeros((round(length*sr),2))
 rng=np.random.default_rng(82024)
 def times(d):return np.arange(round(sr*d))/sr
 def add(t,s,g=1,p=0):
  i=round(t*sr)
  if i<0:s=s[-i:];i=0
  s=s[:len(track)-i]*g
  pan=np.broadcast_to(p,s.shape)
  track[i:i+len(s)]+=s[:,None]*np.sqrt(np.stack((.5-.5*pan,.5+.5*pan),1))
 def noise(t,a,b):
  flt=signal.butter(2,[a,b],fs=sr,btype='bandpass',output='sos')
  x=signal.sosfilt(flt,rng.normal(size=len(t)))
  return x/(x.std()+1e-6)
 def body(t,f=87,r=.14,fm=5):
  return np.sin(2*pi*(t*f+fm*(1-np.exp(-t*28))))*np.exp(-t/r)*(1-np.exp(-880*t))
 def bump(at,l=1,pan=0,q=1):
  t=times(.62)
  add(at,body(t,64*q,.123,4.87)+.45*body(t,126*q,.04,4)+.17*noise(t,82,850)*np.exp(-51*t),l*.48,pan)
 def flick(at,l=1,pan=0):
  t=times(.07);k=rng.uniform(.85,1.21)
  x=(noise(t,580,3397)*.23+noise(t,3350,9410)*.17)*np.exp(-t*171)+.22*body(t,482*k,.015,.26)+.12*body(t,972*k,.008,.47)
  add(at,x,l,pan);add(at+.036,x[::-1]*np.linspace(0,.47,len(t)),l*.61,pan)
 def popfx(at,f,l=1,p=0):
  t=times(.42);sig=np.sin(2*pi*np.cumsum(f*(1-.62*np.exp(-t*35)))/sr)
  add(at,(sig+.2*sig**3)*np.exp(-26*t)*(1-np.exp(-710*t)),.34*l,p)
 def swoop(at,d=.5,l=1,side=1):
  t=times(d);u=t/d;env=np.sin(pi*u)**3
  sweep=np.sin(np.cumsum(200*(1-u)**3+36)*2*pi/sr)
  add(at-d*.56,env*(noise(t,78,448)*.127+noise(t,600,2100)*.033+noise(t,2654,8922)*.009+.134*sweep*env),l,side*(1.58*u-.8))
 def ring(at,f,l=.11,pan=0,r=.24):
  t=times(1.95)
  a=body(t,f,r,.026)+.46*body(t,2.712*f,.44*r,.08)+.19*body(t,4.176*f,r*.23,.04)
  add(at,a,l,pan)
 def paper(at,side):
  for j in range(5):
   t=times(.14);add(at+.05*j+.004*j*j,body(t,169+85*j,.021,.7)+noise(t,1440,6930)*np.exp(-72*t)*.61,.096/(1+j*.27),side*(1-j*.3))
 def punch(at,side):
  t=times(.55)
  bump(at,1.45,-side*.035,.86);swoop(at-.116,.38,.79,side)
  add(at+.005,(noise(t,177,1100)*.339+noise(t,1890,6720)*.1)*np.exp(-39*t)+.21*body(t,184,.04,3.28),.87,side*.16)
  for j in range(9):
   flick(at+rng.uniform(.05,.4),.175,rng.uniform(-.88,.88))
 # Ambience and tactile punctuation, all sounds generated from scratch.
 for a,d in [(0,2.85),(2.46,3.9),(5.69,3.56),(8.39,2.84),(10.46,3.67),(13,3.11),(15.44,3.11),(17.96,3.16),(20.38,3.31),(23.42,2.88)]:
  t=times(d);add(a,(noise(t,49,242)+.35*noise(t,1350,5310))*np.sin(pi*t/d)**2,.012,.46*np.sin(7*t/d))
 bump(.01,.67);swoop(.17,.28,.43)
 for a,f,p in [(.18,548,-.37),(.72,734,.38)]:
  popfx(a,f,.9,p);bump(a,.56,p,1.86);flick(a,.31,p)
 ring(.82,1348,.08,.39,.16);swoop(1.43,.52,.61,-1)
 flick(1.71,.72,.14);flick(2.205,1.19,.22);bump(2.22,.62,0,1.8)
 swoop(2.57,.75,1.18,1);paper(2.4,-.6);bump(2.78,.82)
 swoop(3.16,.58,.56,-1);flick(3.51,.83);ring(3.59,1416,.128,-.4,.48)
 popfx(3.43,418,.84,-.26);popfx(3.7,684,.72,.3)
 swoop(4.83,1,1.01,-1);bump(5.09,.79);swoop(5.23,.39,.49)
 flick(5.91,1.6,.11);bump(5.94,.79,0,1.42);popfx(6.01,657,.75,.06)
 for j in range(8):ring(6.04+j*.029,1160+rng.uniform(0,1401),.036,-.62+.16*j,.132)
 swoop(7.45,1.24,1.18,1);bump(7.61,1.24)
 for a,p in [(7.72,-.43),(7.97,.31),(8.34,-.44),(8.92,.46),(9.54,-.54)]:
  swoop(a,.39,.44,2*p);flick(a,.81,p);bump(a,.53,p,1.53)
  ring(a+.048,734+rng.uniform(0,850),.053,p,.17)
 paper(8.31,.63);swoop(9.39,.71,1.08,-1);paper(9.36,-.67)
 for a,d in [(9.72,.92),(11.11,.54)]:
  t=times(d);u=t/d
  add(a,(noise(t,678,2036)*.034+noise(t,2110,9910)*.036)*(.87+.26*np.sin(48*u)+.13*np.sin(218*u))*np.sin(pi*u)**.64,1,u*1.1-.56)
  flick(a,.61,-.49);bump(a,.29,-.49,2.15)
 swoop(10.97,.91,.76);bump(11.51,.72);swoop(11.91,.57,.49)
 paper(12.86,.49);swoop(13.04,.69,.94);bump(13.27,.8)
 punch(13.91,-1);punch(14.88,1);ring(14.91,968,.079,.022,.33)
 swoop(15.54,.69,.87,-1);swoop(15.87,.52,.47)
 popfx(15.69,381,.75,-.33);popfx(15.92,527,.73,-.18)
 for a in [16.26,16.49,16.61]:paper(a,.32)
 bump(16.6,.91,.23);popfx(16.62,436,.91,.24)
 swoop(17.83,.69,.96,-1);bump(18.18,.75)
 for j in range(3):
  p=(j-1)*.46;at=18.24+j*.176
  popfx(at,517+163*j,.82,p);flick(at,.71,p);bump(at,.39,p,1.52)
 ring(18.87,1341,.079,.48);ring(18.902,2748,.044,.45,.23)
 swoop(19.02,.47,.54,-1);swoop(20.44,.96,1.17,-1);bump(20.61,.98);flick(20.71,.91)
 for j in range(23):ring(20.75+rng.uniform(0,2.16),rng.uniform(1440,3410),.009,rng.uniform(-.79,.79),.22)
 swoop(22.24,.78,.89,-1);bump(22.51,.86);swoop(23.36,.78,1.08)
 bump(23.79,.92);ring(23.83,684,.138,-.17,.62);ring(23.886,1358,.067,.19,.42)
 flick(24.24,.64);ring(24.3,1789,.042,.44,.49)
 for i in (0,1):
  ir=noise(times(.65),181,7100)*np.exp(-times(.65)*9.8)*.003
  track[:,i]+=signal.fftconvolve(track[:,i],ir)[:len(track)]
 track=np.tanh(track*2.36)*.788*np.clip((length-times(length))/.31,0,1)[:,None]
 with wave.open('sound.wav','wb') as o:
  o.setparams((2,2,sr,len(track),'NONE','NONE'));o.writeframes((track*32767).astype('<i2').tobytes())
 print('TEST: stereo sound',len(track),'samples, dB peak',20*np.log10(abs(track).max()),'RMS',20*np.log10((track**2).mean()**.5))

def sample(i):
 # Integrate a short shutter over fast camera and object movement.
 t=i/24
 if any(a<t<b for a,b in [(0,.41),(2.28,3.55),(4.46,5.24),(7.11,9.75),(10.32,11.38),(12.90,13.49),(13.63,14.10),(14.60,15.05),(15.56,16.54),(17.55,18.37),(20.14,21.04),(22.01,22.52),(23.03,23.84)]):
  x=render(i-.192)
  y=render(i)
  z=render(i+.192)
  return cv2.addWeighted(cv2.addWeighted(x,.5,z,.5,0),.58,y,.42,0)
 return render(i)
def validate(name):
 import hashlib
 pcm=subprocess.check_output([ff.get_ffmpeg_exe(),'-loglevel','error','-xerror','-i',name,'-map','0:a:0','-ar','48000','-ac','2','-f','f32le','-'])
 decoded=np.frombuffer(pcm,np.float32).reshape((-1,2))
 assert abs(len(decoded)-1264000)<=1024 and np.isfinite(decoded).all()
 assert .005<np.sqrt((decoded**2).mean())<.5
 assert (abs(decoded).max()<1)
 print('TEST: AAC frames',len(decoded),'peak',abs(decoded).max(),'file bytes',os.stat(name).st_size,'digest',hashlib.sha256(Path(name).read_bytes()).hexdigest())
 cap=cv2.VideoCapture(name);stills=[];index=0
 for index in range(632):
  ok,v=cap.read()
  assert ok, 'Video decode failed at %d'%index
  if index in (6,38,60,82,100,130,142,154,195,215,241,286,326,334,357,390,410,443,473,492,514,549,580,614):
   stills.append(cv2.resize(v,(W//5,H//5),interpolation=cv2.INTER_AREA))
 assert not cap.read()[0]
 cap.release()
 cols=6 if mode=='v' else 4 if mode=='s' else 3
 still=np.vstack([np.hstack(stills[j:j+cols]) for j in range(0,len(stills),cols)])
 buf=cv2.imencode('.jpg',still,[cv2.IMWRITE_JPEG_QUALITY,82])[1]
 data=base64.b64encode(buf).decode('ascii')
 for j in range(0,len(data),4096):print('FRAMECHECK~'+data[j:j+4096]+'~')
 print('TEST: decoded all 632 frames',name)
if __name__=='__main__':
 startTime=time.monotonic()
 init(mode,1080)
 sound_design()
 name='Sangram-AI-Arena-'+sys.argv[1]+'.mp4'
 encode(name,632,True)
 validate(name)
