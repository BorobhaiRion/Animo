// Inside a blood vessel. Heroes stand still in front so they can be named: one red cell, one white cell, a few germs. The rest of the blood streams past.
float redcell(vec3 p,float r){p/=r;float d=ellipsoid(p,vec3(1.,.36,1.));d=max(d,-(length(p-vec3(0,1.3,0))-1.12));d=max(d,-(length(p+vec3(0,1.3,0))-1.12));return d*r*.8;}
float virusd(vec3 p,float r){float l=length(p);if(l>r*2.2)return l-r*1.6;vec3 n=p/max(l,1e-4);float a=atan(n.z,n.x),b=acos(clamp(n.y,-1.,1.));float s=pow(max(0.,sin(a*4.)*sin(b*5.)),6.)+pow(max(0.,-sin(a*4.)*sin(b*5.)),6.);return (l-r-r*.42*s)*.55;}
float whited(vec3 p,float r){float l=length(p);if(l>r*1.6)return l-r*1.25;return (l-r-r*.13*sin(p.x*9./r*.6+T)*sin(p.y*8./r*.6+1.)*sin(p.z*9./r*.6+T*.7)-r*.1*noise(p*7./r+T*.3))*.7;}
float germd(vec3 p,float r){float a=.5*sin(T*2.);p.xy*=rot(.6);return capsule(p,vec3(-r*.9,0,0),vec3(r*.9,.12*r*a,0),r*.5)*.9;}
vec3 seat(int i){float a=float(i)*2.399,q=.34*sqrt(float(i)+.0);return vec3(q*cos(a)*1.5,q*sin(a)*.95,.35*sin(float(i)*1.7));}
vec3 foeat(int i){vec3 h=vec3(foex,foey,0.)+seat(i)*1.25;return h+.07*vec3(sin(T*1.3+float(i)*2.),cos(T*1.1+float(i)),sin(T+float(i)*3.));}
vec2 m2(vec2 a,vec2 b){return a.x<b.x?a:b;}
vec2 stream(vec3 p){
 float R0=2.7;vec3 q=p;q.z+=flow*3.;vec3 c=vec3(1.08);vec3 id=floor(q/c);vec3 f=q-(id+.5)*c;float n=h3(id+11.);
 float mid=length((id.xy+.5)*c.xy);if(mid>R0-.55||mid<clear)return vec2(.32,1.);
 if(n>red)return vec2(.38,1.);
 f+=.16*(vec3(h3(id+1.),h3(id+2.),h3(id+3.))-.5);float a=h3(id+4.)*6.3+T*(.4+h3(id+7.));f.xy*=rot(a);f.yz*=rot(a*.7+1.);
 return vec2(redcell(f,.37),1.);}
vec2 map(vec3 p){
 float narrow=fat*1.35*exp(-p.z*p.z*.16)*smoothstep(-1.6,1.,-p.y+.5*sin(p.x*2.));
 float w=noise(p*1.7)*.22+noise(p*5.)*.05;vec2 d=vec2((2.95-narrow-w-length(p.xy))*.8,narrow>.16?5.:4.);
 if(wound>.02){float h=length(p-vec3(2.5,.2,0.))-1.15*wound;d.x=max(d.x,-h*.9);if(-h*.9>=d.x-.001)d.y=4.;}
 d=m2(d,stream(p));
 if(redone>.02){vec3 q=p-vec3(redx,redy,.1);q.xy*=rot(.5+.2*sin(T*.8));q.yz*=rot(1.05+.15*sin(T));d=m2(d,vec2(redcell(q,.95*redone),1.5));}
 if(white>.02){d=m2(d,vec2(whited(p-vec3(whitex,whitey,-.1),.95*white),2.));}
 for(int i=0;i<9;i++){float s=clamp(foes-float(i),0.,1.);if(s<.02)break;vec3 q=p-foeat(i);if(length(q)>.8)  {d=m2(d,vec2(length(q)-.55,9.));continue;}q.xy*=rot(T*.4+float(i));d=m2(d,bacteria>.5?vec2(germd(q,.33*s),6.):vec2(virusd(q,.24*s),3.));}
 if(clot>.02){vec3 q=p-vec3(2.15,.2,.0);float e=1e9;for(int i=0;i<7;i++){vec3 o=.62*vec3(.25*sin(float(i)*3.),sin(float(i)*2.4),cos(float(i)*2.4))*step(.5,float(i));e=smin(e,length(q-o*clot)-.42*clot,.12);}e+=.05*sin(q.y*14.)*sin(q.z*14.);d=m2(d,vec2(e*.8,7.));}
 return d;}
vec3 world(vec3 ro,vec3 rd,vec2 u){
 float t=.05,m=0.;vec2 h;for(int i=0;i<110;i++){h=map(ro+rd*t);if(h.x<.002*t){m=h.y;break;}t+=h.x;if(t>26.)break;}
 vec3 deep=mix(vec3(.34,.03,.06),vec3(.75,.18,.16),glow),col=deep;
 if(m>0.&&m<8.5&&t<26.){vec3 p=ro+rd*t;vec3 n=vec3(0);for(int i=0;i<4;i++){vec3 e=.5773*(2.*vec3(((i+3)>>1)&1,(i>>1)&1,i&1)-1.);n+=e*map(p+e*(.0025*t+.001)).x;}vec3 N=normalize(n);
  vec3 L=normalize(vec3(-.45,.75,.65));float d=max(dot(N,L),0.),r=pow(1.-max(dot(N,-rd),0.),2.6),s=pow(max(dot(reflect(-L,N),-rd),0.),28.);vec3 a;
  if(m<1.2||m==1.5)a=mix(vec3(.62,.04,.05),vec3(.93,.1,.08),.5+.5*glow);else if(m<2.5)a=vec3(.93,.9,.98);else if(m<3.5)a=mix(vec3(.24,.62,.16),vec3(.62,.9,.2),smoothstep(.24,.33,length(p-foeat(0))));
  else if(m<4.5)a=mix(vec3(.72,.2,.2),vec3(.9,.42,.36),noise(p*4.));else if(m<5.5)a=mix(vec3(.95,.8,.42),vec3(.86,.62,.25),noise(p*5.));else if(m<6.5)a=vec3(.2,.62,.72);else a=mix(vec3(.96,.75,.5),vec3(.85,.45,.35),noise(p*6.));
  col=a*(.2+.95*d)+a*vec3(1.,.5,.45)*r*.75+vec3(1.,.9,.85)*s*(m>4.&&m<5.6?.12:.42);
  if(m<2.5&&m>1.8)col+=vec3(.5,.42,.9)*(1.-r)*.16*noise(p*3.+2.);
  col=mix(col,deep,1.-exp(-pow(max(t-3.,0.)*.115,1.5)));}
 return pow(col,vec3(.88));}
