// The sea, from above, from below, or both at once: the lower half of the picture is under water if the camera is at the surface.
float wav(vec2 p,int n){float s=0.,a=.5,f=.55;vec2 d=vec2(1.,.35);for(int i=0;i<n;i++){float x=dot(normalize(d),p)*f+T*(1.1+.25*float(i));s+=a*exp(1.3*(sin(x+.6*sin(x*.31))-1.))*1.25;f*=1.85;a*=.46;d=vec2(-d.y*1.1+.3,d.x+.15);}return (s-.45)*wave*2.+tide;}
float berg(vec3 p){p-=vec3(bergx,0.,-1.);float s=ice;if(s<.02)return 1e3;p/=s;p.y-=.06;float w=.55*(noise(p*1.3+4.)-.5)+.2*(noise(p*3.4)-.5);
 vec3 a=(p-vec3(0.,.42,0.))*vec3(1.05,.82,1.05);a.xz*=rot(.5);float up=max(max(abs(a.x)*.86+abs(a.y)*.62-1.05,abs(a.z)*.9+a.y*.35-.8),-1.-p.y);
 vec3 b=p+vec3(0.,1.55,0.);b.xz*=rot(.9);float dn=max(length(b*vec3(.62,.62,.7))-1.2,p.y-.1);return (min(up,dn)+w*.5)*.5*s;}
float hull(vec3 p){if(boat<.02)return 1e3;vec3 c=vec3(boatx,wav(vec2(boatx,0.),2)+.02,0.);p-=c;p.xy*=rot(.12*wave*4.*sin(T*1.2)+list);p/=boat;
 float w=.42*(1.-.55*smoothstep(.2,1.5,abs(p.x)));float h=max(max(abs(p.z)-w-.16*p.y,abs(p.x)-1.35-.35*p.y),max(p.y-.34,-p.y-.3-.12*smoothstep(1.2,0.,abs(p.x))));
 float in_=max(max(abs(p.z)-w+.07-.16*p.y,abs(p.x)-1.2-.35*p.y),-p.y+.1);h=max(h,-in_);
 float cab=max(max(abs(p.x+.25)-.42,abs(p.z)-.24),max(p.y-.78,-p.y));return min(h,min(cab,capsule(p,vec3(.45,.2,0.),vec3(.45,1.35,0.),.035)))*.8*boat;}
float whaled(vec3 p){if(whale<.02)return 1e3;p-=vec3(whalex,whaley,.2);p/=whale;float l=length(p);if(l>3.4)return (l-2.8)*whale;p.y-=.16*sin(p.x*1.1-T*1.6)*smoothstep(-.6,2.4,p.x);
 float r=.62*sqrt(max(0.,1.-pow((p.x+.35)/1.75,2.)));float b=ellipsoid(p+vec3(.35,0,0),vec3(1.7,.6,.58));float t=capsule(p,vec3(.8,0,0),vec3(2.15,.1,0),.13);b=smin(b,t,.35);
 vec3 q=p-vec3(2.3,.13,0);q.z=abs(q.z);b=smin(b,ellipsoid(q-vec3(.12,0,.32),vec3(.22,.05,.42)),.1);q=p-vec3(-.7,-.3,0);q.z=abs(q.z);q.yz*=rot(-.5);b=smin(b,ellipsoid(q-vec3(.1,0,.75),vec3(.2,.05,.42)),.1);return b*.75*whale;}
vec2 fishd(vec3 p){if(fish<.02)return vec2(1e3,0.);vec3 q=p;q.x+=T*.9;q.y+=.25*sin(T*.7+p.x*.6);vec3 c=vec3(1.5,.95,1.5);vec3 id=floor(q/c);if(p.y>-.55||p.y<-3.6||h3(id+3.)>fish*.62)return vec2(.35,id.x+id.y*7.);
 vec3 f=q-(id+.5)*c;f+=.24*(vec3(h3(id),h3(id+5.),h3(id+8.))-.5);f.z+=.05*sin(f.x*9.-T*9.+h3(id)*6.);float s=.75+.5*h3(id+13.);f/=s;
 float b=ellipsoid(f,vec3(.3,.15,.07));vec3 t=f-vec3(.36,0,0);b=min(b,max(max(abs(t.x)-.09,abs(t.y)-.05-.9*max(t.x+.05,0.)),abs(t.z)-.015));return vec2(b*.7*s,2.+floor(h3(id+21.)*3.99)/10.);}
float ground(vec2 p){return floorat+.35*noise(vec3(p*.45,1.))+.03*sin(p.x*7.+2.*noise(vec3(p,2.)));}
vec2 reefd(vec3 p){if(reef<.02)return vec2(1e3,0.);vec2 c=vec2(1.35);vec2 id=floor(p.xz/c);vec2 f=p.xz-(id+.5)*c;float n=h3(vec3(id,3.));if(n>.8*reef)return vec2(.5,0.);f+=.3*(vec2(h3(vec3(id,5.)),h3(vec3(id,6.)))-.5);
 vec3 q=vec3(f.x,p.y-ground((id+.5)*c),f.y);float k=floor(h3(vec3(id,9.))*2.99),d;float g=.55+.6*h3(vec3(id,12.));q/=g;
 if(k<.5){q.xz*=rot(1.*sin(q.y*1.4)*0.+h3(vec3(id,2.))*6.);float a=.1*sin(T+id.x);d=capsule(q,vec3(0),vec3(a*.3,.55,0),.085);q.x=abs(q.x-a*.3*q.y);d=smin(d,capsule(q,vec3(0,.35,0),vec3(.32+a*.2,.85,.05),.06),.07);d=smin(d,capsule(q,vec3(.12,.52,0),vec3(.1,1.05,-.12),.05),.06);}
 else if(k<1.5)d=length(q-vec3(0,.12,0))-.38-.035*sin(q.x*26.)*sin(q.y*26.)*sin(q.z*26.);
 else{d=1e9;for(int i=0;i<4;i++){float o=float(i)*1.7;d=min(d,capsule(q,vec3(.16*cos(o),0,.16*sin(o)),vec3(.24*cos(o),.4+.13*float(i),.24*sin(o)),.085));}}
 return vec2(d*.6*g,3.+k*.1+.31*fract(n*37.)*0.+k);}
vec2 map(vec3 p){vec2 d=vec2((p.y-ground(p.xz))*.8,1.);vec2 e=fishd(p);if(e.x<d.x)d=e;e=reefd(p);if(e.x<d.x)d=e;float x=whaled(p);if(x<d.x)d=vec2(x,7.);x=berg(p);if(x<d.x)d=vec2(x,8.);x=hull(p);if(x<d.x)d=vec2(x,9.);if(pole>.02){x=max(length(p.xz-vec2(1.25,.35))-.13,p.y-1.45)*.8;if(x<d.x)d=vec2(x,12.);}return d;}
vec2 march(vec3 ro,vec3 rd,float far){float t=.02;vec2 h;for(int i=0;i<96;i++){h=map(ro+rd*t);if(h.x<.0022*t+.0006)return vec2(t,h.y);t+=h.x;if(t>far)break;}return vec2(-1.);}
vec3 nor(vec3 p,float t){vec3 n=vec3(0);for(int i=0;i<4;i++){vec3 e=.5773*(2.*vec3(((i+3)>>1)&1,(i>>1)&1,i&1)-1.);n+=e*map(p+e*(.0022*t+.0012)).x;}return normalize(n);}
vec3 sky(vec3 d){float y=max(d.y,0.);vec3 c=mix(vec3(.74,.9,.98),vec3(.16,.46,.86),pow(y,.55));c=mix(c,mix(vec3(.36,.4,.46),vec3(.13,.16,.22),y),storm);vec3 S=normalize(vec3(-.55,.42,-.75));c+=vec3(1.,.85,.6)*(pow(max(dot(d,S),0.),400.)*2.+.22*pow(max(dot(d,S),0.),12.))*(1.-storm);float f=fbm(vec3(d.xz/(y+.22)*1.3+T*.02,1.));return mix(c,mix(vec3(1),vec3(.3,.33,.38),storm),smoothstep(.5-.18*storm,.78,f)*.85*smoothstep(.0,.2,y));}
vec3 paintit(vec3 p,vec2 h,vec3 rd,vec3 L,float under){vec3 N=nor(p,h.x);float d=max(dot(N,L),0.),r=pow(1.-max(dot(N,-rd),0.),3.);vec3 a=vec3(.85,.76,.55)*(.85+.3*noise(p*3.));float m=h.y;
 if(m>1.5&&m<2.9){float k=floor((m-2.)*10.+.5);a=k<1.?vec3(1.,.55,.1):k<2.?vec3(1.,.85,.2):k<3.?vec3(.3,.65,1.):vec3(.95,.35,.45);a=mix(a,vec3(1),smoothstep(.55,.2,.5+.5*N.y)*.4);}
 else if(m<6.&&m>2.9){float k=floor(m-2.9+.0);float n=h3(vec3(floor(p.xz/1.35),30.));a=n<.25?vec3(.98,.35,.45):n<.5?vec3(1.,.6,.2):n<.75?vec3(.65,.35,.85):vec3(.95,.8,.3);a=mix(a,vec3(.95,.95,.92),bleach);}
 else if(m>6.5&&m<7.5){vec3 q=p-vec3(whalex,whaley,.2);a=mix(vec3(.8,.86,.9),vec3(.16,.27,.42),smoothstep(-.35,.05,N.y+.25));float e=length(vec2(q.x/whale+1.55,q.y/whale-.02));a=mix(a,vec3(.02),smoothstep(.075,.055,e));}
 else if(m>7.5&&m<8.5)a=mix(vec3(.62,.85,.95),vec3(.95,.98,1.),smoothstep(-.4,.9,N.y+.5*noise(p*2.)));
 else if(m>11.)a=mix(vec3(.93),vec3(.86,.12,.1),step(.5,fract(p.y*1.6)));else if(m>8.5)a=(p.y-wav(vec2(boatx,0.),2))>.38*boat?vec3(.95,.94,.9):mix(vec3(.72,.14,.12),vec3(.93,.93,.95),smoothstep(.1,.16,(p.y-wav(vec2(boatx,0.),2))/boat));
 float ca=under>.5?pow(.5+.5*noise(vec3(p.xz*2.2+vec2(T*.35,-T*.2),T*.5)),3.)*2.1:1.;return a*(.3+.85*d*ca)+a*r*.4;}
vec3 deepc(vec3 ro,vec3 rd){vec3 near=mix(vec3(.05,.55,.68),vec3(.02,.24,.46),clamp(max(tide-ro.y,0.)*.17,0.,1.));vec3 w=mix(near,vec3(.002,.018,.05),clamp(dark+.3*clamp(-rd.y,0.,1.)*(1.-dark),0.,1.));return w+(1.-dark)*vec3(.35,.62,.6)*pow(max(rd.y,0.),2.)*.9;}
vec3 world(vec3 ro,vec3 rd,vec2 u){
 vec3 L=normalize(vec3(-.55,.6,.45)),eye=ro,view=rd;vec3 s=ro+rd*1.1;float lift=wav(ro.xz+rd.xz*1.1,2);
 bool under=s.y<lift,through=false;float edge=smoothstep(.05,.0,abs(s.y-lift)),far=24.,wt=-1.;vec3 c=vec3(0),W=vec3(0);vec2 h=vec2(-1.);
 // First above the water, and then, if the way goes on below it, once more. In a loop, so the graphics chip gets the long part only once.
 for(int pass=0;pass<2;pass++){
  if(!under){float t=.05;wt=-1.;for(int i=0;i<80;i++){vec3 p=ro+rd*t;float d=p.y-wav(p.xz,2);if(d<.003*t){wt=t;break;}t+=max(d*.55,.01);if(t>60.)break;}if(wt<0.&&rd.y<-.0005)wt=min((tide-ro.y)/rd.y,400.);far=wt>0.?wt:60.;}
  h=march(ro,rd,far);
  if(under||h.x>0.||wt<0.)break;
  W=ro+rd*wt;rd=refract(rd,vec3(0,1,0),.75);ro=W-vec3(0,.03,0);under=true;through=true;far=8.;}
 if(h.x>0.)c=paintit(ro+rd*h.x,h,rd,under?normalize(vec3(-.3,.9,.35)):L,under?1.:0.);
 if(under){vec3 w=deepc(ro,rd);float t=h.x>0.?h.x:far;if(h.x>0.)c*=mix(vec3(.62,.92,1.),vec3(.03,.07,.12),dark);else c=w;c=mix(c,w,1.-exp(-t*mix(.085,.2,dark)));
  if(!through){vec2 q=ro.xz+rd.xz*2.5/(abs(rd.y)+.35);c+=pow(fbm3(vec3(q*1.4+rd.x*2.,T*.22)),3.)*2.2*smoothstep(-.7,.6,rd.y)*(1.-dark)*vec3(.2,.4,.4);
   if(dark>.4)for(int i=0;i<12;i++){float k=float(i);vec3 o=vec3(6.*(h1(k)-.5)+.4*sin(T*.3+k),ty+1.6-3.2*h1(k+3.),-2.+3.*h1(k+7.))-ro;float b=dot(o,rd),e=length(o-rd*b);c+=(h1(k+9.)>.5?vec3(.2,.95,.9):vec3(.55,.45,1.))*.004/(e*e+.0012)*(.55+.45*sin(T*2.+k*3.))*dark*step(b,t);}
   float up=rd.y>0.?(tide-ro.y)/rd.y:-1.;if(up>0.&&(h.x<0.||up<h.x)){vec3 p=ro+rd*up;c=mix(c,mix(vec3(.3,.8,.88),vec3(.92,1.,1.),smoothstep(.45,.85,noise(vec3(p.xz*2.,T*.8))+.25*rd.y)),exp(-up*.13)*(1.-dark));}
   c+=edge*vec3(.5,.65,.65)*(1.-dark);}}
 else{c=h.x>0.?c*mix(vec3(1.08),vec3(.6,.65,.72),storm):sky(rd);}
 if(through){float e=.01+.004*wt,a=wav(W.xz,5);vec3 N=normalize(vec3(a-wav(W.xz+vec2(e,0),5),e,a-wav(W.xz+vec2(0,e),5)));float F=.03+.97*pow(1.-max(dot(N,-view),0.),5.);vec3 f=reflect(view,N);f.y=abs(f.y);
  vec3 base=mix(vec3(.02,.3,.45),vec3(.05,.12,.17),storm);c=mix(base,c,h.x>0.?exp(-h.x*.3):.2);c=mix(c+vec3(.05,.3,.3)*max(a-tide,0.)*.9*(1.-storm),sky(f),F);
  c+=vec3(1.,.9,.7)*pow(max(dot(f,normalize(vec3(-.55,.42,-.75))),0.),180.)*(1.-storm)*1.3+smoothstep(.55,.95,(a-tide)/max(wave,.02)+.5*noise(W*3.))*.5*smoothstep(.12,.4,wave);c=mix(c,mix(vec3(.7,.86,.96),vec3(.34,.38,.44),storm),1.-exp(-wt*.02));}
 return pow(max(c,0.),vec3(.92));}
