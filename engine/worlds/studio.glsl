// A quiet studio for everything that has no world of its own: a wall with soft light, a floor that shines a little, and lights far out of focus.
// Everything moves in circles of LOOP seconds, so the film can start again without anybody seeing it.
const float LOOP=8.;
vec3 tint(float k){return k<.5?vec3(.16,.38,.95):k<1.5?vec3(.05,.62,.66):k<2.5?vec3(.52,.28,.95):k<3.5?vec3(.95,.42,.18):vec3(.2,.68,.32);}
float disc(vec2 p,float r){return smoothstep(r,r*.72,length(p));}
vec3 wall(vec2 p,vec3 c,vec3 d,float a){
 vec3 k=mix(vec3(.012,.018,.045),c*.34,exp(-dot(p*vec2(.52,.75),p*vec2(.52,.75))));                      // the light in the middle
 for(int i=0;i<3;i++){float f=float(i);float x=p.x*1.1-(f-1.)*1.5-.12*sin(a+f*2.);float b=exp(-pow((x+p.y*.42*(f-1.))*(1.9+.5*(1.2-p.y)),2.))*smoothstep(-1.2,1.5,p.y);k+=mix(c,d,f*.5)*b*.24;}  // three beams from above
 for(int i=0;i<16;i++){float f=float(i);vec2 o=vec2((h1(f)-.5)*5.6,(h1(f+30.)-.35)*2.5)+.16*vec2(sin(a+f),cos(a+f*1.7));float r=.09+.26*h1(f+60.);vec2 q=p-o;float ring=disc(q,r)*(.55+.9*smoothstep(r*.55,r*.95,length(q)));
  k+=mix(c,d,h1(f+7.))*ring*(.07+.09*h1(f+9.))*(.75+.25*sin(a*2.+f*5.));}
 return k;}
vec3 world(vec3 ro,vec3 rd,vec2 u){
 float a=6.2831853*T/LOOP;vec3 c=tint(hue),d=tint(second);vec3 k;float line=-.5;
 if(u.y>line)k=wall(vec2(u.x,u.y),c,d,a);
 else{float z=.5/(-u.y+.02);vec2 f=vec2(u.x*z,z);                                                   // the floor
  float rough=.05*(line-u.y+.1);vec2 m=vec2(u.x+rough*(noise(vec3(f*7.,2.))-.5),2.*line-u.y);vec3 r=wall(m,c,d,a)*1.15+wall(m+vec2(.06,.04),c,d,a)*.6;
  k=mix(vec3(.02,.03,.07)+c*.05,r,.9*exp(-(line-u.y)*1.5));
  vec2 g=abs(fract(f*vec2(1.6,2.2))-.5);k+=c*.22*smoothstep(.48,.5,max(g.x,g.y))*exp(-(line-u.y)*2.5);}
 k+=c*.12*exp(-abs(u.y-line)*22.);
 for(int i=0;i<34;i++){float f=float(i);vec2 o=vec2((h1(f+90.)-.5)*3.4,(h1(f+120.)-.5)*2.1)+.07*vec2(sin(a+f*3.),cos(a*(1.+step(.5,h1(f)))+f));float s=.004+.006*h1(f+150.);k+=mix(vec3(1),c,.5)*.5*smoothstep(s,s*.2,length(u-o))*(.35+.35*sin(a*2.+f*2.));}  // dust in the light
 return pow(k,vec3(.86));}
