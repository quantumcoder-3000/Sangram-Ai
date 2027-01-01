exec(open("studio.py",encoding="utf8").read())
import base64
import imageio_ffmpeg as ff
mode={'Reels':'v','YouTube':'h','Square':'s'}[sys.argv[1]]
def overview(shots,cols):
 init(mode,180)
 refs=[sample(i*24) for i in shots]
 still=np.vstack([np.hstack(refs[j:j+cols]) for j in range(0,len(refs),cols)])
 buf=cv2.imencode('.jpg',still[:,:,::-1],[int(cv2.IMWRITE_JPEG_QUALITY),75])[1]
 data=base64.b64encode(buf).decode('ascii')
 for j in range(0,len(data),4096):print('FRAMECHECK~'+data[j:j+4096]+'~')
def encode(name,frames,audio=False):
 options=['-i','sound.wav','-c:a','aac','-b:a','256k'] if audio else ['-an']
 proc=subprocess.Popen([ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','24','-i','pipe:0',*options,'-c:v','libx264','-preset','veryfast','-threads','2','-crf','16','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',name],stdin=subprocess.PIPE)
 for j in range(frames):
  im=sample(j)
  proc.stdin.write(memoryview(im))
  if j%100==0:print(j,flush=True)
 proc.stdin.close()
 assert proc.wait()==0
 cap=cv2.VideoCapture(name)
 assert cap.isOpened() and int(cap.get(7))==frames and cap.get(3)==W and cap.get(4)==H
 assert abs(cap.get(5)-24)<.001
 print('verified',name,W,H,frames,'frames')
 cap.release()
def sample(i):return render(i)
overview([.42,1.8,2.59,3.17,4.15,5.03,5.81,6.61,7.55,8.51,9.93,10.92,11.95,12.71,13.50,13.93,14.41,15.00,16.03,16.96,17.83,18.65,19.82,20.57,21.52,22.17,22.78,23.24,24.18,25.65],6 if mode=='v' else 5 if mode=='s' else 3)
init(mode,270)
def sample(i):return render(i*5)
encode('Sangram-AI-motion-test.mp4',127)
