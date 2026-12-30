// Planets, moons, the Sun and a black hole. B holds the place and the size of each: 0 Sun, 1 Earth, 2 Moon, 3 Mars, 4 Jupiter, 5 Saturn, 6 Venus, 7 Mercury, 8 black hole.
vec2 hit(vec3 ro,vec3 rd,vec4 s){vec3 q=ro-s.xyz;float b=dot(q,rd),k=dot(q,q)-s.w*s.w,d=b*b-k;return d<0.||s.w<.001?vec2(-1):vec2(-b-sqrt(d),-b+sqrt(d));}
vec3 stars(vec3 d){vec3 c=mix(vec3(.012,.018,.05),vec3(.055,.03,.12),.5+.5*d.y);
 float band=exp(-pow(dot(d,normalize(vec3(.3,.8,.35)))*3.2,2.));c+=band*(vec3(.16,.1,.24)*fbm(d*5.)+vec3(.05,.07,.13))*(.4+milky);
 for(int k=0;k<2;k++){vec3 q=d*(70.+70.*float(k)),i=floor(q),f=fract(q)-.5;float n=h3(i);if(n>.955-.03*milky){float b=smoothstep(.34,.0,length(f-.25*(vec3(h3(i+3.),h3(i+5.),h3(i+9.))-.5)));c+=b*mix(vec3(.7,.8,1.),vec3(1.,.85,.65),h3(i+1.))*(.85+.45*sin(T*1.7+n*900.));}}
 return c;}
float shade(vec3 p,vec3 L,int me){float s=1.;for(int i=1;i<8;i++){if(i==me||B[i].w<.001)continue;vec3 q=B[i].xyz-p;float t=dot(q,L);if(t>0.){float d=length(q-L*t);s*=smoothstep(B[i].w*.72,B[i].w*1.12,d);}}return s;}
vec3 surface(int k,vec3 n,vec3 N,vec3 L,vec3 rd,float lit,vec3 p){
 float d=max(dot(N,L),0.)*lit,day=smoothstep(-.06,.22,dot(N,L))*mix(1.,lit,.9),rim=pow(1.-max(dot(N,-rd),0.),3.);vec3 a;
 if(k==1){float land=smoothstep(.5,.535,fbm(n*2.1+3.)),cl=smoothstep(.5,.74,fbm(n*3.3+vec3(T*.03,9.,0.)));
  a=mix(mix(vec3(.02,.12,.38),vec3(.05,.34,.6),fbm3(n*4.)),mix(vec3(.13,.42,.13),vec3(.74,.6,.35),smoothstep(.48,.7,fbm(n*4.7))),land);
  a=mix(a,vec3(.94,.97,1.),smoothstep(.8,.88,abs(n.y)+.1*fbm3(n*6.)));a=mix(a,vec3(1),cl*.82);
  vec3 c=a*(.035+1.2*d);c+=vec3(1.,.72,.32)*land*(1.-cl)*(1.-day)*step(.6,noise(n*44.))*.95*step(abs(n.y),.75);
  c+=vec3(1.,.95,.8)*pow(max(dot(reflect(-L,N),-rd),0.),36.)*(1.-land)*(1.-cl)*.55*lit;return c+vec3(.28,.58,1.)*rim*(.15+day)*.95;}
 if(k==2){float m=fbm(n*3.);a=mix(vec3(.42,.42,.45),vec3(.82,.81,.78),smoothstep(.35,.6,m));
  for(int i=0;i<16;i++){vec3 c=normalize(vec3(h1(float(i))-.5,h1(float(i)+9.)-.5,h1(float(i)+17.)-.5));float r=.07+.17*h1(float(i)+31.),q=length(n-c)/r;a*=1.-.3*smoothstep(1.,.75,q);a+=.22*smoothstep(.16,.0,abs(q-1.));}
  return a*(.03+1.15*d)+vec3(.02)+a*vec3(.2,.055,.03)*(1.-lit);}
 if(k==3){a=mix(vec3(.55,.2,.09),vec3(.9,.5,.26),fbm(n*3.6));a=mix(a,vec3(.35,.13,.08),smoothstep(.55,.72,fbm(n*2.+5.))*.7);a=mix(a,vec3(.97),smoothstep(.9,.95,abs(n.y)+.05*fbm3(n*8.)));return a*(.04+1.15*d)+vec3(.9,.45,.25)*rim*day*.35;}
 if(k==4||k==5){float w=n.y*(k==4?9.:7.)+.55*fbm(vec3(n.xz*2.4,n.y*6.)+vec3(T*.02));a=k==4?mix(vec3(.93,.84,.7),vec3(.68,.4,.24),.5+.5*sin(w*1.6)):mix(vec3(.95,.85,.62),vec3(.8,.64,.4),.5+.5*sin(w*1.7));
  if(k==4){float q=length((n-normalize(vec3(.75,-.33,.6)))*vec3(1.,1.9,1.));a=mix(a,vec3(.75,.24,.13),smoothstep(.3,.18,q));}return a*(.04+1.1*d)+a*rim*day*.3;}
 if(k==6){a=mix(vec3(.93,.77,.46),vec3(.75,.5,.24),fbm(vec3(n.x*2.,n.y*7.,n.z*2.)+T*.02));return a*(.05+1.1*d)+vec3(1.,.85,.5)*rim*day*.5;}
 a=mix(vec3(.45,.4,.36),vec3(.7,.64,.58),fbm(n*6.));return a*(.03+1.1*d);}
vec3 world(vec3 ro,vec3 rd,vec2 u){
 vec3 col,d=rd;float hole=0.;
 if(B[8].w>.001){ // light bends around the hole
  vec3 p=ro;vec3 v=rd;vec3 glow=vec3(0);float r0=B[8].w;
  for(int i=0;i<90;i++){vec3 q=p-B[8].xyz;float r=length(q);if(r<r0*1.02){hole=1.;break;}if(r>r0*24.&&dot(q,v)>0.)break;
   float st=max(.05*r0,.12*(r-r0*.6));v=normalize(v-q/r*st*1.55*r0/(r*r));vec3 pn=p+v*st;vec3 qn=pn-B[8].xyz;
   if(q.y*qn.y<0.){float k=q.y/(q.y-qn.y);vec3 m=mix(q,qn,k);float rr=length(m.xz)/r0;if(rr>2.3&&rr<8.){float a=atan(m.z,m.x)+9./pow(rr,1.5)*.6-T*(4.2/pow(rr,1.5));float x=fbm3(vec3(cos(a)*3.,sin(a)*3.,rr*2.2));float f=smoothstep(2.3,2.9,rr)*smoothstep(8.,4.,rr);
     glow+=mix(vec3(1.,.93,.75),vec3(1.,.38,.1),smoothstep(2.5,6.,rr))*f*(.35+1.3*x)*(1.+.55*sin(atan(m.z,m.x)+1.2));}}
   p=pn;}
  col=hole>0.?vec3(0):stars(v);col+=glow;}
 else col=stars(rd);
 vec3 S=B[0].xyz,Ld=normalize(vec3(lx,ly,lz));
 if(B[0].w>.001){vec3 q=S-ro;float t=dot(q,rd),e=length(q-rd*max(t,0.))/B[0].w;if(t>0.){float w=fbm3(vec3(normalize(q-rd*t).xy*2.5,T*.25));col+=vec3(1.,.55,.16)*(.34+.25*w)*exp(-max(e-1.,0.)*2.4)*(1.+0.*w)+vec3(1.,.62,.25)*.07/(e*e*.25+.05);}}
 float best=1e9;int k=-1;vec2 a;
 for(int i=0;i<8;i++){vec2 q=hit(ro,rd,B[i]);if(q.x>0.&&q.x<best){best=q.x;k=i;a=q;}
  if(i>0&&B[i].w>.001&&(i==1||i==6)){vec3 c=B[i].xyz-ro;float t=dot(c,rd),e=length(c-rd*t)/B[i].w;if(t>0.&&t<best){vec3 L=B[0].w>.001?normalize(S-B[i].xyz):Ld;float day=.25+.75*smoothstep(-.4,.5,dot(normalize(rd*t-c),L));col+=(i==1?vec3(.2,.5,1.):vec3(.9,.7,.3))*exp(-max(e-1.,0.)*11.)*.6*day*step(1.,e);}}}
 if(orbits>.01){float t=-ro.y/rd.y;if(t>0.&&t<best){vec2 m=(ro+rd*t).xz-S.xz;float r=length(m);for(int i=1;i<8;i++){if(i==2||B[i].w<.001||B[0].w<.3)continue;float q=length(B[i].xz-S.xz);col+=vec3(.55,.68,.95)*orbits*.55*smoothstep(.012*t*.35+.012,.0,abs(r-q));}
   if(B[2].w>.001&&B[1].w>.001){float q=length(B[2].xz-B[1].xz);col+=vec3(.7)*orbits*.4*smoothstep(.012*t*.3+.008,.0,abs(length((ro+rd*t).xz-B[1].xz)-q));}}}
 if(k==0){vec3 N=normalize(ro+rd*best-S);vec3 n=N;n.xz*=rot(T*.05);float w=fbm(n*5.+T*.06),z=pow(max(dot(N,-rd),0.),.45);col=mix(vec3(1.,.32,.04),vec3(1.,.86,.38),z*(.55+.75*w));col+=vec3(1.,.9,.6)*smoothstep(.6,.85,w)*.5*z;col=mix(col,vec3(.35,.09,.02),smoothstep(.66,.72,fbm3(n*4.+20.))*.6*z);}
 else if(k>0){vec3 p=ro+rd*best,N=normalize(p-B[k].xyz),L=B[0].w>.001?normalize(S-p):Ld,n=N;
  if(k==1)n.xy*=rot(tilt);n.xz*=rot(k==2?.6+.0*T:T*(k==1?spin:.12)+float(k));
  vec3 c=surface(k,n,N,normalize(L+N*.55*step(.01,orbits)),rd,shade(p,L,k),p);col=mix(col,c,smoothstep(0.,.035*B[k].w,a.y-a.x));}
 if(B[5].w>.001){vec3 n=normalize(vec3(.32,1.,.18));float t=dot(B[5].xyz-ro,n)/dot(rd,n);if(t>0.&&t<best){float r=length(ro+rd*t-B[5].xyz)/B[5].w;if(r>1.25&&r<2.3){float w=.55+.45*sin(r*46.)*noise(vec3(r*30.));w*=1.-smoothstep(.02,.0,abs(r-1.92))*.85;vec3 p=ro+rd*t,L=B[0].w>.001?normalize(S-p):Ld;vec3 q=B[5].xyz-p;float s=dot(q,L);float sh=s>0.?smoothstep(.95,1.05,length(q-L*s)/B[5].w):1.;col=mix(col,vec3(.93,.82,.62)*(.15+.95*sh),clamp(w,0.,1.)*.88*smoothstep(1.25,1.3,r)*smoothstep(2.3,2.24,r));}}}
 if(axis>.01&&B[1].w>.001){vec3 n=vec3(sin(tilt),cos(tilt),0.);vec3 w=ro-B[1].xyz;float b=dot(rd,n),e=dot(rd,w),f=dot(n,w),D=1.-b*b,s=(b*f-e)/D,q=(f-b*e)/D;float g=length(w+rd*s-n*q);if(s>0.&&s<best&&abs(q)<B[1].w*1.5)col=mix(col,vec3(1.,.85,.35),axis*smoothstep(.028,.018,g/B[1].w));}
 return pow(max(col,0.),vec3(.86));}
