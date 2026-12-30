// The camera, and darker edges above and below, so white words can always be read.
void main(){
 float s=min(R.x/1.55,R.y);vec2 u=(2.*gl_FragCoord.xy-R)/s;u.y-=.03;
 vec3 aim=vec3(tx,ty,tz),ro=aim+dist*vec3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch));
 vec3 f=normalize(aim-ro),r=normalize(cross(f,vec3(0,1,0))),up=cross(r,f);
 vec3 rd=normalize(f*lens+u.x*r+u.y*up);
 vec3 c=world(ro,rd,u);
 float y=gl_FragCoord.y/R.y;
 c*=1.-.62*smoothstep(.27,.06,y);c*=1.-.5*smoothstep(.8,.97,y);
 c=mix(c,vec3(dot(c,vec3(.3,.6,.1))),-.12);                      // a little more colour
 c=clamp(c,0.,1.);c+=(h3(vec3(gl_FragCoord.xy,3.))-.5)/160.;      // no stripes in the sky
 pixel=vec4(c,1.);
}
