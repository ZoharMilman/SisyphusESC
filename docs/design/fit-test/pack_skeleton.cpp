#include <bits/stdc++.h>
using namespace std; typedef float F;
struct P{string r;char c;int m;F w,h,x,y;int o,s,f;F hx,hy,hw,hh;}; vector<P>p; struct N{F w=1;vector<int>a;vector<F>dx,dy;};vector<N>n;struct G{int a,b;F d;};vector<G>g;
vector<vector<int>>pn,pg; F S; const F HS=18; mt19937 R; F u(){return R()*(1.0f/4294967296.0f);}
static vector<F>X0,Y0,X1,Y1;static vector<int>SD;
void box(int i,F&a,F&b,F&c,F&d){F w=p[i].o&1?p[i].h:p[i].w,h=p[i].o&1?p[i].w:p[i].h;a=p[i].x-w/2;c=p[i].x+w/2;b=p[i].y-h/2;d=p[i].y+h/2;}
static vector<int>GB;
void put(int i){box(i,X0[i],Y0[i],X1[i],Y1[i]);SD[i]=p[i].s;}
F ovl(int i){F a=X0[i],b=Y0[i],c=X1[i],d=Y1[i];int s=SD[i];F t=0;int N=p.size();
 #pragma omp simd reduction(+:t)
 for(int j=0;j<N;j++){F w=min(c,X1[j])-max(a,X0[j]),h=min(d,Y1[j])-max(b,Y0[j]);t+=(j!=i&&(SD[j]==s||SD[j]==2)&&w>0&&h>0)?(w*h+0.6f*min(w,h)+0.03f):0;}return t;}
vector<F> RE,RH;vector<int> RS,NO,QU,NL,QL;
F quiet(int i){F t=0;auto one=[&](int a,int b){if(SD[a]!=SD[b])return;F x=max(0.f,max(X0[a]-X1[b],X0[b]-X1[a])),y=max(0.f,max(Y0[a]-Y1[b],Y0[b]-Y1[a])),d=hypotf(x,y);if(d<4.2f)t+=(4.2f-d);};if(QU[i])for(int j:NL)one(i,j);if(NO[i])for(int j:QL)one(j,i);return t*.12f;}
F outc(int i){F e=S/2-(p[i].f==1?0.f:.07f),t=0;
 if(!RE.empty()&&p[i].f!=1){if(RE[i]>0){F q=S/2-RE[i];t+=.4f*(max(0.f,-q-X0[i])+max(0.f,-q-Y0[i])+max(0.f,X1[i]-q)+max(0.f,Y1[i]-q));}if(RS[i]>=0&&SD[i]!=RS[i])t+=1.5f;t+=quiet(i);}
 if(p[i].c!='V'){const F q=e-1.5f;for(int a=0;a<2;a++)for(int b=0;b<2;b++){F x=(a?X1[i]:-X0[i])-q,y=(b?Y1[i]:-Y0[i])-q;if(x>0&&y>0){F r=sqrtf(x*x+y*y)-1.5f;if(r>0)t+=r+.05f;}}}

 for(int a=-1;a<2;a+=2)for(int b=-1;b<2;b+=2){F hx=12.75f*a,hy=12.75f*b,dx=max(0.f,max(X0[i]-hx,hx-X1[i])),dy=max(0.f,max(Y0[i]-hy,hy-Y1[i])),r=dx*dx+dy*dy;const F HR=3.47f+(RH.empty()?0.f:RH[i]);if(r<HR*HR&&p[i].c!='V'&&p[i].c!='H')t+=(HR-sqrtf(r))*(r<12.39f?1.f:.4f)+(r<12.39f?.1f:0.f);}

 if(p[i].c=='V'){auto&q=p[i];return 2*(max(0.f,q.hx-q.hw/2-X0[i])+max(0.f,X1[i]-q.hx-q.hw/2)+max(0.f,q.hy-q.hh/2-Y0[i])+max(0.f,Y1[i]-q.hy-q.hh/2));}
 if(SD[i]==1)for(int j:GB){F w=min(X1[i],X1[j])-max(X0[i],X0[j]),h=min(Y1[i],Y1[j])-max(Y0[i],Y0[j]);if(w>0&&h>0){if(p[i].w>8.3f&&p[i].h>8.3f&&p[i].w<8.5f){const F d=2.85f;F x=p[i].x,y=p[i].y;F o=max(0.f,x-d-X0[j])+max(0.f,X1[j]-x-d)+max(0.f,y-d-Y0[j])+max(0.f,Y1[j]-y-d);t+=min(o,0.12f*w*h+0.1f);}else t+=0.12f*w*h+0.05f*min(w,h);}}
 if(p[i].r[0]==67&&Y1[i]>-12.6f&&Y0[i]<12.6f)t+=max(0.f,X1[i]-(S/2-3))*1.2f;
t+=max(0.f,-e-X0[i])+max(0.f,-e-Y0[i])+max(0.f,X1[i]-e)+max(0.f,Y1[i]-e);
 char c=p[i].c;F cx=p[i].x,cy=p[i].y;
if(p[i].m){int m=p[i].m;F qx=(m==2||m==3?1:-1)*cx,qy=(m>=3?1:-1)*cy;t+=0.5f*(max(0.f,-qx-1)+max(0.f,-qy-1));}
 if(c=='K'&&p[i].r[0]=='J')t+=2*(max(0.f,fabsf(cx)-15.8f)+max(0.f,fabsf(cy)-15.8f));
 if(c=='F')t+=max(0.f,max(max(-HS-X0[i],X1[i]-HS),max(-HS-Y0[i],Y1[i]-HS)));
 if(c=='T'&&p[i].s==0){F in=min(min(X1[i]+HS,HS-X0[i]),min(Y1[i]+HS,HS-Y0[i]));t+=max(0.f,in-0.2f);} 
 if(c=='E'||c=='M'){F q=min(min(X0[i]+e,e-X1[i]),min(Y0[i]+e,e-Y1[i]));t+=max(0.f,q)*0.7f;
   if(c=='M'&&p[i].s==0){F in=min(min(X1[i]+HS,HS-X0[i]),min(Y1[i]+HS,HS-Y0[i]));t+=max(0.f,in-0.7f);}}
 return t;}
F gd(const G&q){F a=max(0.f,max(X0[q.a]-X1[q.b],X0[q.b]-X1[q.a])),b=max(0.f,max(Y0[q.a]-Y1[q.b],Y0[q.b]-Y1[q.a]));return max(0.f,hypotf(a,b)-q.d);}
F nl(const N&q){F a=1e9,b=1e9,c=-1e9,d=-1e9;for(size_t k=0;k<q.a.size();k++){auto&z=p[q.a[k]];F dx=q.dx[k],dy=q.dy[k],x,y;if(z.s==1)dx=-dx;switch(z.o){case 0:x=dx;y=dy;break;case 1:x=dy;y=-dx;break;case 2:x=-dx;y=-dy;break;default:x=-dy;y=dx;}x+=z.x;y+=z.y;a=min(a,x);b=min(b,y);c=max(c,x);d=max(d,y);}return q.w*(c-a+d-b);}
F wl(int i){F t=0;for(int k:pn[i])t+=nl(n[k]);return t*0.05f;} F gl(int i){F t=0;for(int k:pg[i])t+=gd(g[k]);return t*5.0f;}
int main(int ac,char**av){S=atof(av[2]);R.seed(atoi(av[3]));double M=atof(av[4])*1e6;ifstream f(av[1]);int k;f>>k;p.resize(k);for(auto&q:p){f>>q.r>>q.c>>q.m>>q.w>>q.h>>q.f>>q.x>>q.y>>q.o>>q.s;if(!q.f)q.s=1;if(q.f==2){f>>q.hw>>q.hh;q.hx=q.x;q.hy=q.y;}}for(int i=0;i<k;i++)if(p[i].c=='G')GB.push_back(i);
 f>>k;n.resize(k);pn.resize(p.size());pg.resize(p.size());for(int i=0;i<k;i++){int z;f>>z>>n[i].w;set<int>s;while(z--){int a;F b,c;f>>a>>b>>c;n[i].a.push_back(a);n[i].dx.push_back(b);n[i].dy.push_back(c);s.insert(a);}for(int a:s)pn[a].push_back(i);}
 f>>k;g.resize(k);for(int i=0;i<k;i++){f>>g[i].a>>g[i].b>>g[i].d;pg[g[i].a].push_back(i);pg[g[i].b].push_back(i);}
 int K=p.size();X0.resize(K);Y0=X1=Y1=X0;SD.resize(K);int h=0;F e=S/2;vector<int>mv;
 for(int i=0;i<K;i++){auto&q=p[i];if(q.f>=2)mv.push_back(i);if(!q.f){mv.push_back(i);int d=0;/*quadrant of motor m: 1 top left, then clockwise*/F sx=q.m==0?0:(q.m==2||q.m==3?1:-1),sy=q.m==0?0:(q.m>=3?1:-1);q.x=sx*e/2+(u()-.5)*(q.m?e:2*e)*.8;q.y=sy*e/2+(u()-.5)*(q.m?e:2*e)*.8;if(q.c=='L')q.s=u()<.45;if(q.c=='K')q.s=0;}
  put(i);}
 {ifstream z("rules.txt");RE.resize(K);RH=RE;RS.resize(K);NO=RS;QU=RS;for(int i=0;i<K;i++){z>>RE[i]>>RH[i]>>RS[i]>>NO[i]>>QU[i];if(NO[i])NL.push_back(i);if(QU[i])QL.push_back(i);}}
 double T0=6,T1=0.01;if(ac>6){T0=atof(av[7]);ifstream z(av[6]);string r,cc;int m;F w,hh;for(int i=0;i<K;i++){auto&q=p[i];z>>r>>q.x>>q.y>>q.o>>q.s>>cc>>m>>w>>hh;put(i);}}
 for(double it=0;it<M;it++){double z=it/M,T=T0*pow(T1/T0,z);F WO=ac>6?20:0.5+20*z*z;int i=mv[R()%mv.size()];P o=p[i];int j=-1;P oj;
  F c0=0,c1=0;F st=ac>6?max(0.1,3*pow(1-z,2.0)):max(0.15,e*2*pow(1-z,2.0));F q=u();
  if(q<.12){j=mv[R()%mv.size()];if(j==i||p[j].c!=p[i].c||p[i].f||p[j].f)continue;oj=p[j];}
  auto ev=[&](){F t=WO*(ovl(i)+8*outc(i))+wl(i)+gl(i);if(j>=0)t+=WO*(ovl(j)+8*outc(j))+wl(j)+gl(j);return t;};
  c0=ev();
  if(j>=0){swap(p[i].x,p[j].x);swap(p[i].y,p[j].y);swap(p[i].s,p[j].s);swap(p[i].o,p[j].o);put(j);}
  else if(p[i].f==2){p[i].x+=(u()-.5)*3;p[i].y+=(u()-.5)*3;}
  else if(p[i].f==3)p[i].o=R()&3;
  else if(q<.25)p[i].o=R()&3;
  else if(q<.32&&(p[i].c=='L'||p[i].c=='T'||p[i].c=='M'))p[i].s^=1;
  else if(q<.42&&pg[i].size()){auto&G1=g[pg[i][R()%pg[i].size()]];int b=G1.a==i?G1.b:G1.a;p[i].x=p[b].x+(u()-.5)*8;p[i].y=p[b].y+(u()-.5)*8;}
  else{p[i].x+=(u()-.5)*st;if(u()<.7)p[i].y+=(u()-.5)*st;}
  put(i);c1=ev();
  if(c1>c0&&u()>exp((c0-c1)/T)){p[i]=o;put(i);if(j>=0){p[j]=oj;put(j);}}
 }
 F t=0,oo=0,w=0,gg=0;int bad=0,gb=0;for(int i:mv){F a=ovl(i);t+=a;if(a>.034)bad++;oo+=outc(i);}for(auto&q:n)w+=nl(q);for(auto&q:g){F d=gd(q);gg+=d;gb+=d>1;}
 F a0=0,a1=0;for(int i=0;i<K;i++){if(p[i].c=='H'||p[i].c=='G')continue;F q=p[i].w*p[i].h;if(p[i].s!=1)a0+=q;if(p[i].s!=0)a1+=q;}string bd;for(int i=0;i<K;i++)if(ovl(i)>.034&&p[i].f&&p[i].c!='X')bd+=p[i].r+" ";for(int i:mv)if(ovl(i)>.034||outc(i)>.1)bd+=p[i].r+"* ";bd=bd.substr(min(bd.size(),bd.find("*")==string::npos?bd.size():bd.rfind(" ",bd.find("*"))));F fr=S*S-4*38.5;
 printf("[%s]\n%s S=%.0f seed %s fill heatsink side %.0f%% control %.0f%% | parts overlapping %d, area %.1f mm2, outside %.1f mm, groups >1 mm too far %d/%zu, wire %.0f mm\n",bd.c_str(),av[1],S,av[3],100*a0/fr,100*a1/fr,bad,t/2,oo,gb,g.size(),w);
 {string v;int nv=0;for(int i:mv)if(outc(i)>.1){nv++;v+=p[i].r+" ";}printf("rule misses %d: %s\n",nv,v.substr(0,260).c_str());}
 if(ac>5){ofstream q(av[5]);for(auto&z:p)q<<z.r<<" "<<z.x<<" "<<z.y<<" "<<z.o<<" "<<z.s<<" "<<z.c<<" "<<z.m<<" "<<z.w<<" "<<z.h<<"\n";}}
