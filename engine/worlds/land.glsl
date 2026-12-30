// Land and weather: hills or mountains, a volcano, a river, one large cloud, rain, snow, lightning, wind, day and night.
float hgt(vec2 p,int n){float s=0.,a=.5;vec2 q=p*.32+3.;float b=0.;for(int i=0;i<n;i++){float v=noise(vec3(q,.5));s+=a*(mix(v,1.-abs(2.*v-1.),mountains*.75));q=mat2(1.6,1.2,-1.2,1.6)*q;a*=.46;}
 float far=smoothstep(1.,9.,-p.y+1.5);float h=(s-.42)*(2.1+7.*mountains*far)-.45+far*(.25+2.*mountains);
 if(volcano>.02){vec2 v=p-vec2(volx,-4.2);float r=length(v);float c=3.9*exp(-r*.62)-smoothstep(.62,.1,r)*1.25;c+=.16*(noise(vec3(atan(v.y,v.x)*6.,r*1.5,2.))-.5)*smoothstep(.3,1.,r);h=mix(h,max(h*.5-.2,c-.75),volcano);}
 if(river>.02){float x=p.x-1.1*sin(p.y*.55+.6)-.25;float w=.55+.05*p.y;h=mix(h,-1.05,river*exp(-pow(x/max(w,.24),2.)*.9));}
 if(quake>.3){float z=p.y+2.;float j=.22*sin(z*3.1)+.12*sin(z*7.3+1.)+.3;h-=quake*1.4*smoothstep(.2,.02,abs(p.x-j)/(1.+.2*z));}
 return h;}
float sunh(){return sin(sun);}
vec3 Sdir(){return normalize(vec3(-.46,sin(sun),-.75*cos(sun)-.02));}
float cloudd(vec3 p){vec3 q=p-vec3(cloudx,2.55,-2.2);q.x-=.12*sin(T*.3);float d=1e3;for(int i=0;i<7;i++){float k=float(i);vec3 o=vec3((k-3.)*.52,.24*sin(k*2.1)+.22*(1.-abs(k-3.)/3.),.25*sin(k*4.));d=smin(d,length(q-o*cloud)-(.42+.2*h1(k+2.))*cloud,.22);}d=max(d,-(q.y+.32*cloud));return d+.14*(fbm3(q*2.3+vec3(T*.06,0,0))-.5);}
vec3 skyc(vec3 d,float seen){float y=max(d.y,0.),h=sunh();float day=smoothstep(-.12,.25,h),dusk=smoothstep(.24,.05,abs(h-.03));vec3 S=Sdir();
 vec3 c=mix(mix(vec3(.02,.03,.09),vec3(.04,.05,.16),1.-y),mix(vec3(.72,.89,.98),vec3(.13,.43,.86),pow(y,.6)),day);c=mix(c,mix(vec3(1.,.5,.2),vec3(.35,.2,.45),pow(y,.5)),dusk*.85);
 c=mix(c,mix(vec3(.52,.57,.63),vec3(.3,.35,.42),y)*(.15+.85*day),grey);
 float s=max(dot(d,S),0.);c+=(vec3(1.,.9,.65)*smoothstep(.9985,.9992,s)*1.6*smoothstep(.5,.2,grey)+vec3(1.,.75,.4)*.35*pow(s,14.))*(1.-grey)*smoothstep(-.15,.0,h)*seen;
 if(day<.8&&seen>.5){vec3 q=d*85.;vec3 i=floor(q);float n=h3(i);c+=step(.972,n)*smoothstep(.35,.05,length(fract(q)-.5))*(1.-day)*(1.-grey)*(.6+.4*sin(T*2.+n*700.));vec3 M=normalize(vec3(.42,.3,-.85));float m=dot(d,M);c+=max(0.,1.-2.6*day)*(1.-grey)*(vec3(.95,.94,.85)*smoothstep(.9975,.998,m)*(.8+.3*noise(d*60.))+vec3(.4,.45,.6)*pow(max(m,0.),60.)*.4);}
 float f=fbm(vec3(d.xz/(y+.25)*1.1+vec2(T*.015+.12*blown,0.),3.));vec3 cl=mix(vec3(1.),vec3(.4,.43,.48),grey)*(.12+.88*max(day,dusk*.7));c=mix(c,cl,smoothstep(.62-.32*cover,.86-.22*cover,f)*.9*smoothstep(.0,.16,y)*smoothstep(.0,.1,cover));
 if(bow>.01&&seen>.5){float a=acos(clamp(dot(d,normalize(vec3(.05,-.42,-1.))),-1.,1.));float x=(a-.80)/.085;if(x>0.&&x<1.){vec3 r=clamp(abs(fract(vec3(.78*(1.-x))+vec3(0.,2./3.,1./3.))*6.-3.)-1.,0.,1.);c=mix(c,r,bow*.62*smoothstep(0.,.18,x)*smoothstep(1.,.82,x));}}
 return c;}
vec3 world(vec3 ro,vec3 rd,vec2 u){
 if(quake>.01){ro.xy+=quake*.05*vec2(sin(T*47.),sin(T*39.+1.));}
 ro.y=max(ro.y,hgt(ro.xz,4)+.45);vec3 S=Sdir();float h=sunh(),day=smoothstep(-.12,.25,h);
 vec3 L=h>-.05?normalize(S+vec3(0,.12,.55)):normalize(vec3(.5,.62,.2));vec3 lc=mix(vec3(.42,.5,.78),mix(vec3(1.,.55,.3),vec3(1.08,1.02,.9),smoothstep(.05,.45,h)),day)*(1.-.45*grey);vec3 am=mix(vec3(.13,.17,.3),vec3(.42,.5,.6),day);
 float blink=flash>.01?flash*step(.8,noise(vec3(floor(T*11.),2.,3.))+.32*step(.86,fract(T*.43))):0.;
 float t=.2,hit=-1.;for(int i=0;i<120;i++){vec3 p=ro+rd*t;float d=p.y-hgt(p.xz,4);if(d<.0025*t){hit=t;break;}t+=max(d*.48,.012*t*.4);if(t>34.||p.y>6.5&&rd.y>0.)break;}
 vec3 c=skyc(rd,1.);vec3 fog=skyc(normalize(vec3(rd.x,.035,rd.z)),0.);
 if(hit>0.){vec3 p=ro+rd*hit;float e=.004*hit+.01;float a=hgt(p.xz,6);vec3 N=normalize(vec3(a-hgt(p.xz+vec2(e,0),6),e,a-hgt(p.xz+vec2(0,e),6)));float st=1.-N.y;
  float n=fbm3(p*2.5);vec3 g=mix(mix(vec3(.17,.42,.11),vec3(.42,.6,.18),n),mix(vec3(.88,.66,.36),vec3(.95,.78,.5),n),sand);g=mix(g,vec3(.07,.27,.1)*(.6+.9*noise(p*13.)),trees*smoothstep(.36,.6,n+.2)*(1.-sand));
  g=mix(g,mix(vec3(.36,.32,.3),vec3(.52,.47,.43),n),smoothstep(.16,.42,st)*(1.-.75*sand));
  if(volcano>.02){float r=length(p.xz-vec2(volx,-4.2));g=mix(g,vec3(.25,.19,.18)*(.7+.6*n),smoothstep(3.6,1.4,r)*volcano);if(lava>.01){float an=atan(p.z+4.2,p.x-volx);float str=smoothstep(.56,.72,noise(vec3(an*3.2,r*.9-T*.12,4.))+.32*smoothstep(1.4,.2,r));float hot=str*smoothstep(3.3,.4,r)*lava;g=mix(g,vec3(.06,.03,.03),hot*.5);c=vec3(0);am+=vec3(1.6,.42,.06)*hot*3.*(.75+.35*noise(vec3(p.xz*5.,T)));}}
  g=mix(g,vec3(.94,.97,1.),clamp(smoothstep(1.35,2.1,p.y+.6*n)*mountains+snowy*smoothstep(.62,.25,st),0.,1.));
  float sh=1.;float q=.1;for(int i=0;i<14;i++){vec3 k=p+L*q;float d=k.y-hgt(k.xz,3);sh=min(sh,.5+6.*d/q);q+=.22+.1*float(i)*.3;if(sh<0.)break;}sh=clamp(sh,0.,1.);
  if(cloud>.05){vec2 w=p.xz-vec2(cloudx,-2.2);sh*=1.-.5*cloud*exp(-dot(w,w)*.35);}
  c=g*(lc*max(dot(N,L),0.)*(.25+.75*sh)*1.15+am*(.55+.45*N.y)+blink*.6);
  float wl=-.72;if(river>.02&&p.y<wl+.0){float tt=(wl-ro.y)/rd.y;vec3 w=ro+rd*tt;vec3 W=normalize(vec3(.06*(noise(vec3(w.xz*7.,T*1.3))-.5),1.,.06*(noise(vec3(w.xz*7.+4.,T*1.3))-.5)+.03*sin(w.z*9.-T*3.)));float F=.06+.94*pow(1.-max(dot(W,-rd),0.),4.);c=mix(mix(vec3(.05,.3,.42),c,.25)*(.35+.8*day),skyc(reflect(rd,W),0.),F*.85);hit=tt;}
  c=mix(c,fog,1.-exp(-pow(hit*.045,1.6)));}
 else hit=40.;
 if(cloud>.05){float k=2.;vec3 s=vec3(0);float a=0.;float b=dot(vec3(cloudx,2.6,-2.2)-ro,rd);k=max(b-2.6*cloud,.3);for(int i=0;i<36;i++){vec3 p=ro+rd*k;if(k>hit||k>b+2.8*cloud)break;float d=cloudd(p);if(d<.0){float dn=clamp(-d*2.6,0.,1.)*.42;float li=clamp(.5+(cloudd(p+L*.32)-d)*1.7,0.,1.);vec3 cc=mix(vec3(.45,.5,.6),vec3(1.,.99,.96),li)*mix(1.,.42,heavy)*(.2+.8*max(day,.15))+blink*vec3(.7,.7,1.);s+=cc*dn*(1.-a);a+=dn*(1.-a);if(a>.97)break;}k+=max(.09*cloud+.03,d*.6);}c=mix(c,s/max(a,.001),a);}
 if(smoke>.01){vec3 v=vec3(volx,hgt(vec2(volx+.0,-4.2),4)+.35,-4.2);vec3 o=v-ro;float b=dot(o,rd);vec3 q=ro+rd*b-v;float y=q.y;float w=.28+.42*max(y,0.);float x=q.x-.22*y*y*.35-.15*sin(y*1.7-T);if(y>-.25&&b<hit+2.5){float n=fbm(vec3(x*1.5/w,y*1.25-T*1.05,T*.12));float d=smoothstep(1.1,.15,abs(x)/w+.75*(1.-n)-.18)*smoothstep(-.25,.1,y)*smoothstep(5.4,2.6,y);vec3 k=mix(vec3(.3,.27,.28),vec3(.62,.58,.57),n)*(.3+.7*day)+vec3(1.,.36,.06)*lava*exp(-max(y,0.)*1.5)*1.5;c=mix(c,k,d*smoke);
   if(lava>.3){for(int i=0;i<26;i++){float z=float(i),ph=fract(T*.55+h1(z)),vx=(h1(z+5.)-.5)*2.1;vec2 pp=vec2(vx*ph,(2.1+1.5*h1(z+8.))*ph-2.7*ph*ph-.1);c+=vec3(1.,.5,.1)*lava*.0016/(dot(q.xy-pp,q.xy-pp)+.0007)*(1.-ph)*.8;}c+=vec3(1.,.35,.05)*lava*.12/(dot(q.xy,q.xy)*1.6+.16);}}}
 if(blink>.01){float yb=u.y;float x0=.62*cloudx/3.2;float x=u.x-x0-.12*(noise(vec3(yb*5.,floor(T*11.),0.))-.5)*2.-.05*(noise(vec3(yb*17.,floor(T*11.),4.))-.5)*2.;float on=smoothstep(.52,.44,yb)*smoothstep(-.42,-.36,yb);c+=blink*on*(vec3(1.)*.0009/(x*x+.00025)+vec3(.5,.55,1.)*.012/(abs(x)+.06));c+=blink*.13*vec3(.7,.75,1.);}
 if(rain>.01){for(int i=0;i<3;i++){float z=1.+float(i)*.8;vec2 q=vec2(u.x*(9.+6.*z)+u.y*(1.2+5.*wind)*z,u.y*1.5*z+T*(4.6-.6*z));vec2 id=floor(vec2(q.x,q.y));float n=h3(vec3(id,z));vec2 f=fract(q)-vec2(.5,.5);float under=cloudonly>.5?smoothstep(.95,.6,abs(u.x-.62*cloudx/3.2)*1.25)*smoothstep(.5,.35,u.y):1.;c+=step(1.-.4*rain,n)*smoothstep(.09,.0,abs(f.x))*smoothstep(.5,.1,abs(f.y))*vec3(.6,.75,.95)*.42/z*under;}}
 if(snowing>.01){for(int i=0;i<5;i++){float z=1.+float(i)*.7;vec2 q=u*3.2*z+vec2(.35*sin(T*.6+z*3.)-blown*2.,T*.75);vec2 id=floor(q);float n=h3(vec3(id,z+7.));vec2 f=fract(q)-.5-.3*vec2(sin(n*40.),cos(n*70.));c=mix(c,vec3(1),step(1.-.6*snowing,n)*smoothstep(.11,.05,length(f))*.9);}}
 if(wind>.15){for(int i=0;i<4;i++){float k=float(i);float y=.42-.24*k+.05*sin(u.x*2.4+T*.9+k*2.);float x=fract(u.x*.22-T*.38+h1(k)*3.);c+=wind*.32*smoothstep(.011,.0,abs(u.y-y))*smoothstep(0.,.25,x)*smoothstep(.62,.3,x);}}
 return pow(max(c,0.),vec3(.92));}
