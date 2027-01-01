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
 words(d,(410,303),'9:41',font(182,'book'),white,-7)
 words(d,(410,461),'My startup',font(67,'bold'),'#5c283e',-2)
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
 dof(110-850*u,2.9,.041)
 if t>1.11:
  k=out(t,1.11,1.88);press=E(t,2.08,2.22)-E(t,2.22,2.37)
  cursor(960-771*k+860*u,805-661*k+1100*u,1.44,-21+20*k,press)
 if t>2.24:
  q=E(t,2.24,3.04)
  Group(-1450+3100*q,300-540*q,820,24-36*q,31-68*q,-65+78*q).draw(11,(1250,1400,93,.4,7*q),white,0,-1,plan(1))

@lru_cache(None)
def room():
 im,d=tex(2010,1380,'#f5cee6')
 for j in range(6):
  x=70+j*366
  d.rectangle((x-20,0,x+340,1060),fill='#ffc9ce')
  d.rectangle((x,0,x+322,1027),fill='#fff9f3')
  d.rectangle((x+18,0,x+320,994),fill='#f0f7ff')
  for i in range(11):
   d.rectangle((x+18,940-i*21,x+320,963-i*21),fill=(202+4*i,204+4*i,248))
  d.rectangle((x+18,350,x+320,375),fill='#ffebd7')
 for j in range(5):d.rectangle((0,1025+15*j,2010,1041+15*j),fill=['#fffcfa','#fff4ec','#ffaeb5','#d986a3','#e29db5'][j])
 for j in range(7):
  x=5+80*j
  d.rectangle((x,634+30*j,x+75,1024),fill=[blue,'#ff826c','#f5a696','#b295e4','#ffc072','#fffaf4','#a1aedf'][j])
  d.rectangle((x+5,717+30*j,x+70,727+30*j),fill=white)
 return np.array(im.filter(ImageFilter.GaussianBlur(6)))
@lru_cache(None)
def keyboard():
 im,d=tex(1400,550,'#ac9fa6',19)
 keys=['1234567890-=','QWERTYUIOP','ASDFGHJKL','ZXCVBNM']
 for j in range(5):
  n=14 if not j else 13
  for i in range(n):
   if j==4 and 4<=i<=8:continue
   x=9+i*98+(0 if not j else 37)
   y=j*108+11
   d.rounded_rectangle((x,y,x+(578 if j==4 and i==3 else 89),y+93),11,fill='#211935')
   d.rounded_rectangle((x,y,x+(578 if j==4 and i==3 else 89),y+83),12,fill='#453652')
   if j<4 and 0<i<=len(keys[j]):words(d,(x+43,y+41),keys[j][i-1],font(26,'book'),white)
 return np.array(im)
def join(g,z):
 g.g(-196,0,z).plane(logo,80);g.g(36,0,z).txt('SANGRAM AI',342,white,'black',0)
def laptop(g,t,angle,press,boom,focus):
 base=g.g(y=275,ax=90)
 base.block(1130,731,32,37,'#decbd9',.54,.52,13)
 base.g(y=-98,z=17).plane(keyboard(),968,377)
 base.g(y=219,z=16).block(425,218,4,12,'#b8a8b6',.32,.4)
 base.g(y=219,z=18).block(416,211,3,11,'#e6d3db',.3,.45)
 base.g(y=365,z=5).block(214,4,12,2,'#93839d')
 a=base.g(y=-343,z=29,ax=angle-90).g(y=-340)
 a.block(1126,700,34,49,'#d0c2d3',.58,.66,14)
 a.g(z=14).block(1113,692,19,42,'#161429',.35,.25)
 a.g(z=25).block(1073,644,5,22,'#03050b',0,.01)
 disc(a.g(y=-334,z=26),5,3,'#484259')
 join(a.g(y=-242,s=.82),48)
 a.g(y=-85,z=34).txt('TWO MINDS.',652,white,'anton',0)
 for side,n,col in [(-1,'GPT-OSS 120B',blue),(1,'Qwen3.8 27B',gold)]:
  m=a.g(side*243,42,41,s=out(t,3.48+.13*side,4.04+.13*side))
  m.g(x=-171).obj(3,18,0,col,.09,.5)
  m.g(x=22).txt(n,307,white,'book',-2)
 k=a.g(0,185,69+127*focus-59*press,ax=focus*5,ay=5*focus,s=(1-.10*press)*(1+.06*focus))
 sh(k.g(0,21,-30),600,119,.66,.49,.08,'#4230a5')
 k.block(623,140,55,69,'#9f91fa',.32,.8,22)
 k.g(z=23).block(621,137,31,68,'#e1dafe' if press<.32 else '#fcba42',.10,.5,14)
 k.g(-18,0,42).txt('Start a free battle',426,ink,'bold',-4)
 for u,v,xx,yy in [(241,11,272,-20),(245,-20,272,-20),(272,-20,272,7)]:rod(k,u-4,v,xx-4,yy,6,ink,43)
 if 5.92<t<6.44:
  u=E(t,5.92,6.44)
  for j in range(11):
   aa=j*2*pi/11
   star(k.g(185+cos(aa)*(72+197*u),sin(aa)*(72+197*u),57,az=aa*57),58*(1-u),gold if j%2 else white)
 return k.g(z=43).C[2]
def scissors(g):
 for s in (-1,1):
  a=g.g(z=7*s,az=s*16)
  a.g(y=121).obj(2,49,15,'#ee5a48',.16,.94)
  a.g(y=-78).block(29,321,11,13,'#d4d1da',.78,.95)
 disc(g.g(z=17),16,14,'#ffb43a')
def cans(g):
 g.draw(13,(154,21,0,3.06,3.31),'#5b3eaa',.23,.9)
 g.g(z=6).draw(13,(172,12,0,3.1,3.19),'#b1a5ff',.19,.8)
 for s in (-1,1):
  b=g.g(141*s,28,0,ax=11,ay=78*s,az=13*s)
  disc(b,92,66,'#a38eff',17);b.g(z=-28).obj(2,65,34,'#33264b',.04,.18)
  disc(b.g(z=33),64,13,'#d6cdf7',6,.55)
def office(t):
 startcol('#f7d0dd');enter=out(t,2.65,3.74);look=E(t,4.31,5.31);launch=E(t,7.02,7.81)
 bend=E(t,5.35,7.15)
 turn=E(t,7.62,9.67)
 spin=turn*48
 z=-220+1210*look-1350*launch+103*bend
 y=54+236*(1-enter)-96*look+55*bend-27*launch
 k=(.79 if narrow else 1.08)+.06*enter+(-.174 if narrow else -.08)*look
 g=Group(247*(1-enter)+37*(1-look)-15*look,y,z,-14+12*look-11*launch,29*(1-enter)+(-13+12*bend)*(1-launch)+32*turn,38*(1-enter)-5+7*bend+spin,k)
 g.g(0,38,-2000).plane(room(),5400,3510)
 table=g.g(y=297,ax=90)
 table.g(y=-720).plane(surface(),4480,2990)
 sh(table.g(22,45,3),1265,800,.51,.046,.085)
 sh(table.g(609,106,5),396,540,.44,.4,.16)
 sh(table.g(-692,11,6),480,362,.43,.38,.13)
 fly=clip((t-7.36)/2.38);u=out(t,7.36,8.62)
 press=E(t,5.82,5.93)-E(t,5.93,6.13)
 lap=g.g(0,-145*u+490*fly**2,-137*u,ax=-21*u,ay=-54*u-240*fly*fly,az=-20*u-180*fly)
 button_z=laptop(lap,t,90-96*pop(t,2.86,3.94),press,fly,look*(1-launch))
 mug=table.g(746+186*u,-84+423*u,28+497*u-311*fly**2,ax=-242*fly,ay=22*u,az=-42+234*fly,s=1.32)
 cup(mug)
 table.g(-810,42,17,az=-15).plane(plan(1),429)
 plant(table.g(-1022,-535,14,s=1.42))
 cans(g.g(-768+357*u,115-782*u+530*fly*fly,149+731*u,-56+254*fly,24+280*fly,-33-195*fly,s=1.09))
 pencil(g.g(-817+1289*u,250-641*u,264+494*u,ax=88+194*fly,ay=39-146*fly,az=48+303*fly,s=.9))
 scissors(g.g(811-203*u,258-930*u+723*fly*fly,281+662*u,ax=90-199*fly,ay=24-369*fly,az=38-259*fly,s=.79))
 for j in range(5):
  a=j*2*pi/5+.2
  if u>0:
   Group(501*cos(a)*u*(1.4 if not narrow else .73),-550*u*sin(a)-69+81*fly,60+913*fly,40*sin(j+fly*6),42*cos(fly*6+j),81*j+232*fly,s=.31+fly*.27).draw(11,(345,354,36,.1,8*fly+j),white,0,-1,note(['?','Build','Test','$','Raise'][j],['#ffe880','#ffa789','#f9abf5'][j%3]))
 rack=look*(1-launch)
 dof(lerp(z-184+322*u,button_z,rack),1.68-.92*rack,.042,3)
 if 4.95<t<7.5:
  p=out(t,4.95,5.85);a=E(t,6.31,7.2)
  cursor(831-(652 if narrow else 524)*p+962*a,672-(583 if narrow else 549)*p+342*a,1.02,19-26*p,press)
 if 4.45<t<7.67 and not narrow:
  b=round(69*S*(E(t,4.45,5.18)-E(t,7,7.67)))
  if b>0:frame[:b]=12;frame[-b:]=12
 if t<3.06:
  q=E(t,2.24,3.04)
  Group(-1450+3100*q,300-540*q,820,24-36*q,31-68*q,-65+78*q).draw(11,(1250,1400,93,.4,7*q),white,0,-1,plan(1))
 if t>9.05:
  q=E(t,9.05,9.79)
  Group(-1190+1190*q,496-496*q,412+695*q,39-45*q,-34+35*q,-115+116*q).draw(11,(1264,1480,58,.22,4*q),white,0,-1,sheet())

@lru_cache(None)
def sheet():
 im,d=tex(1740,1890,'#fffdf6',5)
 for y in range(26,1890,42):
  for x in range(28,1740,42):d.ellipse((x,y,x+4,y+4),fill='#d2cdda')
 for j in range(3):
  x=665+j*199;y=412+38*(j%2)
  d.ellipse((x-32,y-32,x+32,y+32),outline='#4596ff',width=7)
  d.arc((x-68,y+38,x+68,y+140),178,356,fill='#4596ff',width=8)
 for j in range(3):
  d.ellipse((694+j*116,1395+j*24,799+j*116,1500+j*24),outline='#ff9f19',width=9)
  words(d,(746+j*116,1447+j*24),'$',font(69,'pen'),'#ff9f19')
 return np.array(im)
@lru_cache(None)
def scribble(col,wide):
 im,d=tex(1480,160)
 p=[(i,71+int(.000062*(i-840)**2+5*sin(i/50)+sin(i/6))) for i in range(8,1450)]
 d.line(p,fill=col,width=13,joint='curve')
 if wide:d.line([(i,104+round(3*sin(i/61)-.045*(i-800))) for i in range(178,1300)],fill=col,width=6)
 return np.array(im)
def underline(g,q,col,wide):
 if q<.01:return
 a=scribble(col,wide)
 g.g((q-1)*303,0,2).plane(np.ascontiguousarray(a[:,:max(3,int(q*1480))]),606*q,67)
@lru_cache(None)
def flash():
 im,d=tex(560,560)
 d.polygon([(280+(256 if i%2 else 111)*cos(i*pi/12),280+(256 if i%2 else 111)*sin(i*pi/12)) for i in range(24)],white)
 return np.array(im)
def glove(g,col,alt):
 # Folded leather, inner thumb, wrapped cuff and piped seam
 g.g(-165,3,-10,az=-1).block(184,282,184,52,alt,.06,.58,51)
 g.g(-174,1,9,az=-2).block(155,275,189,49,col,.12,.51,38)
 g.g(-181,2,105,az=-2).block(123,153,12,18,'#fff8f1',.15,.55)
 g.g(-181,1,114,az=-2).plane(logo,95)
 g.g(-262,3,-4,ay=90).obj(2,110,12,alt,.08,.59)
 g.g(90,-18,0,az=1).draw(10,(454,199,171,0,0),col,.12,1.05)
 oval(g.g(53,122,68,az=-15),151,64,88,alt,.11,.69)
 oval(g.g(62,118,83,az=-15),142,65,80,col,.14,.82)
 for j in range(7):
  rod(g,-247,-77+j*25,-247,-64+j*25,2.5,white,90)
def flybits(t,x,y,s,level=1):
 for i in range(49):
  a=i*2.4+1.1
  m=.55+.33*sin(i*314)+.13*cos(i*7)
  b=t*(1.1+m*.7)
  if b>=1 or b<=0:continue
  u=1-(1-b)**2
  length=966*(.54+m*.88)*s
  g=Group(x+cos(a)*length*u,y+sin(a)*length*u+b*b*548-112*b,490*b,ax=481*b+i*11,ay=323*b-i*29,az=521*b+i,s=level*(1-b**3))
  if i%4:g.block(37,14,5,2,[gold,'#ff534c',blue,'#c5a1ff'][i%4],.29,.68)
  else:star(g,66,gold)
def sketch(t):
 startcol('#ebc6ec')
 zoom=E(t,10.30,11.32)
 fight=E(t,12.78,13.49)
 impact1=exp(-((t-13.91)/.098)**2);impact2=exp(-((t-14.88)/.10)**2);impact=impact1+impact2
 whiteout=E(t,15.26,15.71)
 scale=1.06 if not narrow else (1 if ver else .83)
 u=E(t,9.72,10.66)
 v=E(t,11.07,11.55)
 x=-(-295+606*u)*(1-zoom)
 g=Group(x,61*(1-zoom),1300*(1-zoom)-150*zoom-490*fight,19*(1-zoom),-9*(1-zoom),-23+382*zoom+12*fight+7*impact,scale+impact*.1)
 g.g(z=-38).plane(surface(),5480)
 for j in (-1,1):
  a=g.g(j*909,-64,-27,az=18*j)
  sh(a.g(38,53,-7),770,857,.25,.04,.04);a.plane(plan(int(j>0)),770)
 sh(g.g(46,41,-18),1504,1637,.32,.025,.038)
 g.plane(sheet(),1510)
 for j in (0,1):
  b=g.g(0,-175+j*410,9,az=1-j*4)
  b.g(y=-133).txt(['Small team','Funding'][j],362 if not j else 295,['#2266ef','#d46013'][j],'bold',-4)
  b.g(z=2).txt(['Test demand quickly','Buy time to build'][j],852 if not j else 753,ink,'pen',-2)
  underline(b.g(y=93,z=2),u if not j else v,red,not j)
 for j in range(6):
  s=1 if j%2==0 else -1
  dx=(682+54*(j//4))*s
  p=clip((t-12.98)/1.36)
  y=-513+(j//2)*511
  k=g.g(dx+425*s*p,y+322*sin(3*j)*p,34+550*p,20*p*j,214*p,-16+17*(j%3)+264*p*j)
  sh(k.g(12,17,-16),240,230,.29,.03,.06)
  k.draw(11,(247,235,21,.01,2.1+9*p+j),white,0,-1,note(['$','?','pitch','test','time','cost'][j],['#ffde81','#ffa6b1','#9cb7ff'][j%3]))
 place=E(t,10.59,11.06)
 px=-296+608*(u*(1-place)+place*v)+71*sin(place*pi)+990*E(t,11.58,12.94)
 py=-70+409*place-124*sin(place*pi)-567*E(t,11.58,12.94)
 mark=g.g(px,py,27+126*sin(place*pi),ax=42+14*sin(6*place),ay=41-14*zoom,az=18*zoom,s=1.15+.31*zoom)
 sh(g.g(px+98,py-153,18,az=32),66,449,.22,.43,.43)
 pencil(mark)
 if t>12.69:
  enter=E(t,12.95,13.51)
  backdrop=g.g(z=120)
  plane(backdrop,2190,2480,'#fff6e8',op=enter*.9)
  gg=Group(y=80-389*enter-591*whiteout,z=160,az=-5+6*enter,s=enter)
  gg.g(y=-30).txt('4 ROUNDS',665 if narrow else 850,ink,'anton',0)
  for side in (-1,1):
   d=(1-enter)*930+(87 if narrow else 143)+55*sin(7*t)
   l=E(t,13.62,13.91)-E(t,13.91,14.23)+E(t,14.51,14.88)-E(t,14.88,15.29)
   size=(.79 if narrow else 1.07)+.09*impact+.09*E(t,14.2,14.86)
   distance=305*size+(1-l)*d+whiteout*680
   a=Group(side*distance,54+side*84*sin((t-13.91)*3.245)+39*impact,15+83*impact+42*side*sin(t*4),ax=side*(16-36*l),ay=-4*side,az=side*(13*(1-l)+3)*sin(t*7),s=size)
   if side>0:a.M[:,0]*=-1
   sh(Group(side*distance,154,-260),563*size,355*size,.33,.45,.15)
   glove(a,blue if side<0 else '#ff8c0a','#143887' if side<0 else '#bf420c')
  if impact>.02:
   for i in range(15):
    a=i*2.399
    length=190*impact*(1.2+.31*sin(i))
    k=Group(0,44,420,az=57*a)
    plane(k.g(x=length*.75),length,13,white,70)
   Group(0,47,574,az=t*93).plane(flash(),247*impact)
  for starttime in (13.89,14.86):flybits(t-starttime,0,41,1)
 dof(1300*(1-zoom)+110*fight,1.46,.027)
 if whiteout>0:plane(Group(z=1760),400,400,white,op=whiteout)

@lru_cache(None)
def skymap(mode):
 rng=np.random.default_rng(255)
 a=1040 if mode=='h' else 780
 b=1040 if mode=='v' else 780
 yy,xx=np.mgrid[-1:1:complex(b),-1:1:complex(a)]
 cloud=np.zeros((b,a),np.float32)
 for k in range(6):
  grid=rng.standard_normal((7*2**k,6*2**k),dtype=np.float32)
  cloud+=cv2.resize(grid,(a,b),interpolation=cv2.INTER_CUBIC)*.56**k
 shape=np.clip((np.abs(xx)**1.76*1.05+.89*yy**2+.25*yy-.865+cloud*.15)*3,0,1)
 sky=np.array([81,159,242])+np.array([55,48,13])*(yy+.8)[:,:,None]
 clouds=236+19*np.tanh(cloud*1.6+2*np.gradient(shape,axis=0))
 sky=sky*(1-shape[:,:,None])+shape[:,:,None]*(clouds[:,:,None]+np.array([12,2,9]))
 sky+=np.exp(-((xx+.67)**2+(yy+.78)**2)*8)[:,:,None]*np.array([146,104,97])
 return np.dstack([np.uint8(np.clip(sky,0,255)),np.full((b,a),255,np.uint8)])
def umbrella(g,opening):
 a=27+opening*361
 b=404-222*opening
 disc(g.g(z=-64),9,550,'#ece3dd',3,.78,.83)
 g.g(x=-47,z=-292,ax=-90).draw(13,(47,13,0,0,pi),'#f43870',.21,.87)
 g.g(z=-250).obj(2,15,5,'#da3764',.33,.84)
 g.draw(9,(a,b,0,0,0),'#ff477a',.07,.53)
 disc(g.g(z=b+14),12,43,'#f53858',5,.44,.89)
 for j in range(8):
  k=g.g(az=45*j)
  k.g(x=a*.991).obj(3,8,0,'#e53e64',.21,.7)
  for i in range(4):
   x=i/4;y=(i+1)/4
   xx=(y-x)*a*.994;zz=b*(.69*(x*x-y*y)+.31*(x**4-y**4))
   p=k.g(x=x*a*.994,z=b*(1-.69*x*x-.31*x**4)+1,ay=90-np.degrees(atan2(zz,xx)))
   disc(p.g(z=np.hypot(xx,zz)/2),1.9,np.hypot(xx,zz)+1,'#ffbbca',.24,.11,.17)
def sky(t):
 startcol('#80beee')
 g=Group(z=-548,az=3*(t-16.8))
 g.g(x=56*(t-16.5)).plane(skymap(mode0),w*1.61,h*1.61)
 fall=E(t,15.50,16.64)
 q=pop(t,16.4,16.92)
 up=E(t,17.45,18.32)
 xx=0 if narrow else 469
 yy=(-220 if square else -389) if narrow else 14
 k=Group(xx+36*sin(4*t),yy-(1-fall)*1142+17*sin(5*t),-56+up*1183,80-78*up,14-13*up,-16+14*sin(3*t),(.64 if square else 1)+2.3*up)
 k.C[0]*=(1-up)
 k.C[1]*=(1-up)
 umbrella(k.g(az=t*85),q)
 for j,(txt,xsize) in enumerate([('PROTOTYPE',870),('FIRST.',519)]):
  p=pop(t,15.57+.185*j,16.36+.185*j)
  if p<.005:continue
  y=(179 if square else 272) if narrow else 0
  y+=(-102 if j==0 else 112)*(1 if not square else .82)
  base=Group((0 if narrow else -353)-(1-p)*1037,y,-76+85*p,ay=31*(1-p),az=-2+7*(1-p),s=(.84 if square else .87 if ver else 1)*p*(1+.045*sin(t*3)))
  base.g(6,10,-10).txt(txt,xsize,'#459ada','anton',0)
  base.txt(txt,xsize,white,'anton',0)
 for j in range(8):
  a=j*2.4
  star(Group(476*cos(a),370*sin(a),33,az=t*36),54*max(0,sin(t*6+j)))
 dof(27,1.27,.053)
 if t<15.95:plane(Group(z=1880),215,222,white,op=1-E(t,15.55,15.94))
 if t>17.75:
  iris=E(t,17.75,18.24)
  disc(Group(z=1710),228*iris+.5,1,white,.1,0,.01)
@lru_cache(None)
def card_art():
 im,d=tex(948,594,'#ffca37',54)
 for i in range(28):
  d.ellipse((303+i*12,-37+i*12,1316-i*12,1016-i*12),outline='#ffad1a',width=4)
 d.rounded_rectangle((89,200,265,342),26,fill='#ffeca1',outline='#ba7625',width=5)
 for i in range(3): d.line((99,231+39*i,257,231+39*i),fill='#cc9653',width=6)
 d.rounded_rectangle((139,215,212,327),22,fill='#ffdd74',outline='#bb7836',width=5)
 d.ellipse((658,400,786,528),fill='#ff8056');d.ellipse((743,400,871,528),fill='#ffebac')
 for i in range(3):d.arc((726-13*i,65-12*i,828+13*i,159+12*i),-38,38,fill='#fff7da',width=8)
 return np.array(im)
def paycard(g):
 g.block(635,401,18,39,'#ec920d',.41,.85)
 g.g(z=10).plane(card_art(),635)
def customers(t):
 startcol('#fffafb')
 intro=E(t,18.02,18.76);exit=E(t,19.94,20.84)
 ring=Group(z=-110,ax=64*(1-intro),ay=23*(1-intro),az=-66+t*80,s=(3-2*intro)*(1+.7*exit))
 for i in range(3):
  a=i*2*pi/3;tint=['#ff4981','#ffb211','#3969ff'][i]
  ring.draw(13,(476,17,0,a,1.95),tint,.08,.43)
  for j in range(5):
   k=a+.18*j-.12
   ring.g(516*cos(k),516*sin(k)).obj(3,5+6*j,0,tint,.12,.71)
 for i in range(3):
  p=pop(t,18.19+i*.174,18.64+i*.174)
  if p<=0:continue
  k=Group((i-1)*197,-225+abs(i-1)*21,10,ax=44*(1-p),ay=109*(1-p),az=(i-1)*12,s=p)
  col=[blue,red,gold][i]
  sh(k.g(7,15,-48),153,153,.19,.5,.08)
  disc(k,81,25,col,11,.14,.57)
  oval(k.g(y=-20,z=20),23,24,15,white)
  oval(k.g(y=31,z=20),40,19,14,white)
 for i,(s,ss) in enumerate([('FIND 3 PAYING',662),('CUSTOMERS.',609)]):
  p=out(t,18.16+.10*i,18.77+.10*i)
  Group(0,-20+169*i+184*(1-p),27,ax=82*(1-p),s=p).txt(s,ss,ink,'anton',0)
 g=Group((1 if not narrow else .61)*(1147-396*intro-751*exit),208+26*sin(t*4)-209*exit,352+1039*exit,ax=25*(1-exit),ay=41-43*exit,az=18-379*exit,s=.57+1.06*exit)
 if narrow:
  g.C[1]+=(451 if not ver else 371)*(1-exit)
  g.C[0]-=(163 if ver else -122)*(1-exit)
 paycard(g)
 dof(75+exit*1250,1.48,.043)

@lru_cache(None)
def field():
 rng=np.random.default_rng(721)
 q=rng.normal(0,.81,(75000,6)).astype(np.float32)
 q[:,0]=rng.uniform(-pi,pi,len(q))
 q[:,3]=rng.random(len(q))**.61;q[:,4]=rng.random(len(q))
 q[:,5]=np.sign(q[:,5])
 return q
def galaxy(x,y,size,t,amp):
 f=field()
 dll.stars(ptr(f.ctypes.data),len(f),*[ct.c_float(i) for i in (x,y,size,t,amp)])
@lru_cache(None)
def big(s,outline,dot):
 im,d=tex(1800,400)
 f=font(381,'anton')
 x=20
 for c in s:
  color=white if c!='.' else dot
  d.text((x,361),c,font=f,fill=color if not outline else (0,0,0,0),anchor='ls',stroke_width=9 if outline else 0,stroke_fill=white)
  x+=f.getlength(c)-2
 l,t,r,b=im.getbbox()
 return np.asarray(im.crop((l-2,t-2,r+2,b+2))).copy()
def brand(t):
 startcol('#030406')
 intro=out(t,20.56,21.34)
 takeover=E(t,21.95,22.61)
 exit=E(t,22.94,23.65)
 end=E(t,23.44,24.23)
 size=(1030 if not narrow else 713)*(1+.17*takeover+1.82*exit)
 dx=(391 if not narrow else 121)*(1-takeover)
 dy=65 if not ver else 350
 galaxy(dx,dy,size,(t-20.5)*1.47,(1-.55*takeover)*intro*min(1,S*1.55)*.87)
 a=cv2.resize(frame,(W//6,H//6))
 glow=cv2.GaussianBlur(a,(19,19),5)
 frame[:]=cv2.addWeighted(frame,1,cv2.resize(glow,(W,H)),1.27,0)
 for j in range(38):
  b=sin(t*3+j*7.69)
  if b>0:star(Group(x=.49*w*sin(j*81.7+t*.06),y=.48*h*cos(j*2.11)),7+(j%7)*b*3,white,b*.85)
 if t<23.72:
  if t<22.6:
   bar=Group(y=-h*.422-270*(1-intro)-309*takeover)
   left=bar.g(x=-w*.418+116,s=.63)
   join(left,0)
   if not narrow:bar.g(x=30).txt('Home      Features      How it works      Models      About',617,white,'book',0)
   p=bar.g(x=.416*w-109)
   p.block(220,57,5,28,'#f3f5ff',.03,.02)
   p.g(z=6).txt('Start a battle',155,ink,'bold',-2)
  zoom=1+9.6*exit**2
  group=Group(x=(-w*.422+(1-intro)*(-800))*(1-takeover),y=-18*zoom,az=-3+3*intro,s=zoom)
  full=(157 if not narrow else 131 if square else 176)
  for i,s in enumerate(('TWO','MINDS.','ONE','ARENA.')):
   pic=big(s,i%2==0,blue if i==1 else gold)
   letterheight=(full-6)*(1-takeover)+takeover*(232 if narrow else 370)
   pw=letterheight*pic.shape[1]/pic.shape[0]
   x0=(pw/2)*(1-takeover)
   y0=(i-1.5)*full-(70 if not ver else 203)
   if i in (0,1,2):
    x0-=1777*takeover;y0-=takeover*220
   else:
    target=0
    y0=lerp(y0,target,takeover)
   group.g(x=x0,y=y0).plane(pic,pw,letterheight)
  if t<22.55:
   p=group.g(157,(358 if not narrow else 295 if square else 256)+660*takeover)
   p.g(x=56,y=-90).txt('One question. Two independent AI minds.',426,white,'book',-2)
   p.g(x=-13).block(283,75,7,37,'#ffffff',0,.01)
   p.g(x=-12,z=6).txt('Start a free battle',216,ink,'bold',-2)
  if t<21.05:
   q=E(t,20.56,21.05)
   paycard(Group(1615*q,-625*q,1413-533*q,ax=18*q,ay=-22*q,az=2+99*q,s=1.84-.55*q))
  if exit>.22:
   plane(Group(z=1800),352,352,white,op=E(exit,.22,.95))
 else:
  plane(Group(z=1502),692,692,white)
 if t>23.68:
  startcol('#fcfcfe')
  r=out(t,23.64,24.44)
  s=pop(t,23.70,24.43)
  g=Group(y=100*(1-r),s=.95 if narrow else 1.15)
  p=g.g(0,-108,44,ay=297*(1-r),az=-37*(1-r),s=s)
  sh(p.g(0,12,-18),192,192,.24,.26,.09,'#163253')
  p.block(194,194,25,45,'#020916',.09,.08,11)
  p.g(z=14).plane(logo,159)
  if t<24.69:
   ph=E(t,23.7,24.69)
   for j,col in enumerate([blue,gold]):
    a=ph*7.9+j*pi;rr=119+172*ph
    orbit=g.g(0,-108,ax=-8,ay=9,az=47)
    orbit.draw(13,(rr,11*(1-ph)+.1,0,a,(1-ph)*2.3),col,.08,.61)
    star(orbit.g(rr*cos(a),rr*sin(a),45),66*(1-ph),col)
  g.g(y=76+87*(1-r)).txt('SANGRAM AI',671,'#04080d','black',-3,r)
  q=out(t,24.19,24.87)
  g.g(y=198+54*(1-q)).txt('sangramai.tech',414,'#1946df','book',-3,q)
def render(i):
 t=i/24
 if t<2.67:phone(t)
 elif t<9.70:office(t)
 elif t<15.66:sketch(t)
 elif t<18.16:sky(t)
 elif t<20.63:customers(t)
 else:brand(t)
 return finish(i)
