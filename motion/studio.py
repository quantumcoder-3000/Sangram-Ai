from functools import lru_cache
from pathlib import Path
from math import sin,cos,pi,exp,sqrt,radians
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,ctypes as ct,cv2,sys,subprocess,time,os
import hashlib,urllib.request
cv2.setNumThreads(2)
dll=ct.CDLL(os.path.abspath('director.dll' if os.name=='nt' else 'director.so'))
ptr=ct.c_void_p
D=2050
white='#fffcff';chrome='#b7b5cd'
def rgb(c):return tuple(bytes.fromhex(c.strip('#'))) if isinstance(c,str) else c
def clip(t):return max(0,min(1,t))
def ease(t):t=clip(t);return t*t*(3-2*t)
def E(t,a,b):return ease((t-a)/(b-a))
def out(t,a,b):return 1-(1-clip((t-a)/(b-a)))**4
def pop(t,a,b):
 u=clip((t-a)/(b-a));return 1+(u-1)**2*(2.36*u-1)
def lerp(a,b,t):return a+(b-a)*t
def rot(rx=0,ry=0,rz=0):
 a,b,c=map(radians,(rx,ry,rz))
 ca,cb,cc=cos(a),cos(b),cos(c);sa,sb,sc=sin(a),sin(b),sin(c)
 return np.array([[cb*cc,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],[sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],[-sb,cb*sa,cb*ca]])
class Group:
 def __init__(self,x=0,y=0,z=0,ax=0,ay=0,az=0,s=1,parent=None):
  self.M=rot(ax,ay,az)*s;self.C=np.array([x,y,z])
  if parent:
   self.C=parent.C+parent.M@self.C;self.M=parent.M@self.M
 def g(self,*args,**kw):return Group(*args,**kw,parent=self)
 def draw(self,typ,shape,color,metal=0,gloss=1,im=None,alpha=1):
  if alpha<=.001 or (self.M[:,0]**2).sum()<.00004:return
  a=np.array([*self.M.T.ravel(),*self.C,*rgb(color),metal,gloss,alpha,*shape],np.float32)
  dll.draw(typ,ptr(a.ctypes.data),ptr(im.ctypes.data) if im is not None else None,im.shape[1] if im is not None else 0,im.shape[0] if im is not None else 0)
 def plane(self,im,w,h=None,alpha=1):
  self.draw(0,(w,h or w*im.shape[0]/im.shape[1],0,0,0),white,0,-1,im,alpha)
 def block(self,w,h,d,rad,co,metal=.12,gloss=.6,bev=8):
  self.draw(1,(w,h,d,rad,bev),co,metal,gloss)
 def obj(self,typ,a,b,co,metal=.38,gloss=1,c=0,n=4):
  self.draw(typ,(a,b,c,0,n),co,metal,gloss)
 def txt(self,s,width,col=white,style='bold',tracking=-4,alpha=1):
  if s:self.plane(label(s,col,style,tracking),width,alpha=alpha)
def init(mode,size):
 global W,H,w,h,ver,square,narrow,X,Y,S,mode0
 mode0=mode;ver=mode=='v';square=mode=='s';narrow=ver or square
 W,H={'h':(size*16//9,size),'v':(size,size*16//9),'s':(size,size)}[mode]
 S=size/1080;w=W/S;h=H/S
 Y,X=np.mgrid[-h/2:h/2:complex(H//5),-w/2:w/2:complex(W//5)].astype(np.float32)
def start(im):
 global frame
 frame=np.ascontiguousarray(im)
 dll.start(ptr(frame.ctypes.data),W,H,ct.c_float(D))
def finish(i):
 dll.grain(ptr(frame.ctypes.data),W*H,int(i))
 return frame
families={
 'anton':('anton/Anton-Regular.ttf','4d65707db9d8663ccfa99cd28cd3a4e0025be178'),
 'pen':('caveat/Caveat%5Bwght%5D.ttf','f84acf2ce2d1b3329b194749530dbaec047e6df6'),
 'inter':('inter/Inter%5Bopsz,wght%5D.ttf','047c92f6e2212473dc436020afed689527076d44')}
for key,(path,sha) in families.items():
 f=Path(key+'.ttf')
 if not f.exists():
  try:
   data=urllib.request.urlopen('https://raw.githubusercontent.com/google/fonts/main/ofl/'+path,timeout=18).read()
   assert hashlib.sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()==sha
   f.write_bytes(data)
  except Exception as e: print('Using alternate typeface for',key,str(e))
@lru_cache(maxsize=96)
def font(size,style):
 family=style if style in ('anton','pen') else 'inter'
 name=family+'.ttf'
 if not Path(name).exists():
  if os.name=='nt':return ImageFont.truetype('C:/Windows/Fonts/'+{'anton':'impact','pen':'segoeprb','inter':'segoeuib'}[family]+'.ttf',size)
  return ImageFont.truetype('DejaVuSans-Bold.ttf',size)
 f=ImageFont.truetype(name,size)
 if family=='pen': f.set_variation_by_axes([690])
 if family=='inter':f.set_variation_by_axes([26,{'bold':715,'book':530,'plain':430,'black':875}.get(style,660)])
 return f
def words(draw,xy,s,f,fill,track=0,align='center'):
 x,y=xy;size=f.size;spacing=track*size/100
 adv=[f.getlength(c)+spacing for c in s]
 bbox=f.getbbox(s,anchor='ls')
 if align=='center':x-=(sum(adv)-spacing)/2
 y-=(bbox[1]+bbox[3])/2
 for c,a in zip(s,adv):
  draw.text((round(x),round(y)),c,font=f,fill=fill,anchor='ls')
  x+=a
@lru_cache(maxsize=85)
def label(s,col,style,tracking):
 f=font(256 if len(s)<13 else 142,style)
 im=Image.new('RGBA',(int(f.getlength(s))+max(0,tracking)*len(s)*3+400,520),(*rgb(col),0))
 words(ImageDraw.Draw(im),(80,260),s,f,col,tracking,'left')
 l,t,r,b=im.getbbox()
 return np.array(im.crop((l-3,t-3,r+3,b+3)))
def tex(w,h,co=None,r=0):
 im=Image.new('RGBA',(w,h),(*(rgb(co) if co else (0,0,0)),0));d=ImageDraw.Draw(im)
 if co:d.rounded_rectangle((0,0,w-1,h-1),radius=r,fill=co)
 return im,d
logo=np.array(Image.open('../frontend/public/sangram-logo.png').convert('RGBA'))
@lru_cache(maxsize=5)
def cursorTex(co):
 im,d=tex(400,446)
 pts=[(26,27),(364,219),(222,252),(165,401)]
 d.line(pts+pts[:1],fill='#302247',width=39,joint='curve')
 d.polygon(pts,fill=co)
 d.line(pts+pts[:1],fill=white,width=13,joint='curve')
 d.line([(46,55),(156,348)],fill='#d3caff',width=10)
 return np.array(im)
def cursor(x,y,s=1,az=0,press=0):
 g=Group(x*.30,y*.30,1435,0,0,az,s*.30*(1-press*.18))
 for i in [15,11,7,4,1,0]:
  g.g(77+i*.12,89+i,-i).plane(cursorTex('#563dbd' if i else '#9b82ff'),181)
from PIL import ImageFilter
from math import atan2
blue='#336cff';gold='#ffae27';red='#fa3940';ink='#201837';paper='#fffcf5';peach='#fe9981'
def oval(g,a,b,c,col,m=.09,s=.55):
 g.M=g.M@np.diag([a,b,c])/max(a,b,c)
 g.obj(3,max(a,b,c),0,col,m,s)
def disc(g,r,dep,col,be=3,m=.16,s=.8):g.obj(7,r,min(be,dep*.48),col,m,s,c=dep/2)
def plane(g,u,v,co,rad=0,op=1):g.plane(flat(co,rad),u,v,op)
@lru_cache(None)
def flat(col,r):return np.array(tex(180,180,col,r)[0])
def rod(g,x1,y1,x2,y2,r,col,z=0):
 x=x2-x1;y=y2-y1
 g.g((x1+x2)/2,(y1+y2)/2,z,az=np.degrees(atan2(y,x))).block(np.hypot(x,y)+r,r,3,r*.45,col,.06,.4)
@lru_cache(maxsize=68)
def shade(ar=1,rr=.1,b=.07,co='#380c4c'):
 x,y=round(256*min(1,ar)),round(256*min(1,1/ar))
 j=int(3*b*min(x,y)+2)
 im,d=tex(x+2*j,y+2*j);d.rounded_rectangle((j,j,x+j,y+j),radius=rr*min(x,y),fill=co)
 return np.array(im.filter(ImageFilter.GaussianBlur(b*min(x,y))))
def sh(g,a,b,op=.28,rr=.1,blur=.08,co='#411257'):
 im=shade(round(a/b,2),rr,blur,co);scale=max(a,b)/256;g.plane(im,im.shape[1]*scale,im.shape[0]*scale,op)
def dof(z,k=2.3,glow=.055,f=4):
 q=cv2.resize(frame,(W//f,H//f),interpolation=cv2.INTER_LINEAR)
 q=cv2.GaussianBlur(q,(11,11),2.3)
 q=cv2.resize(q,(W,H));dll.focus(ptr(q.ctypes.data),ct.c_float(D/(D-z)),ct.c_float(k),ct.c_float(glow))
def startcol(co):start(np.full((H,W,3),rgb(co),np.uint8))
def star(g,r,col=white,alpha=1):g.plane(spark(col),r,alpha=alpha)
@lru_cache(None)
def spark(co):
 im,d=tex(220,220);d.polygon([(110+107*cos(i*pi/80)**3,110+107*sin(i*pi/80)**3) for i in range(160)],co);return np.array(im)
@lru_cache(None)
def surface():
 # desk lit by a divided window
 y,x=np.mgrid[-1:1:1350j,-1:1:1350j].astype(np.float32);s=x-y*.62
 def edge(x):return np.clip(8*x+.5,0,1)
 mask=edge(s+.48)*edge(.68-s)*edge(abs(s-.32)-.035)*edge(abs(y+x*.4+.29)-.02)
 a=np.clip(.65-.36*y-.30*x,0,1)
 c=np.array([162,134,205])+a[:,:,None]*[60,45,25]+mask[:,:,None]*[39,34,10]
 c+=np.exp(-((x+.33)**2+(y+.33)**2)*6)[:,:,None]*[22,20,2]
 return np.dstack([np.uint8(np.clip(c,0,255)),np.full_like(y,255,np.uint8)])
def pencil(g,col=red):
 # origin at lead
 g.draw(8,(.6,5,19,0,0),'#28203a',.32,.66)
 g.g(z=19).draw(8,(5,19,59,0,0),'#ffceb2',.10,.22)
 disc(g.g(z=288),19,422,col,1,.24,.7)
 for i in range(6):
  k=g.g(az=60*i)
  k.g(y=18,z=289).block(17,3.5,420,1,col,.20,.57)
 disc(g.g(z=518),21,46,'#ebb265',1,.83,1)
 for z in (499,505,531,537):g.g(z=z).obj(2,21,1.6,'#e5c8a3',.9,1)
 disc(g.g(z=559),19,42,'#ff907e',6,.02,.23)
def cup(g):
 disc(g.g(z=96),106,188,'#ffede4',13,.12,.9)
 g.g(135,0,100,90).obj(2,51,13,'#ffeadd',.08,.85)
 disc(g.g(z=190),98,5,'#ac5e39')
 disc(g.g(z=193),95,3,'#461929')
 g.g(z=191).obj(2,102,7,'#fffbf4',.1,.86)
 g.g(z=195).obj(2,93,1.8,'#db8b5b',.11,.28)
 for j in range(4):
  oval(g.g(-38+j*4,-55+j*4,196,az=-35),42-5*j,7,1,['#d78257','#8a3f29','#e69768','#b05a3b'][j])
def plant(g):
 disc(g.g(z=85),110,170,'#f68672',12)
 disc(g.g(z=170),98,4,'#5b3751')
 for i in range(28):
  k=g.g(z=168,az=137.5*i).g(ax=14+i*2.45)
  col=['#408d60','#268273','#418963','#116e5c','#77b35d'][i%5]
  oval(k.g(z=89),38,20,110,col,.05,.34)
  oval(k.g(y=-20,z=108),2.1,1,79,'#96ca75',.02,.2)
@lru_cache(None)
def plan(style=0):
 im,d=tex(840,944,'#fffdf6',6)
 def pen(x,y,s,n,co='#383660'):words(d,(x,y),s,font(n,'pen'),co,-4)
 for j in range(1,27):d.line((0,34*j,840,34*j),fill='#d2e0ff',width=2)
 d.line((78,0,78,944),fill='#ffa3ae',width=2)
 if style==0:
  pen(400,95,'Startup',88);pen(370,194,'plan',77)
  d.line([(158,252),(590,234)],fill=red,width=6)
  for i in range(5):d.rounded_rectangle((162+116*i,690-22*i*i,230+116*i,760),7,fill=['#ffb435','#5483ff'][i%2])
  d.line([(136,336),(136,766),(760,766)],fill=ink,width=8)
  d.line([(185,625),(300,561),(431,578),(596,389),(721,324),(702,389),(721,324),(638,326)],fill=red,width=12,joint='curve')
 else:
  pen(410,130,'Prototype',82)
  for i in range(4):
   x=140+i%2*298;y=251+i//2*316
   d.rounded_rectangle((x,y,x+258,y+272),17,outline=ink,width=5)
   d.ellipse((x+50,y+70,x+190,y+210),outline=red if i%2 else blue,width=7)
   d.line((x+30,y+37,x+230,y+37),fill='#635d82',width=6)
   d.polygon([(x+47,y+209),(x+149,y+118),(x+196,y+210)],fill='#95afff')
 return np.array(im)
@lru_cache(None)
def note(s,col=gold):
 im,d=tex(520,490,col,6)
 lines=s.split('|')
 for j,line in enumerate(lines):words(d,(260,230+112*(j-(len(lines)-1)*.5)),line,font(min(129,int(775/len(line))),'pen'),ink,-6)
 d.line((87,399,420,375),fill=red,width=8)
 return np.array(im)
@lru_cache(None)
def lcd():
 im,d=tex(820,1708,'#ffbda1',108)
 for i in range(32):
  d.ellipse((-1000+i*31,500+i*19,1380-7*i,2540-i*23),fill=(255,169-i*2,123+i*2))
 d.rounded_rectangle((291,35,529,105),40,fill='#170d25')
 d.ellipse((462,48,505,90),fill='#332846')
 d.rounded_rectangle((281,1653,539,1665),6,fill='#fff4ed')
 words(d,(410,329),'9:41',font(200,'book'),white,-7)
 for j in range(4):d.rounded_rectangle((94+13*j,90-8*j,101+13*j,95),3,fill=white)
 d.rounded_rectangle((664,59,726,89),8,outline=white,width=4);d.rectangle((672,67,710,81),fill=white)
 return np.array(im)
@lru_cache(None)
def message(i):
 im,d=tex(1220,254,'#fffcfd',62)
 d.rounded_rectangle((32,32,216,220),53,fill=blue if not i else gold)
 if not i:
  for x,y in [(85,122),(161,122),(122,95)]:
   d.ellipse((x-24,y-24,x+24,y+24),fill=white);d.rounded_rectangle((x-30,y+24,x+30,y+56),14,fill=white)
 else:
  d.ellipse((60,64,187,190),fill='#ffce4d',outline='#fff3b0',width=7)
  words(d,(124,122),'$',font(98,'bold'),ink)
 words(d,(255,122),['Build a small team?','Raise money first?'][i],font(103,'bold'),ink,-4,'left')
 return np.array(im)
def phone(t):
 startcol('#f4bbdb')
 u=E(t,2.29,2.99);v=out(t,0,.53)
 g=Group(-26+44*v-80*u,33-50*v+780*u,-112+85*v-1250*u,4-6*v+22*u,-9+9*v,-20+14*v+t*2+117*u,1.07-.13*v+(.13 if ver else -.08 if square else 0))
 g.g(z=-10).plane(surface(),5100)
 for x,y,r,j in [(-860,228,19,1),(-744,365,-13,0),(800,-407,22,1)]:
  k=g.g(x,y,az=r);sh(k.g(54,98,-8),646,722,.31,.035,.047)
  k.g(z=7+j*3).plane(plan(j),650)
 for x,y,r in [(-618,-435,-23),(687,221,33)]:
  k=g.g(x,y,az=r);sh(k.g(65,135,4),320,344,.37,.47,.19)
  sh(k.g(9,9,15),240,251,.58,.46,.11)
  if x<0:plant(k.g(z=21,s=1.12))
  else:cup(k.g(z=23,s=1.17))
 k=g.g(-394,169,29,az=17);sh(k.g(18,-253,-13),57,565,.33,.27,.27);pencil(k.g(ax=90))
 k=g.g(488,-358,31,az=9);sh(k.g(14,36,-18),258,240,.27,.06,.063);k.plane(note('Day 1','#ffe783'),260)
 sh(g.g(40,51,18),449,885,.44,.13,.049)
 sh(g.g(3,8,20),469,897,.53,.135,.028)
 g.g(z=45).block(467,924,56,72,'#ef9473',.77,.96,19)
 g.g(z=66).block(452,908,27,66,'#190f1e',.41,.7,12)
 g.g(z=81).plane(lcd(),428,881)
 for j in (0,1):
  p=pop(t,.09+j*.55,.55+j*.55)
  if p<=0:continue
  b=g.g((2*j-1)*(97 if not narrow else 47),-74+172*j+11*sin(4*t+j),154+20*j,ax=1,ay=6-11*j,az=6-5*j,s=p*(.88 if narrow else 1.04))
  sh(b.g(18,32,-51),725,146,.32,.27,.088)
  b.g(z=-10).block(728,150,18,37,'#ffcdd8',.32,.56)
  b.plane(message(j),728)
 for j in range(7):
  a=j*2.4
  star(g.g((410+j*13)*cos(a),390*sin(a),224,az=t*31),max(0,sin(t*5+j))*74)
 if t>1.11:
  k=out(t,1.11,1.88);press=E(t,2.08,2.22)-E(t,2.22,2.37)
  cursor(960-771*k+860*u,805-661*k+1100*u,1.44,-21+20*k,press)
 if t>2.24:
  q=E(t,2.24,3.04)
  Group(-1450+3100*q,300-540*q,820,24-36*q,31-68*q,-65+78*q).draw(11,(1250,1400,93,.4,7*q),white,0,-1,plan(1))
 dof(110-850*u,2.9,.041)
