// Negotiated-congestion grid router. Layers 0 F.Cu, 1 In3.Cu, 2 B.Cu. Input see gen.py
#include <bits/stdc++.h>
using namespace std;
const double G=.05; const int N=944, LN=LNN, KN=4; // 47.2 mm
const double HALF=23.6; const int SZ=N*N*LN;
double VR=.225; double MR[KN]={.1,.175,.25,.225};          // map radii: 0.2, 0.35, 0.5 track, via
struct Net{string name; int cls; double clr; bool plane; bool l4; };
struct Item{int net; double x0,y0,x1,y1; int lay; char kind; bool circ; int comp; };
vector<Net> nets; vector<Item> items;
vector<int> own[KN]; vector<short> occ[KN]; vector<float> hist_[2]; vector<int> hole; vector<char> hist;
vector<int> stamp[KN]; int stampId=0;
inline int id(int l,int y,int x){return (l*N+y)*N+x;}
inline double co(int i){return -HALF+G*(i+.5);} inline int ix(double v){return (int)floor((v+HALF)/G);}
void blockFixed(const Item&a,double clr){
  for(int k=0;k<KN;k++){ double r=MR[k]+clr+.004;
    for(int l=0;l<LN;l++) if(a.lay>>l&1)
    for(int y=max(0,ix(a.y0-r));y<=min(N-1,ix(a.y1+r));y++)for(int x=max(0,ix(a.x0-r));x<=min(N-1,ix(a.x1+r));x++){
      double X=co(x),Y=co(y),d;
      if(a.circ) d=hypot(X-(a.x0+a.x1)/2,Y-(a.y0+a.y1)/2)-(a.x1-a.x0)/2;
      else d=hypot(max({a.x0-X,0.,X-a.x1}),max({a.y0-Y,0.,Y-a.y1}));
      if(d<r){int&o=own[k][id(l,y,x)]; int n=a.net; if(o==-1)o=n; else if(o!=n)o=-2;}
    }}
}
struct Seg{int cell; char w;};        // w: map index of the copper (0..2), 3 = via
struct Route{vector<vector<Seg>> paths; vector<array<int,2>> cover[KN];vector<int> cov[KN]; vector<int> vias;};
vector<Route> R; vector<double> cwBase;
vector<vector<array<int,2>>> disc; // not used
map<int,vector<array<int,2>>> discs;
const vector<array<int,2>>& dsc(double r){int key=(int)lround(r*1000); auto&v=discs[key]; if(v.empty()){int m=ceil(r/G);for(int y=-m;y<=m;y++)for(int x=-m;x<=m;x++)if(hypot(x,y)*G<r-1e-9)v.push_back({y,x});} return v;}
double halfOf(int net,int w){ if(w==3)return VR; if(nets[net].cls==3) return .125; return MR[w]; }
void commit(int n){ Route&r=R[n];
  for(int k=0;k<KN;k++){ stampId++; r.cov[k].clear();
    for(auto&p:r.paths)for(auto&s:p){ double rad=halfOf(n,s.w)+nets[n].clr+MR[k]+.004; const auto&D=dsc(rad); int l=s.cell/(N*N),y=s.cell/N%N,x=s.cell%N;
      for(int L=0;L<LN;L++){ if(s.w!=3&&L!=l)continue;
        for(auto&d:D){int Y=y+d[0],X=x+d[1]; if(Y<0||X<0||Y>=N||X>=N)continue; int c=id(L,Y,X); if(stamp[k][c]!=stampId){stamp[k][c]=stampId;occ[k][c]++;r.cov[k].push_back(c);}}}}}
}
void rip(int n){for(int k=0;k<KN;k++){for(int c:R[n].cov[k])occ[k][c]--;R[n].cov[k].clear();} for(int v:R[n].vias) ; R[n].paths.clear();R[n].vias.clear();}
vector<float> dist; vector<int> prv; vector<int> seen; int sid=0; vector<char> wid;
double PRES=.5; float L4C=1.3f; vector<int> tgt; int tid=0;
vector<float> hst[KN];
inline bool fixedOk(int k,int c,int n){int o=own[k][c];return o==-1||o==n;}
int fails;
bool routeNet(int n){
  Net&q=nets[n]; Route&r=R[n];
  // components
  vector<int> it; for(int i=0;i<(int)items.size();i++) if(items[i].net==n) it.push_back(i);
  set<int> comps; for(int i:it) if(items[i].kind!='o') comps.insert(items[i].comp);
  int wide=q.cls==3?1:q.cls; bool ok=true;
  // label: cell-> component via map
  unordered_map<int,int> lab; 
  auto addItem=[&](int i){Item&a=items[i]; double sh=min(.06,min(a.x1-a.x0,a.y1-a.y0)/2-.03);
    for(int l=0;l<LN;l++)if(a.lay>>l&1)for(int y=ix(a.y0+sh);y<=ix(a.y1-sh);y++)for(int x=ix(a.x0+sh);x<=ix(a.x1-sh);x++) if(x>=0&&y>=0&&x<N&&y<N) lab[id(l,y,x)]=a.comp;};
  for(int i:it) addItem(i);
  int WX0=N,WY0=N,WX1=0,WY1=0; for(int i:it) if(!q.plane||items[i].kind=='p'){WX0=min(WX0,ix(items[i].x0));WY0=min(WY0,ix(items[i].y0));WX1=max(WX1,ix(items[i].x1));WY1=max(WY1,ix(items[i].y1));}
  int mg=q.cls==2?140:90; WX0=max(1,WX0-mg);WY0=max(1,WY0-mg);WX1=min(N-2,WX1+mg);WY1=min(N-2,WY1+mg);
  const int PL=-7; // plane component
  if(q.plane){ bool any=false; }
  while(comps.size()>1 || (q.plane && !comps.empty() && !(comps.size()==1&&*comps.begin()==PL))){
    int src=-999; for(int c:comps) if(c!=PL){src=c;break;} if(src==-999)break;
    double bx0=1e9,by0=1e9,bx1=-1e9,by1=-1e9;
    sid++; priority_queue<pair<float,int>,vector<pair<float,int>>,greater<>> H;
    for(auto&e:lab){ int y=e.first/N%N,x=e.first%N; if(e.second!=src){bx0=min(bx0,(double)x);bx1=max(bx1,(double)x);by0=min(by0,(double)y);by1=max(by1,(double)y);} }
    int ox0=WX0,oy0=WY0,ox1=WX1,oy1=WY1; if(q.plane){int a0=N,b0=N,a1=0,b1=0; for(auto&e:lab)if(e.second==src){int y=e.first/N%N,x=e.first%N;a0=min(a0,x);a1=max(a1,x);b0=min(b0,y);b1=max(b1,y);} WX0=max(1,a0-60);WX1=min(N-2,a1+60);WY0=max(1,b0-60);WY1=min(N-2,b1+60);}
    struct Rs{int&a,&b,&c,&d;int p,q,r,s;~Rs(){a=p;b=q;c=r;d=s;}} rs{WX0,WY0,WX1,WY1,ox0,oy0,ox1,oy1};
    auto h=[&](int c)->float{ if(q.plane)return 0; int y=c/N%N,x=c%N; double dx=max({bx0-x,0.,x-bx1}),dy=max({by0-y,0.,y-by1}); return .97*(max(dx,dy)+.41*min(dx,dy));};
    for(auto&e:lab) if(e.second==src){dist[e.first]=0;seen[e.first]=sid;prv[e.first]=-1;wid[e.first]=0;H.push({h(e.first),e.first});}
    int end=-1; bool endVia=false; 
    while(!H.empty()){
      auto[f,c]=H.top();H.pop(); int l=c/(N*N),y=c/N%N,x=c%N; float d=dist[c]; if(f>d+h(c)+1e-3)continue;
      if(c==-1)break;
      auto L=lab.find(c); if(L!=lab.end()&&L->second!=src){end=c;break;}
      if(q.plane && wid[c]==9){end=c;break;}
      float lc=l==1?(q.l4?L4C:1e9f):1.f;
      for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++)if(dx||dy){int Y=y+dy,X=x+dx; if(Y<WY0||X<WX0||Y>WY1||X>WX1)continue; if(l==1&&!q.l4)continue;
        int e=id(l,Y,X); int w=-1; float cost=0; float len=dx&&dy?1.414f:1.f;
        if(fixedOk(wide,e,n)){ w=wide; cost=len*lc*(1+hst[wide][e])*(1+PRES*occ[wide][e]); }
        if(q.cls!=0&&q.cls!=3 && fixedOk(0,e,n)){ float c2=len*lc*(q.cls==2?1.8f:1.15f)*(1+hst[0][e])*(1+PRES*occ[0][e]); if(w<0||c2<cost){w=0;cost=c2;} }
        if(w<0)continue; float nd=d+cost; if(seen[e]!=sid||nd<dist[e]-1e-4){seen[e]=sid;dist[e]=nd;prv[e]=c;wid[e]=w;H.push({nd+h(e),e});}
      }
      // via
      { bool good=true; float pc=0; int base=id(0,y,x); if(hole[base]>=0||hole[base]==-2) good=false;
        for(int k=0;k<LN&&good;k++){int e=id(k,y,x); if(!fixedOk(3,e,n))good=false; else {pc+=occ[3][e]*PRES+hst[3][e];}}
        if(good) for(int v:r.vias){double dd=hypot(v/N%N-y,v%N-x)*G; if(dd>1e-6&&dd<.51){good=false;break;}}
        if(good){ float vc=(q.plane?4:q.cls==2?60:25)*(1)+20*pc; 
          if(q.plane){ float nd=d+vc; int e=SZ+base; (void)e; if(1){ // virtual end
              // push a pseudo cell: reuse layer L4 cell flagged 9
              int z=id(1,y,x); if(seen[z]!=sid||nd<dist[z]-1e-4){seen[z]=sid;dist[z]=nd;prv[z]=c;wid[z]=9;H.push({nd,z});} } }
          else for(int L2=0;L2<LN;L2++)if(L2!=l){ if(L2==1&&!q.l4)continue; int e=id(L2,y,x); float nd=d+vc; if(seen[e]!=sid||nd<dist[e]-1e-4){seen[e]=sid;dist[e]=nd;prv[e]=c;wid[e]=3;H.push({nd+h(e),e});} }
        }}
    }
    if(end<0){ ok=false; comps.erase(src); fails++; if(getenv("V"))fprintf(stderr,"open %s comp %d\n",q.name.c_str(),src); for(auto it2=lab.begin();it2!=lab.end();) if(it2->second==src) it2=lab.erase(it2); else ++it2; continue; }
    vector<Seg> p; int c=end; int dst; bool plane=q.plane&&wid[end]==9; dst=plane?PL:lab[end];
    while(c!=-1){ int pc=prv[c]; char w=wid[c]; if(w==9||w==3){p.push_back({c,3}); r.vias.push_back(c%(N*N));}
      else p.push_back({c,w}); c=pc; }
    // start cell width: copy neighbour
    if(p.size()>1&&p.back().w!=3) p.back().w=p[p.size()-2].w==3?0:p[p.size()-2].w;
    for(size_t i=0;i+1<p.size();i++) if(p[i].w==3){ /* via joins layers; the cell below has own copper */ }
    r.paths.push_back(p);
    for(auto&e:lab) if(e.second==src) e.second=dst;
    for(auto&s:p){ if(s.w==3){ for(int L2=0;L2<LN;L2++) lab[id(L2,s.cell/N%N,s.cell%N)]=dst;} else lab[s.cell]=dst; }
    comps.erase(src); comps.insert(dst);
  }
  return ok;
}
int conflicts(int n){int c=0;for(auto&p:R[n].paths)for(auto&s:p){ if(s.w==3){for(int L=0;L<LN;L++) if(occ[3][id(L,s.cell/N%N,s.cell%N)]>1){c++;break;}} else if(occ[(int)s.w==1&&nets[n].cls==3?1:(int)s.w][s.cell]>1)c++;}return c;}
int main(int ac,char**av){
  ifstream f(av[1]); int iters=atoi(av[3]); if(getenv("VR")){VR=MR[3]=atof(getenv("VR"));} if(getenv("GW"))MR[2]=atof(getenv("GW")); if(getenv("FINE"))MR[0]=.075; if(getenv("L4C"))L4C=atof(getenv("L4C")); double limit=atof(av[4]); string t;
  for(int k=0;k<KN;k++){own[k].assign(SZ,-1);occ[k].assign(SZ,0);stamp[k].assign(SZ,0);hst[k].assign(SZ,0);}
  hole.assign(N*N,-1);dist.assign(SZ,0);prv.assign(SZ,-1);seen.assign(SZ,0);wid.assign(SZ,0);
  map<string,int> nid;
  while(f>>t){ if(t=="net"){Net q;int p,l;f>>q.name>>q.cls>>q.clr>>p>>l;q.plane=p;q.l4=l;nid[q.name]=nets.size();nets.push_back(q);}
    else if(t=="item"){Item a;string n;int c;f>>a.kind>>n>>a.lay>>a.x0>>a.y0>>a.x1>>a.y1>>c;a.circ=c; if(a.lay==7)a.lay=15;a.net=nid.count(n)?nid[n]:-3;items.push_back(a);} }
  // -3: foreign nets block everyone
  for(auto&a:items){ double clr=a.net>=0?nets[a.net].clr:.15; if(a.kind=='k')clr=0; blockFixed(a,clr);
    if(a.kind=='v'){ for(int y=max(0,ix(a.y0-.5));y<=min(N-1,ix(a.y1+.5));y++)for(int x=max(0,ix(a.x0-.5));x<=min(N-1,ix(a.x1+.5));x++) if(hypot(co(x)-(a.x0+a.x1)/2,co(y)-(a.y0+a.y1)/2)<.51) hole[y*N+x]=-2; } }
  for(int k=0;k<KN;k++)for(int l=0;l<LN;l++)for(int y=0;y<N;y++)for(int x=0;x<N;x++) if(max(fabs(co(x)),fabs(co(y)))>23.5-.3-MR[k]) own[k][id(l,y,x)]=-2;
  // components
  vector<int> uf(items.size()); iota(uf.begin(),uf.end(),0); function<int(int)> fd=[&](int a){return uf[a]==a?a:uf[a]=fd(uf[a]);};
  for(size_t i=0;i<items.size();i++)for(size_t j=0;j<i;j++){auto&a=items[i],&b=items[j]; if(a.net<0||a.net!=b.net||!(a.lay&b.lay))continue; if(a.x0<b.x1&&b.x0<a.x1&&a.y0<b.y1&&b.y0<a.y1) uf[fd(i)]=fd(j);}
  for(size_t i=0;i<items.size();i++) items[i].comp=fd(i);
  set<pair<int,int>> pl; for(auto&a:items) if(a.net>=0&&nets[a.net].plane&&a.kind=='v') pl.insert({a.net,a.comp});
  for(auto&a:items) if(a.net>=0&&pl.count({a.net,a.comp})) a.comp=-7;
  R.resize(nets.size()); auto T0=chrono::steady_clock::now(); auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-T0).count();};
  vector<int> ord(nets.size()); iota(ord.begin(),ord.end(),0); stable_sort(ord.begin(),ord.end(),[&](int a,int b){auto r=[&](int n){return nets[n].plane?0:nets[n].cls==2?1:2;};return r(a)<r(b);});
  int bestc=1e9; auto save=[&]{ofstream o(av[2]); o<<fixed<<setprecision(4);
    for(size_t n=0;n<nets.size();n++)for(auto&p:R[n].paths){ size_t i=0; 
      auto XY=[&](int c){return array<double,2>{co(c%N),co(c/N%N)};};
      for(auto&s:p) if(s.w==3){auto a=XY(s.cell);o<<"via "<<nets[n].name<<" "<<a[0]<<" "<<a[1]<<"\n";}
      // segments between consecutive cells on one layer, merged when straight and equal width
      while(i+1<p.size()){ int l=p[i].cell/(N*N),l2=p[i+1].cell/(N*N); if(l!=l2||p[i].cell%(N*N)==p[i+1].cell%(N*N)){i++;continue;}
        int d=p[i+1].cell-p[i].cell; int w=min(p[i].w,p[i+1].w); if(p[i].w==3)w=p[i+1].w; if(p[i+1].w==3)w=p[i].w; if(w==3)w=0; size_t j=i+1;
        while(j+1<p.size()&&p[j+1].cell-p[j].cell==d&&p[j].w!=3){int w2=min(p[j].w,p[j+1].w); if(p[j+1].w==3)w2=p[j].w; if(w2!=w)break; j++;}
        auto a=XY(p[i].cell),b=XY(p[j].cell); o<<"seg "<<nets[n].name<<" "<<l<<" "<<2*halfOf(n,w)<<" "<<a[0]<<" "<<a[1]<<" "<<b[0]<<" "<<b[1]<<"\n"; i=j; } } };
  for(int itn=0;itn<iters&&el()<limit;itn++){ fails=0; int done=0; if(itn==2)setenv("V","1",1); if(itn==3)unsetenv("V");
    for(int n:ord){ if(itn&&!conflicts(n)&&itn%15)continue; rip(n); routeNet(n); commit(n); done++; if(el()>limit)break; }
    int c=0,nn=0; for(size_t n=0;n<nets.size();n++){int z=conflicts(n); if(z){nn++;c+=z;
        for(auto&p:R[n].paths)for(auto&s:p){ if(s.w==3){for(int L=0;L<LN;L++){int e=id(L,s.cell/N%N,s.cell%N); if(occ[3][e]>1)for(int k=0;k<KN;k++)hst[k][e]+=.4;}} else if(occ[(int)s.w][s.cell]>1) for(int k=0;k<KN;k++)hst[k][s.cell]+=.4;} }}
    printf("iter %d rerouted %d fails %d conflict nets %d cells %d  %.1f s\n",itn,done,fails,nn,c,el()); fflush(stdout);
    if(c+fails*1000<bestc){bestc=c+fails*1000;save();}
    if(!c)break; PRES=min(PRES*(getenv("GR")?atof(getenv("GR")):1.3),100.); }
  { map<array<int,3>,map<string,int>> cl; for(size_t n=0;n<nets.size();n++)for(auto&p:R[n].paths)for(auto&s:p){int k=s.w,c=s.cell; bool bad=false; if(k==3){for(int L=0;L<LN;L++)if(occ[3][id(L,c/N%N,c%N)]>1)bad=true;}else bad=occ[k][c]>1; if(bad)cl[{k==3?9:c/(N*N),ix(0)?(int)floor(co(c%N)/1.5):0,(int)floor(co(c/N%N)/1.5)}][nets[n].name]++;}
    for(auto&e:cl){printf("at %s x%.1f y%.1f:",e.first[0]==9?"via":e.first[0]==0?"L1":e.first[0]==1?"L4":"L6",e.first[1]*1.5+.75,e.first[2]*1.5+.75);for(auto&m:e.second)printf(" %s%s:%d",m.first.c_str()+(m.first[0]=='/'?9:0),"",m.second);puts("");} }
  setenv("V","1",1); for(size_t n=0;n<nets.size();n++){int z=conflicts(n); if(z)printf("conflict %s %d\n",nets[n].name.c_str(),z);}
}
