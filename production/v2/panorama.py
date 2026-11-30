"""Build one portable spherical panorama viewer. Python 3 with Pillow.

    python panorama.py input.jpg output.html [--yaw 0 --pitch 0 --fov 65]

The JPEG is verified and inserted byte-for-byte. Angles are degrees. Yaw 0,
pitch 0 aim through the centre of the supplied 2:1 equirectangular image.
"""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import tempfile

from PIL import Image


PAGE = r'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark"><link rel="icon" href="data:,">
<title>亚洲一号 · 轴心全景</title>
<style>
*{box-sizing:border-box}html,body,main{width:100%;height:100%;margin:0;overflow:hidden;background:#080b0e;color:#f5f2e9}
body{font:14px/1.5 system-ui,"Microsoft YaHei","PingFang SC",sans-serif}
#view{position:relative;isolation:isolate}#screen{position:absolute;inset:0;outline:0;cursor:grab;touch-action:none;user-select:none;-webkit-user-select:none}
#screen:focus-visible{box-shadow:inset 0 0 0 2px #d4dedc}#screen.grab{cursor:grabbing}
canvas{display:block;width:100%;height:100%;pointer-events:none}
#bar,#help{position:absolute;right:max(18px,env(safe-area-inset-right));background:rgba(13,18,20,.86);border:1px solid rgba(255,255,255,.22);box-shadow:0 2px 12px #0004;border-radius:6px}
#bar{bottom:max(16px,env(safe-area-inset-bottom));display:flex;align-items:center;padding:2px}
button{min-width:40px;min-height:41px;border:0;border-radius:3px;background:transparent;color:inherit;font:inherit;cursor:pointer;padding:0 9px}
button:hover,button:focus-visible,button[aria-expanded="true"]{background:#ffffff23}button:focus-visible{outline:1px solid #e5ece9;outline-offset:-2px}
button:disabled{opacity:.34;cursor:default}button[hidden],#help[hidden]{display:none}
.zoom{font-size:21px;line-height:1}#angle{min-width:37px;text-align:center;font:12px/1.2 ui-monospace,Consolas,monospace;color:#d2dbd6;pointer-events:none}
.sep{height:16px;width:1px;background:#ffffff42;margin:0 4px}
#help{bottom:calc(max(16px,env(safe-area-inset-bottom)) + 56px);width:min(284px,calc(100% - 30px));padding:15px 18px}
#help strong{font-weight:600}#help p{margin:7px 0 0;color:#d9dedb;font-size:13px}
#status{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;background:#101516e6;padding:10px 15px;border-radius:5px;max-width:85vw}
@media(max-width:450px){#bar,#help{right:max(9px,env(safe-area-inset-right))}#bar{bottom:max(9px,env(safe-area-inset-bottom))}button{min-width:41px;padding:0 8px}}
</style></head><body><main id="view" aria-label="亚洲一号轴心全景">
<div id="screen" role="region" tabindex="0" aria-label="可交互全景。方向键转动，正负键缩放，Home 键复位。" aria-describedby="instructions"><canvas></canvas></div>
<div id="status" role="status">正在展开全景…</div>
<section id="help" aria-label="全景操作" hidden><strong>观看操作</strong>
<p id="instructions">拖动环顾，滚轮缩放。触屏上单指拖动，双指捏合或张开。</p>
<p>方向键转动，＋ / － 缩放，Home 复位，F 切换全屏。Esc 关闭此说明。</p></section>
<nav id="bar" aria-label="全景控制">
<button class="zoom" id="out" title="缩小" aria-label="缩小">−</button><output id="angle" aria-label="垂直视角" title="垂直视角"></output>
<button class="zoom" id="in" title="放大" aria-label="放大">＋</button><span class="sep" aria-hidden="true"></span>
<button id="home" title="回到初始视角（Home）">复位</button><button id="full" title="切换全屏（F）">全屏</button>
<button id="how" aria-expanded="false" aria-controls="help">操作</button></nav>
</main><noscript><p style="position:fixed;inset:10% 8%;background:#182025;padding:1em">请启用 JavaScript 后重新打开本文件，以浏览全景。</p></noscript>
<img id="source" alt="" hidden src="data:image/jpeg;base64,@@JPEG@@">
<script>
"use strict";
const initial=@@CAMERA@@;
const by=id=>document.getElementById(id);
const screenBox=by("screen"), source=by("source"), statusBox=by("status");
const pi=Math.PI, rad=pi/180, minFov=25, maxFov=105;
const bound=(value,min,max)=>Math.max(min,Math.min(max,value));
let yaw=initial.yaw*rad,pitch=initial.pitch*rad,fov=initial.fov,renderer,scheduled=false,frameW=1,frameH=1;
let canvas=screenBox.firstElementChild;
function orientation(){
  const y=Math.sin(yaw),c=Math.cos(yaw),p=Math.sin(pitch),q=Math.cos(pitch);
  return [c,0,-y,-y*p,q,-c*p,y*q,p,c*q];
}
function draw(){
  scheduled=false;
  by("angle").textContent=Math.round(fov)+"°";
  by("in").disabled=fov<=minFov+.01;by("out").disabled=fov>=maxFov-.01;
  if(!renderer)return;
  frameW=screenBox.clientWidth;frameH=screenBox.clientHeight;
  if(frameW&&frameH)renderer(frameW,frameH,Math.tan(fov*rad/2),orientation());
}
function refresh(){if(!scheduled){scheduled=true;requestAnimationFrame(draw)}}
function zoom(ratio){fov=bound(2*Math.atan(Math.tan(fov*rad/2)*ratio)/rad,minFov,maxFov);refresh()}
function pan(dx,dy){
  const step=2*Math.tan(fov*rad/2)/Math.max(1,screenBox.clientHeight);
  yaw=(yaw-dx*step)%(pi*2);pitch=bound(pitch+dy*step,-pi/2,pi/2);refresh();
}
function rescale(img,limit){
  if(img.naturalWidth<=limit&&img.naturalHeight<=limit)return img;
  const f=Math.min(limit/img.naturalWidth,limit/img.naturalHeight),c=document.createElement("canvas");
  c.width=Math.max(1,Math.round(img.naturalWidth*f));c.height=Math.max(1,Math.round(img.naturalHeight*f));
  const ctx=c.getContext("2d");ctx.imageSmoothingQuality="high";ctx.drawImage(img,0,0,c.width,c.height);return c;
}
function webGL(){
  const gl=canvas.getContext("webgl",{alpha:false,antialias:false,depth:false,stencil:false,preserveDrawingBuffer:false});
  if(!gl)throw Error("WebGL unavailable");
  const vertex="attribute vec2 xy; varying vec2 point; void main(){point=xy;gl_Position=vec4(xy,0.,1.);}";
  const fragment=`precision highp float; varying vec2 point; uniform sampler2D pano; uniform vec2 scale;
  uniform mat3 axes; uniform float texel; uniform bool tileable;
  void main(){
    vec3 r=normalize(axes*vec3(point*scale,1.));
    float u=fract(.5+atan(r.x,r.z)/6.28318530718),v=.5+asin(clamp(r.y,-1.,1.))/3.14159265359;
    vec3 col=texture2D(pano,vec2(u,v)).rgb;
    if(tileable && (u<.04||u>.96)){
      // A continuous coordinate through the back meridian keeps automatic
      // mip selection from blurring one column of fine city lights.
      col=texture2D(pano,vec2(1.-atan(r.x,-r.z)/6.28318530718,v)).rgb;
    }else if(u<.5*texel||u>1.-.5*texel){
      float f=.5+(u<.5?u:u-1.)/texel;
      col=mix(texture2D(pano,vec2(1.-.5*texel,v)).rgb,texture2D(pano,vec2(.5*texel,v)).rgb,f);
    }
    gl_FragColor=vec4(col,1.);
  }`;
  function shader(type,src){
    const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
    if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh;
  }
  const program=gl.createProgram();
  gl.attachShader(program,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fragment));
  gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const buff=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buff);
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  const v=gl.getAttribLocation(program,"xy");gl.enableVertexAttribArray(v);gl.vertexAttribPointer(v,2,gl.FLOAT,false,0,0);
  const map=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,map);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  const im=rescale(source,gl.getParameter(gl.MAX_TEXTURE_SIZE)),w=im.naturalWidth||im.width,h=im.naturalHeight||im.height;
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
  if(gl.getError()!==gl.NO_ERROR)throw Error("GPU texture upload failed");
  const tileable=(w&(w-1))===0 && (h&(h-1))===0;
  gl.uniform1i(gl.getUniformLocation(program,"tileable"),tileable?1:0);
  if(tileable){
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
    gl.generateMipmap(gl.TEXTURE_2D);
    if(gl.getError()===gl.NO_ERROR)gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  }
  gl.uniform1i(gl.getUniformLocation(program,"pano"),0);gl.uniform1f(gl.getUniformLocation(program,"texel"),1/w);
  const scale=gl.getUniformLocation(program,"scale"),axes=gl.getUniformLocation(program,"axes");
  canvas.addEventListener("webglcontextlost",ev=>{ev.preventDefault();startCPU()},{once:true});
  const maxDim=gl.getParameter(gl.MAX_VIEWPORT_DIMS);
  return (width,height,tan,m)=>{
    const ratio=Math.min(window.devicePixelRatio||1,2,maxDim[0]/width,maxDim[1]/height);
    const w=Math.max(1,Math.round(width*ratio)),h=Math.max(1,Math.round(height*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
    gl.viewport(0,0,w,h);gl.uniform2f(scale,tan*width/height,tan);gl.uniformMatrix3fv(axes,false,m);gl.drawArrays(gl.TRIANGLES,0,3);
  };
}
function canvas2D(){
  const ctx=canvas.getContext("2d",{alpha:false}),map=rescale(source,3072);
  const tex=document.createElement("canvas");tex.width=map.naturalWidth||map.width;tex.height=map.naturalHeight||map.height;
  const tc=tex.getContext("2d",{willReadFrequently:true});tc.drawImage(map,0,0);
  const W=tex.width,H=tex.height,bytes=tc.getImageData(0,0,W,H).data;
  let frame=null;
  return (width,height,tan,m)=>{
    const ratio=Math.min(1,Math.sqrt(285000/(width*height)));
    const w=Math.max(1,Math.round(width*ratio)),h=Math.max(1,Math.round(height*ratio));
    if(!frame||frame.width!==w||frame.height!==h){canvas.width=w;canvas.height=h;frame=ctx.createImageData(w,h)}
    const out=frame.data;
    for(let row=0,i=0;row<h;row++){
      const yy=(1-2*(row+.5)/h)*tan, ax=yy*m[3]+m[6],ay=yy*m[4]+m[7],az=yy*m[5]+m[8];
      for(let col=0;col<w;col++,i+=4){
        const xx=(2*(col+.5)/w-1)*width/height*tan;
        const gx=xx*m[0]+ax,gy=xx*m[1]+ay,gz=xx*m[2]+az;
        const u=(.5+Math.atan2(gx,gz)/(2*pi))*W-.5;
        const v=bound((.5-Math.atan2(gy,Math.sqrt(gx*gx+gz*gz))/pi)*H-.5,0,H-1);
        const x=Math.floor(u),y=Math.floor(v),fx=u-x,fy=v-y;
        const x0=(x+W)%W,x1=(x0+1)%W,y1=Math.min(y+1,H-1);
        const a=(y*W+x0)*4,b=(y*W+x1)*4,c=(y1*W+x0)*4,d=(y1*W+x1)*4;
        for(let k=0;k<3;k++)out[i+k]=(1-fy)*(bytes[a+k]*(1-fx)+bytes[b+k]*fx)+fy*(bytes[c+k]*(1-fx)+bytes[d+k]*fx);
        out[i+3]=255;
      }
    }
    ctx.putImageData(frame,0,0);
  };
}
function startCPU(){
  const replacement=document.createElement("canvas");canvas.replaceWith(replacement);canvas=replacement;
  renderer=canvas2D();statusBox.hidden=true;refresh();
}
function init(){
  if(renderer)return;
  try{renderer=webGL()}catch(e){try{startCPU()}catch(err){statusBox.textContent="此设备无法展开全景。";return}}
  statusBox.hidden=true;screenBox.focus({preventScroll:true});refresh();
}
if(source.complete&&source.naturalWidth)init();else source.addEventListener("load",init,{once:true});
source.addEventListener("error",()=>{statusBox.textContent="全景图片读取失败。"});
const fingers=new Map();let gesture=null,pinch=null;
function metrics(){
  const pts=[...fingers.values()];if(!pts.length)return null;if(pts.length===1)return {x:pts[0].x,y:pts[0].y,n:1};
  const [a,b]=pts;return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y),n:2};
}
function startGesture(){
  gesture=metrics();pinch=gesture&&gesture.n===2?{...gesture,yaw,pitch,fov}:null;
}
screenBox.addEventListener("pointerdown",e=>{
  if(e.pointerType==="mouse"&&e.button!==0)return;
  screenBox.focus({preventScroll:true});screenBox.setPointerCapture(e.pointerId);screenBox.classList.add("grab");
  fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});startGesture();
});
screenBox.addEventListener("pointermove",e=>{
  if(!fingers.has(e.pointerId))return;
  fingers.set(e.pointerId,{x:e.clientX,y:e.clientY});const now=metrics();
  if(gesture&&gesture.n===now.n){
    if(now.n===2&&pinch&&now.d>3&&pinch.d>3){
      // Both contacts report separately. Measuring from their initial midpoint
      // keeps a symmetric pinch centred independent of event arrival order.
      yaw=pinch.yaw;pitch=pinch.pitch;fov=pinch.fov;
      pan(now.x-pinch.x,now.y-pinch.y);zoom(pinch.d/now.d);
    }else pan(now.x-gesture.x,now.y-gesture.y);
  }gesture=now;
});
function release(e){
  if(!fingers.delete(e.pointerId))return;
  startGesture();if(!gesture)screenBox.classList.remove("grab");
}
for(const name of ["pointerup","pointercancel","lostpointercapture"])screenBox.addEventListener(name,release);
screenBox.addEventListener("wheel",e=>{
  e.preventDefault();const pixels=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?screenBox.clientHeight:1);
  zoom(Math.exp(bound(pixels,-800,800)*.0014));
},{passive:false});
function reset(){yaw=initial.yaw*rad;pitch=initial.pitch*rad;fov=initial.fov;refresh()}
function help(open){by("help").hidden=!open;by("how").setAttribute("aria-expanded",String(open))}
const fullscreenSupported=!!(document.documentElement.requestFullscreen||document.documentElement.webkitRequestFullscreen);
by("full").hidden=!fullscreenSupported;
function fullscreen(){
  if(!fullscreenSupported)return;
  const active=document.fullscreenElement||document.webkitFullscreenElement;let promise;
  if(active)promise=(document.exitFullscreen||document.webkitExitFullscreen).call(document);
  else promise=(document.documentElement.requestFullscreen||document.documentElement.webkitRequestFullscreen).call(document.documentElement);
  if(promise&&promise.catch)promise.catch(()=>{by("full").hidden=true});
}
function fullLabel(){by("full").textContent=(document.fullscreenElement||document.webkitFullscreenElement)?"退出全屏":"全屏";refresh()}
for(const evt of ["fullscreenchange","webkitfullscreenchange"])document.addEventListener(evt,fullLabel);
by("in").onclick=()=>zoom(.83);by("out").onclick=()=>zoom(1/.83);by("home").onclick=reset;
by("how").onclick=()=>help(by("help").hidden);by("full").onclick=fullscreen;
document.addEventListener("keydown",e=>{
  if(e.altKey||e.ctrlKey||e.metaKey)return;
  const step=rad*(e.shiftKey?10:3.5)*fov/65;
  switch(e.key){
  case "ArrowRight":yaw+=step;break;case "ArrowLeft":yaw-=step;break;
  case "ArrowUp":pitch=bound(pitch+step,-pi/2,pi/2);break;case "ArrowDown":pitch=bound(pitch-step,-pi/2,pi/2);break;
  case "+":case "=":zoom(.87);break;case "-":case "_":zoom(1/.87);break;
  case "Home":case "0":reset();break;case "f":case "F":fullscreen();break;case "Escape":help(false);return;
  default:return;
  }e.preventDefault();refresh();
});
window.addEventListener("resize",refresh);refresh();
</script></body></html>'''


def build(source: Path, output: Path, yaw=0.0, pitch=0.0, fov=65.0):
    if source.resolve()==output.resolve():
        raise ValueError("Specify a separate HTML output file.")
    if not all(math.isfinite(a) for a in (yaw,pitch,fov)) or not -90<=pitch<=90 or not 25<=fov<=105:
        raise ValueError("Pitch must be -90 to 90 degrees, and vertical FOV 25 to 105 degrees.")
    with Image.open(source) as im:
        if im.format!="JPEG" or im.width!=2*im.height:
            raise ValueError("The source must be a 2:1 equirectangular JPEG.")
        width,height=im.size
        im.verify()
    camera=json.dumps(dict(yaw=yaw%360,pitch=pitch,fov=fov),separators=(",",":"))
    before,after=PAGE.replace("@@CAMERA@@",camera).split("@@JPEG@@")
    output.parent.mkdir(parents=True,exist_ok=True)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent,delete=False) as dest,source.open("rb") as jpg:
            tmp=Path(dest.name)
            dest.write(before.encode("utf-8"))
            while chunk:=jpg.read(3*256*1024):
                dest.write(base64.b64encode(chunk))
            dest.write(after.encode("utf-8"))
        os.replace(tmp,output)
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
    print(f"{output}  |  {width} x {height}  |  {output.stat().st_size:,} bytes")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path);parser.add_argument("output",type=Path)
    parser.add_argument("--yaw",type=float,default=0);parser.add_argument("--pitch",type=float,default=0)
    parser.add_argument("--fov",type=float,default=65)
    args=parser.parse_args()
    build(args.source,args.output,args.yaw,args.pitch,args.fov)
