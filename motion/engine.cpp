// CPU-only triangle rasterizer. RGB frames, perspective-correct RGBA textures.
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstring>
using namespace std;
using Byte=unsigned char;
#ifdef _WIN32
#define EXPORT extern "C" __declspec(dllexport)
#else
#define EXPORT extern "C" __attribute__((visibility("default")))
#endif
struct V {
 float x=0,y=0,z=0;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float k)const{return {x*k,y*k,z*k};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return *this*(1.f/sqrtf(dot(*this)+1e-14f));}
};
const float pi=3.14159265f;
struct P{V pos,n;float u,v;};
int W,H,tw,th;float D,S;Byte *img,*tex;vector<float> depth; V X,Y,Z,C,base;float metallic,shine,alpha;
inline Byte b(float f){return (Byte)clamp(f,0.f,255.f);}
inline V at(Byte* p){return {(float)*p,(float)p[1],(float)p[2]};}
inline float sq(float x){return x*x;}
inline float spec(float x){x=sq(sq(sq(max(0.f,x))));return sq(sq(x));}
inline float smooth(float x){x=clamp(x,0.f,1.f);return sq(x)*(3-2*x);}
P pt(V p,V n,float u=0,float v=0){
 V a=C+X*p.x+Y*p.y+Z*p.z;float k=D/max(30.f,D-a.z);
 return {{W*.5f+S*k*a.x,H*.5f+S*k*a.y,k},(X*n.x+Y*n.y+Z*n.z).unit(),u*(tw-1),v*(th-1)};
}
void tri(P a,P c,P e){
 auto A=a.pos,B=c.pos-A,F=e.pos-A;
 float det=B.x*F.y-B.y*F.x;if(fabsf(det)<.0001f)return;
 int x1=max(0,(int)ceil(min({A.x,c.pos.x,e.pos.x}))),x2=min(W-1,(int)floor(max({A.x,c.pos.x,e.pos.x})));
 int y1=max(0,(int)ceil(min({A.y,c.pos.y,e.pos.y}))),y2=min(H-1,(int)floor(max({A.y,c.pos.y,e.pos.y})));
 if(x2<x1||y2<y1)return;
 float dx=F.y/det,dy=-F.x/det,ex=-B.y/det,ey=B.x/det;
 for(int y=y1;y<=y2;++y){
   float l=(x1-A.x)*dx+(y-A.y)*dy,r=(x1-A.x)*ex+(y-A.y)*ey;
   int i=y*W+x1;
   for(int x=x1;x<=x2;++x,++i,l+=dx,r+=ex){
    float h=1-l-r;if(min(h,min(l,r))<-.00004f)continue;
    float d=A.z+l*B.z+r*F.z;if(d<=depth[i])continue;
    V m=base;float opacity=alpha;
    if(tex){
      float u=clamp((h*a.u*A.z+l*c.u*c.pos.z+r*e.u*e.pos.z)/d,0.f,tw-1.001f);
      float v=clamp((h*a.v*A.z+l*c.v*c.pos.z+r*e.v*e.pos.z)/d,0.f,th-1.001f);
      int j=(int)v*tw+(int)u;Byte *p=tex+j*4,*q=p+tw*4;u-=int(u);v-=int(v);
      float t1=(1-u)*(1-v),t2=u*(1-v),t3=v*(1-u),t4=u*v;
      opacity*=(p[3]*t1+p[7]*t2+q[3]*t3+q[7]*t4)*(.003921569f);
      if(opacity<.004f)continue;
      m=at(p)*t1+at(p+4)*t2+at(q)*t3+at(q+4)*t4;
    }
    if(shine>=0){
     V n=(a.n*h+c.n*l+e.n*r).unit();
     V view=V{(W*.5f-x)/(D*S),(H*.5f-y)/(D*S),1}.unit();
     float nv=n.dot(view); if(nv<0){n=n*(-1.f);nv=-nv;}
     V ref=n*(2*nv)-view;
     float fres=sq(1-nv)*(1-nv);
     float key=max(0.f,n.dot({-.46f,-.62f,.634f}));
     float fill=max(0.f,n.dot({.66f,.44f,.60f}));
     float diffuse=.38f+.71f*key+.22f*fill;
     float white=spec(ref.dot({-.46f,-.62f,.634f}))*141.f+spec(ref.dot({.78f,-.48f,.401f}))*235.f;
     float line=smooth((.13f-abs(ref.x*.58f+ref.y*.85f+.39f))*23.f);
     float line2=smooth((.05f-abs(ref.x+.55f))*38.f);
     float env=.12f+.33f*(1-ref.y)+.22f*ref.x+.53f*smooth((ref.y-.16f)*16)+.5f*line+.21f*line2;
     float sp=shine*(white+55*fres+line*52+line2*28);
     m=m*(diffuse*(1-metallic)+metallic*env)+V{sp,sp,sp};
     m=m+V{.48f,.47f,1}*(fres*82)+V{1,.73f,.56f}*(spec(ref.dot({.48f,.81f,-.33f}))*112);
    }
    Byte* dest=img+i*3;
    if(opacity<.999f)m=m*opacity+at(dest)*(1-opacity);
    if(opacity>.45f)depth[i]=d;dest[0]=b(m.x);dest[1]=b(m.y);dest[2]=b(m.z);
   }
 }
}
void quad(P a,P b,P c,P d){tri(a,b,c);tri(c,d,a);}
EXPORT void start(Byte* target,int w,int h,float dist){
 W=w;H=h;D=dist;S=min(w,h)/1080.f;img=target;
 depth.resize(w*h);memset(depth.data(),0,w*h*sizeof(float));
}
EXPORT void draw(int type,float *val,Byte* texture,int w,int h){
 auto read=[&](int i){return V{val[i],val[i+1],val[i+2]};};
 X=read(0);Y=read(3);Z=read(6);C=read(9);base=read(12);
 metallic=val[15];shine=val[16];alpha=val[17];float a=val[18],b=val[19],c=val[20],r=val[21],t=val[22];
 tex=texture;tw=w;th=h;
 if(type==0){
   V n={0,0,1};
   quad(pt({-a/2,-b/2,0},n,0,0),pt({a/2,-b/2,0},n,1,0),pt({a/2,b/2,0},n,1,1),pt({-a/2,b/2,0},n,0,1));
 }else if(type==1){
   a/=2;b/=2;c/=2;
   float bevel=min({c,r,t});
   P prev[60],row[60];
   for(int j=0;j<=13;j++){
     float theta=(j<=6?j:j-1)*pi/12;
     float z=(j<=6?c-bevel:-c+bevel)+bevel*cos(theta);
     float rad=r-bevel+bevel*sin(theta);
     for(int i=0;i<60;i++){
       int side=i/15;float q=(side+(i%15)/14.f)*pi*.5f;
       float x=cos(q),y=sin(q);
       row[i]=pt({(side==0||side==3?a-r:r-a)+rad*x,(side<2?b-r:r-b)+rad*y,z},{x*sinf(theta),y*sinf(theta),cosf(theta)});
     }
     for(int i=0;i<60;i++){
      int k=(i+1)%60;
      if(j==0||j==13)tri(pt({0,0,z},{0,0,j==0?1.f:-1.f}),row[i],row[k]);
      if(j)quad(prev[i],prev[k],row[k],row[i]);
     }
     memcpy(prev,row,sizeof(row));
   }
 }else if(type>=8){
   int na=type==9?192:type==11?42:84,nb=type==10?84:type==8?1:30;
   auto f=[&](float u,float v){
     float A=u*pi*2,x=cosf(A),y=sinf(A);
     if(type==8)return V{(a+(b-a)*v)*x,(a+(b-a)*v)*y,c*v};
     if(type==9){
       float s=abs(sinf(A*4)),rad=a*v*(.994f-.043f*s*s),z=b*(1-.69f*v*v-.31f*sq(sq(v)))+s*a*.068f*v;
       return V{x*rad,y*rad,z};
     }
     if(type==10){
       float px=(v-.5f)*a;
       float m=powf(max(.00001f,1-sq(sq(2*v-1))),.36f);
       float fold=expf(-sq((v-.29f)*7))*sinf(58*v+3*y)*.024f;
       float seam=expf(-sq((y-.16f)*55))*.022f;
       float radius=(.775f+.241f*smooth((v-.22f)*2.3f)+fold-seam)*m;
       float py=b*radius*copysignf(powf(abs(x),.78f),x)+b*.12f*sinf(6.28f*v);
       float pz=c*radius*y-c*.27f*v*v;return V{px,py,pz};
     }
     if(type==11)return V{a*(u-.5f),b*(v-.5f),c*(sinf(5*u+t)*.29f+sq(v)*sinf(4*v+t)+r*sq(u))};
     if(type==12)return V{a*cosf(A)*v,b*sinf(A)*v,c*(1-v*v)};
     if(type==13)return V{(a+b*cosf(2*pi*v))*cosf(r+t*u),(a+b*cosf(2*pi*v))*sinf(r+t*u),b*sinf(2*pi*v)};
     return V{};
   };
   P prev[202],row[202];
   for(int j=0;j<=nb;j++){
     for(int i=0;i<=na;i++){
       float u=(float)i/na,v=(float)j/nb;
       V p=f(u,v),U=f(u+.0007f,max(.001f,v))-f(u-.0007f,max(.001f,v)),Vv=f(u,v+.0006f)-f(u,v-.0006f);
       V n=U.cross(Vv).unit();
       if(type==9 && (i%24==0))n.z+=.46f;
       row[i]=pt(p,n,u,v);
       if(i&&j)quad(prev[i-1],prev[i],row[i],row[i-1]);
     }memcpy(prev,row,sizeof(row));
   }
 }else{
   int steps=type==3?36:92,around=type==7?12:32;
   P prev[36],row[36];
   for(int i=0;i<=steps;i++){
     float u=2*pi*i/steps;
     V ortho={cosf(u),sinf(u),0},up={0,0,1};
     for(int j=0;j<=around;j++){
       float v=2*pi*j/around;V n=ortho*cosf(v)+up*sinf(v);
       if(type==3){
         float q=pi*i/steps;n={cosf(v)*sinf(q),sinf(v)*sinf(q),cosf(q)};row[j]=pt(n*a,n);
       }else if(type==7){
         float q=pi*(j<=5?j:j-2)/10;n=ortho*sinf(q)+up*cosf(q);
         row[j]=pt(ortho*(j==0||j==12?0.f:a-b)+n*b+up*(j<=5?c-b:b-c),n);
       }else row[j]=pt(ortho*a+n*b,n);
       if(j&&i)quad(prev[j-1],prev[j],row[j],row[j-1]);
     }memcpy(prev,row,sizeof(row));
   }
 }
}
EXPORT void grain(Byte* dst,int size,int seed){
 unsigned s=seed+117;
 for(int i=0;i<size;i++,dst+=3){
   s^=s<<13;s^=s>>17;s^=s<<5;int a=int(s%7)-3;
   for(int j=0;j<3;j++)dst[j]=clamp(int(dst[j])+a,0,255);
 }
}
EXPORT void focus(Byte* blur,float focal,float fnum,float glow){
 for(int i=0;i<W*H;++i){
   Byte* d=img+3*i;float k=smooth((abs(depth[i]-focal)-.055f)*fnum);
   V a=at(d),m=at(blur+i*3);
   a=a*(1-k)+m*(k+smooth((m.x+m.y+m.z-598)*.006f)*glow);
   d[0]=b(a.x);d[1]=b(a.y);d[2]=b(a.z);
 }
}
EXPORT void stars(float *xyz,int n,float xoff,float yoff,float size,float phase,float amt){
 for(int j=0;j<n;j++,xyz+=6){
   float u=xyz[0],v=xyz[1],z=xyz[2],q=xyz[3],sp=xyz[4],side=xyz[5];
   float i=u+phase*.52f+v*.095f,rad=.18f+q*.92f;
   float rx=cosf(i)*rad,ry=sinf(i)*rad;
   float xy=.35f*rx+.28f+v*.035f;
   float a=(xy+z*.11f+ry*.08f)*side;
   float bb=(ry*.38f*(.62f+.36f*q)-.13f*side-.28f*a+z*.07f+.08f*sinf(6*rx+phase))*1.07f;
   float px=(xoff+size*a)*S+W*.5f,py=(yoff+size*bb)*S+H*.5f;
   float radius=(.43f+sp*sp*sp*1.7f+((j%730==0)?5:0))*S*size*.0014f;
   radius=clamp(radius,.73f,11.f);
   if(px<-11||px>=W+11||py<-11||py>=H+11)continue;
   float hot=sp*sp*sp;
   V col=side>0?V{248,145+60*hot,24+105*hot}:V{43+94*hot,119+73*hot,250};
   col=col*(amt*(.18f+.64f*hot)*(.7f+.29f*sinf(phase*3+z*9)));
   for(int y=max(0,int(py-radius));y<=min(H-1,int(py+radius));y++)for(int x=max(0,int(px-radius));x<=min(W-1,int(px+radius));x++){
     float g=1-(sq(x-px)+sq(y-py))/(radius*radius);
     if(g<=0)continue;
     Byte* d=img+3*(x+y*W);V o=at(d)+col*g;
     d[0]=b(o.x);d[1]=b(o.y);d[2]=b(o.z);
   }
 }
}