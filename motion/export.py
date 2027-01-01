exec(open("studio.py",encoding="utf8").read())
import base64
import imageio_ffmpeg as ff
mode={'Reels':'v','YouTube':'h','Square':'s'}[sys.argv[1]]
def overview(shots,cols):
 init(mode,252)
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
overview([2.88,3.42,3.88,4.31,4.75,5.12,5.82,6.08,6.91,7.41,8.1,8.77,9.3,16.45,19.45,21.4,22.78,24.73],6 if mode=='v' else 3 if mode=='s' else 3)
init(mode,270)
def sample(i):return render(i*5)
encode('Sangram-AI-motion-test.mp4',127)
