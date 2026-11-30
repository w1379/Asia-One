export const vertex = `
attribute float surfaceId;
varying vec3 world;
flat varying int surface;
void main(){
  world=(modelMatrix*vec4(position,1.)).xyz;
  surface=int(surfaceId+.5);
  gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
}`;

export const skyFunctions = `
const float PI=3.14159265359;
vec2 pano(vec3 dir){
  vec3 n=normalize(dir);
  return vec2(.5+atan(n.x,-n.z)/(2.*PI), .5+asin(clamp(n.y,-1.,1.))/PI);
}`;

export const fragment = `
precision highp float;
varying vec3 world;
flat varying int surface;
uniform sampler2D palette, stone, sky;
uniform highp sampler3D localLight;
uniform sampler2D pavingLight;
uniform vec4 pavingGrid;
uniform vec3 lightOrigin, lightSpacing, lightSize;
uniform sampler2D image0,image1,image2,range0,range1,range2;
uniform sampler2D riverMirror;
uniform mat4 mirrorVP;
uniform float reflectedPass;
uniform vec3 eye0,eye1,eye2;
uniform float time,cutoff,photoStrength;
${skyFunctions}
void projectPhoto(sampler2D photo,sampler2D ranges,vec3 eye,vec3 normal,vec3 view,
    float code,inout vec3 sum,inout float total){
  vec3 ray=world-eye;
  float d=max(.02,length(ray));
  vec3 direction=ray/d;
  vec2 uv=pano(direction);
  vec3 certificate=texture2D(ranges,uv).rgb;
  if(abs(certificate.b-code)>.001)return;
  float facing=dot(-direction,normal);
  if(facing<.28)return;
  float depth=exp2(dot(certificate.rg,vec2(65280.,255.))/4095.)-1.;
  float tolerance=clamp(.07+.003*d,.09,.65);
  float error=abs(depth-d);
  float visible=1.-smoothstep(.38*tolerance,tolerance,error);
  float cosine=dot(view,direction);
  float alignment=max(0.,cosine*.5+.5);
  float weight=visible*alignment*mix(.19,1.,smoothstep(.012,.30,facing));
  float viewerDistance=distance(cameraPosition,eye);
  weight*=smoothstep(0.,18.,cutoff-viewerDistance);
  weight*=36./(6.+viewerDistance*.18+d*.07);
  weight*=1.+8./(1.+viewerDistance*.18);
  if(weight>.0001){sum+=weight*texture2D(photo,uv).rgb;total+=weight;}
}
void main(){
  if(reflectedPass>.5 && world.y < world.z*world.z/7990.-4.56)discard;
  vec4 a=texelFetch(palette,ivec2(surface,0),0);
  vec4 b=texelFetch(palette,ivec2(surface,1),0);
  float kind=floor(b.r*255.+.5);
  vec3 base=a.rgb*a.rgb;
  vec3 n=normalize(cross(dFdx(world),dFdy(world)));
  vec3 view=normalize(world-cameraPosition);
  if(dot(n,view)>0.) n=-n;
  vec3 q=world+n*.56;
  vec3 local=vec3(q.x,q.z,q.y-q.z*q.z/7990.);
  vec3 uvw=((local-lightOrigin)/lightSpacing+.5)/lightSize;
  vec4 illum=texture(localLight,uvw);
  illum=mix(illum,vec4(.88,.90,0.,0.),smoothstep(.92,1.14,uvw.z));
  vec2 pavementUV=(world.xz-pavingGrid.xy)/pavingGrid.zw;
  if(b.b>.9 && n.y>.75 && local.z<5.5 && all(greaterThan(pavementUV,vec2(0.))) &&
      all(lessThan(pavementUV,vec2(1.))))illum=texture2D(pavingLight,pavementUV);
  float diffuse=(.023+.19*pow(illum.r,1.35))*(.65+.40*max(n.y,0.))+
      .25*illum.g*max(0.,dot(n,normalize(vec3(-.60,.74,-.30))));
  if(kind==6.)diffuse*=.25;
  vec2 bulb=1.8*illum.ba*illum.ba;
  vec3 practical=vec3(bulb.x,mix(bulb.y,bulb.x,.55),bulb.y);
  if(b.b>.9 && n.y>.75)practical*=2.35;
  vec3 linearRGB=base*(diffuse*vec3(.97,.97,1.08)+practical)+base*a.a*1.60;
  vec3 fallback=pow(max(linearRGB,vec3(0.)),vec3(.4545))*vec3(.80,.77,.835);
  if(kind==3. || kind==4.){
    vec2 pos=abs(n.y)>.55?world.xz:(abs(n.z)>.55?world.xy:world.zy);
    vec3 grain=texture2D(stone,pos*.43).rgb;
    fallback*=.78+.56*grain;
    if(kind==3.){
      vec2 tile=pos/vec2(1.04,.53); tile.x+=.5*mod(floor(tile.y),2.);
      vec2 dist=min(fract(tile),1.-fract(tile));
      vec2 aa=max(fwidth(tile),vec2(.0005));
      float seam=min(smoothstep(.003-aa.x,.009+aa.x,dist.x),smoothstep(.006-aa.y,.014+aa.y,dist.y));
      fallback*=mix(.76,1.,seam);
    }
  }
  if(kind==1.){
    vec4 reflected=mirrorVP*vec4(world,1.);
    vec2 screen=reflected.xy/reflected.w*.5+.5;
    vec2 wave=vec2(sin(world.x*1.73+world.z*.97+time*.57)+.36*sin(world.z*3.73-time*.8),
                   sin(world.x*.61-world.z*2.29+time*.44)+.26*sin(world.x*5.3+time*.69));
    vec2 uv=clamp(screen+wave*vec2(.00085,.0019),vec2(.002),vec2(.998));
    vec2 blur=vec2(.0007,.0015);
    vec3 reflection=(texture2D(riverMirror,uv).rgb*2.+texture2D(riverMirror,uv+blur).rgb+
                    texture2D(riverMirror,uv-blur).rgb)*.25;
    float fres=.25+.63*pow(1.-abs(dot(n,-view)),2.4);
    gl_FragColor=vec4(mix(vec3(.035,.065,.067),reflection*.66,fres),1.);
    return;
  }
  if(kind==2.){
    float fres=pow(1.-abs(dot(n,-view)),3.5);
    vec3 refl=texture2D(sky,pano(reflect(view,n))).rgb;
    gl_FragColor=vec4(mix(vec3(.024,.041,.050),refl*.70,.72),.25+.44*fres);
    return;
  }
  if(b.a>.01){
    float fres=pow(1.-abs(dot(n,-view)),3.);
    vec3 reflected=texture2D(sky,pano(reflect(view,n))).rgb;
    fallback+=reflected*(.08+.27*fres)*b.a;
  }
  if(b.b>.01){
    vec2 pos=abs(n.y)>.64?world.xz:(abs(n.z)>.6?world.xy:world.zy);
    fallback*=.90+.30*texture2D(stone,pos*.76).g;
  }
  // Only opaque, fairly upright masonry can receive fine photographic detail.
  // Roads, decks, cars, bridge steel, glass and water are shaded independently.
  if(b.g<.001 || abs(n.y)>.62 || photoStrength<.5 ||
       (abs(world.x-40.)<12. && world.z< -11. && world.z> -340.)){
    gl_FragColor=vec4(fallback,1.);
    return;
  }
  vec3 sum=vec3(0.);float weight=0.;
  projectPhoto(image0,range0,eye0,n,view,b.g,sum,weight);
  projectPhoto(image1,range1,eye1,n,view,b.g,sum,weight);
  projectPhoto(image2,range2,eye2,n,view,b.g,sum,weight);
  float coverage=.55*smoothstep(.12,1.2,weight);
  vec3 localDetail=clamp(sum/max(weight,.00001),fallback*.53,fallback*1.55+.065);
  gl_FragColor=vec4(mix(fallback,localDetail,coverage),1.);
}`;
