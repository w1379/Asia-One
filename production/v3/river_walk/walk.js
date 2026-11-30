import * as T from '/vendor/three.module.js';
import {vertex,fragment,skyFunctions} from './shading.js';

const $=id=>document.getElementById(id);
const json=async name=>(await fetchOK('/assets/'+name)).json();
const data=async name=>(await fetchOK('/assets/'+name)).arrayBuffer();
async function fetchOK(url){
  const res=await fetch(url);
  if(!res.ok)throw Error(url+' · '+res.status);
  return res;
}
const places=[
  ['embankment','滨水步道',[30,11,-53]],['north','北岸望南埠',[-16,44,-10]],
  ['bridge','鹭汀桥',[28,12,-295]],['arcade','北岸商街',[37,23,-245]],
  ['market','市集里',[40,11,98]],['hall','交易大厅',[-2,4,84]],
  ['junction','桥港路口',[148,31,115]],['park','南岸公园',[-41,35,34]],
];

function terrain(meta,buffer){
  const grid=new Int16Array(buffer), size=meta.w*meta.h;
  function floor(x,z,current){
    const ix=Math.round((x-meta.x)/meta.step), iz=Math.round((z-meta.z)/meta.step);
    if(ix<0||iz<0||ix>=meta.w||iz>=meta.h)return NaN;
    const index=ix+iz*meta.w, a=grid[index], b=grid[size+index];
    const h=(b!==-32768&&(a===-32768||Math.abs(current-b/100)<Math.abs(current-a/100)))?b:a;
    return h===-32768?NaN:h/100;
  }
  function start(x,z,h){
    for(let r=0;r<=6;r+=.2){
      for(let i=0;i<(r?24:1);i++){
        const a=i*Math.PI/12, sx=x+r*Math.cos(a),sz=z+r*Math.sin(a);
        const g=floor(sx,sz,h);
        if(Math.abs(g-h)<.48)return [sx,g,sz];
      }
    }
    throw Error('此起点缺少地面 '+[x,z].join(','));
  }
  return {floor,start};
}

async function main(){
  const canvas=$('view'), renderer=new T.WebGLRenderer({canvas,antialias:true,reversedDepthBuffer:true,powerPreference:'high-performance'});
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(66,1,.14,3700);
  const loader=new T.TextureLoader();
  async function tex(url,range=false){
    const t=await loader.loadAsync(url);
    t.wrapS=T.RepeatWrapping;
    if(range){t.minFilter=t.magFilter=T.NearestFilter;t.generateMipmaps=false;}
    else {t.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),4);}
    renderer.initTexture(t);
    return t;
  }
  const [city,mid,far,navInfo,navData,eyes,lightInfo,lightData,groups,mapped,mappedData,pavingData]=await Promise.all([
    json('city.json'),json('mid.json'),json('far.json'),json('ground.json'),data('ground.bin'),json('probes.json'),
    json('light.json'),data('light.bin'),json('groups.json'),json('mapped.json'),data('mapped.bin'),data('ground-light.bin')]);
  const lightVolume=new T.Data3DTexture(new Uint8Array(lightData),...lightInfo.size);
  lightVolume.format=T.RGBAFormat;lightVolume.minFilter=lightVolume.magFilter=T.LinearFilter;lightVolume.needsUpdate=true;
  const pavingLight=new T.DataTexture(new Uint8Array(pavingData),navInfo.w,navInfo.h);
  pavingLight.minFilter=pavingLight.magFilter=T.LinearFilter;pavingLight.needsUpdate=true;
  const nav=terrain(navInfo,navData);
  $('status').textContent='正在载入两岸建筑、商街和桥面…';
  const buffers=await Promise.all(['city.bin','mid.bin','far.bin'].map(data));
  const [sky,stone]=await Promise.all([tex('/assets/horizon.jpg'),tex('/stone.jpg')]);
  stone.wrapT=T.RepeatWrapping;stone.needsUpdate=true;
  scene.add(new T.Mesh(new T.SphereGeometry(2900,72,36),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false, uniforms:{photo:{value:sky}},
    vertexShader:'varying vec3 direction;void main(){direction=position;vec4 p=viewMatrix*vec4(position+cameraPosition,1.);gl_Position=projectionMatrix*p;}',
    fragmentShader:skyFunctions+'uniform sampler2D photo;varying vec3 direction;void main(){gl_FragColor=vec4(texture2D(photo,pano(direction)).rgb,1.);}'
  })));
  scene.children[0].renderOrder=-1;scene.children[0].frustumCulled=false;
  // These are the source facade UVs. Each window bay and every printed poster
  // is attached to its mesh at all viewing angles.
  for(const record of mapped){
    const image=await tex('/assets/'+record.photo);
    image.colorSpace=T.SRGBColorSpace;image.wrapT=T.RepeatWrapping;image.needsUpdate=true;
    const packed=new T.InterleavedBuffer(new Float32Array(mappedData,record.start,record.vertices*5),5);
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.InterleavedBufferAttribute(packed,3,0));
    g.setAttribute('uv',new T.InterleavedBufferAttribute(packed,2,3));
    const surface=new T.MeshBasicMaterial({map:image,side:T.DoubleSide,toneMapped:false});
    scene.add(new T.Mesh(g,surface));
  }
  const paletteData=new Uint8Array(city.materials.length*8),types=['solid','water','glass','paving','masonry'];
  city.materials.forEach((m,i)=>{
    m.color.forEach((v,j)=>paletteData[4*i+j]=Math.round(255*Math.sqrt(Math.min(1,Math.max(0,v)))));
    paletteData[4*i+3]=Math.round(Math.min(1,m.glow/2.8)*255);
    const off=(city.materials.length+i)*4;
    paletteData[off]=Math.max(0,types.indexOf(m.kind));
    if(m.kind==='solid'&&/workrooms|interior|ceiling tile/i.test(m.name))paletteData[off]=6;
    paletteData[off+1]=m.photoCode||0;
    paletteData[off+2]=/wearing course|carriageway|road marking|centreline|paver|sett|asphalt|paving|flagstone|timber deck|crossing/i.test(m.name)?255:
      /concrete|mortar|limestone|granite|slate|ballast/i.test(m.name)?110:0;
    paletteData[off+3]=/enamel|alloy|brass|satin|nickel|lacquer|stainless|bronze|copper|steel/i.test(m.name)?205:0;
  });
  const pal=new T.DataTexture(paletteData,city.materials.length,2);
  pal.needsUpdate=true;
  const uniforms={palette:{value:pal},stone:{value:stone},sky:{value:sky},time:{value:0},cutoff:{value:0},photoStrength:{value:1},
    localLight:{value:lightVolume},lightOrigin:{value:new T.Vector3(...lightInfo.origin)},riverMirror:{value:null},
    mirrorVP:{value:new T.Matrix4()},reflectedPass:{value:0},pavingLight:{value:pavingLight},
    pavingGrid:{value:new T.Vector4(navInfo.x-navInfo.step/2,navInfo.z-navInfo.step/2,navInfo.w*navInfo.step,navInfo.h*navInfo.step)},
    lightSpacing:{value:new T.Vector3(...lightInfo.spacing)},lightSize:{value:new T.Vector3(...lightInfo.size)}};
  for(let i=0;i<3;i++)for(const key of ['image','range','eye'])uniforms[key+i]={value:null};
  const mat=new T.ShaderMaterial({uniforms,vertexShader:vertex,fragmentShader:fragment,side:T.DoubleSide});
  const water=new T.ShaderMaterial({uniforms,vertexShader:vertex,fragmentShader:fragment,side:T.DoubleSide});
  const glass=new T.ShaderMaterial({uniforms,vertexShader:vertex,fragmentShader:fragment,side:T.FrontSide,
    transparent:true,depthWrite:false});
  const mirror=new T.PerspectiveCamera(), target=new T.WebGLRenderTarget(4,4);
  const cells=city.cells.map((cell,i)=>{
    const bounds=new T.Box3(new T.Vector3(...cell.min),new T.Vector3(...cell.min).add(new T.Vector3(...cell.span)));
    const levels=[[cell.offset,cell.vertices,cell.indices],mid[i],far[i]].map(([offset,n,count],j)=>{
      const g=new T.BufferGeometry();
      const packed=new T.InterleavedBuffer(new Uint16Array(buffers[j],offset,n*4),4);
      g.setAttribute('position',new T.InterleavedBufferAttribute(packed,3,0));
      g.setAttribute('surfaceId',new T.InterleavedBufferAttribute(packed,1,3));
      g.setIndex(new T.BufferAttribute(new Uint32Array(buffers[j],offset+n*8,count),1));
      let start=0;
      for(const [type,length] of groups[j][i].entries()){
        if(length)g.addGroup(start,length,type);
        start+=length;
      }
      return g;
    });
    const mesh=new T.Mesh(levels[2],[mat,water,glass]);
    mesh.position.copy(bounds.min);
    mesh.scale.set(...cell.span).divideScalar(65535);
    mesh.frustumCulled=false;mesh.matrixAutoUpdate=false;mesh.updateMatrix();
    scene.add(mesh);
    return {mesh,levels,bounds};
  });
  const probes=[];
  // Sequential pairs limit peak decoded-image memory at startup.
  for(const [name,xyz] of Object.entries(eyes)){
    if(name==='horizon')continue;
    $('status').textContent='正在载入黄昏光照 · '+(probes.length+1)+' / '+(Object.keys(eyes).length-1);
    const [image,range]=await Promise.all([tex('/assets/'+name+'.jpg'),tex('/assets/'+name+'-range.png',true)]);
    probes.push({name,p:new T.Vector3(...xyz),image,range});
  }
  const player={x:0,z:0,ground:0,yaw:0,pitch:0}, keys=new Set();
  const frustum=new T.Frustum(), combined=new T.Matrix4();
  let nearest='', scale=1, fastWindows=0, slowWindows=0, moving=false, drag=null;
  let paused=false, activePlace='',fps=0,quality='auto',fullMesh=false;
  const ratio=Math.min(devicePixelRatio,1.5);
  function resize(){
    renderer.setPixelRatio(ratio*scale);
    renderer.setSize(innerWidth,innerHeight,false);
    camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();
    target.setSize(Math.max(2,Math.round(canvas.width*.42)),Math.max(2,Math.round(canvas.height*.42)));
  }
  function station(name){
    const place=places.find(p=>p[0]===name);
    const probe=probes.find(p=>p.name===name);
    const [x,h,z]=nav.start(probe.p.x,probe.p.z,probe.p.y-1.65);
    Object.assign(player,{x,z,ground:h});
    const [tx,ty,tz]=place[2], dx=tx-x,dz=tz-z;
    player.yaw=Math.atan2(-dx,-dz);
    player.pitch=Math.atan2(ty-h-1.65,Math.hypot(dx,dz));
    camera.position.set(x,h+1.65,z);keys.clear();activePlace=name;
    $('place').textContent=place[1];
    panel(false);
  }
  function panel(open){$('panel').hidden=!open;$('menu').setAttribute('aria-expanded',String(open));}
  for(const [key,title] of places){
    const b=document.createElement('button');b.textContent=title;b.onclick=()=>{station(key);canvas.focus();};$('places').append(b);
  }
  function aim(dx,dy){
    player.yaw-=dx*.002;player.pitch=T.MathUtils.clamp(player.pitch-dy*.002,-1.48,1.48);
  }
  function enter(){
    panel(false);canvas.focus();
    try{const req=canvas.requestPointerLock();req?.catch(()=>{$('hint').hidden=false;});}catch{ $('hint').hidden=false; }
  }
  $('enter').onclick=enter;
  canvas.addEventListener('pointerdown',e=>{
    if(!document.pointerLockElement&&e.button===0){
      drag={x:e.clientX,y:e.clientY,distance:0};canvas.setPointerCapture(e.pointerId);canvas.focus();
    }
  });
  canvas.addEventListener('pointerup',()=>{
    if(drag&&drag.distance<4)enter();
    drag=null;
  });
  document.addEventListener('mousemove',e=>{
    if(document.pointerLockElement===canvas){aim(e.movementX,e.movementY);return;}
    if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.distance+=Math.hypot(dx,dy);aim(dx,dy);drag.x=e.clientX;drag.y=e.clientY;}
  });
  document.addEventListener('pointerlockchange',()=>{
    const locked=document.pointerLockElement===canvas;
    keys.clear();$('hint').hidden=locked;document.body.classList.toggle('walking',locked);
  });
  window.addEventListener('blur',()=>{keys.clear();drag=null;});
  document.addEventListener('visibilitychange',()=>{keys.clear();});
  const movement=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','ShiftLeft','ShiftRight']);
  addEventListener('keydown',e=>{
    if(e.target.tagName==='SELECT')return;
    if(e.code==='KeyH'&&!e.repeat)document.body.classList.toggle('clean');
    if(e.code==='Escape'){keys.clear();panel(false);}
    if(movement.has(e.code)&&$('panel').hidden){e.preventDefault();keys.add(e.code);}
  });
  addEventListener('keyup',e=>keys.delete(e.code));
  $('menu').onclick=()=>{keys.clear();panel($('panel').hidden);};
  $('quality').onchange=e=>{
    quality=e.target.value;scale=quality==='auto'?1:Number(quality);resize();
  };
  function step(dx,dz){
    function valid(x,z){const h=nav.floor(x,z,player.ground);return Math.abs(h-player.ground)<.34?h:NaN;}
    for(const [x,z] of [[player.x+dx,player.z+dz],[player.x+dx,player.z],[player.x,player.z+dz]]){
      if(x===player.x&&z===player.z)continue;
      const h=valid(x,z);
      if(Number.isFinite(h)){Object.assign(player,{x,z,ground:h});return;}
    }
  }
  function advance(dt){
    const turn=Number(keys.has('ArrowLeft'))-Number(keys.has('ArrowRight'));
    const pitch=Number(keys.has('ArrowUp'))-Number(keys.has('ArrowDown'));
    player.yaw+=turn*dt*1.48;player.pitch=T.MathUtils.clamp(player.pitch+pitch*dt*1.12,-1.48,1.48);
    const f=Number(keys.has('KeyW'))-Number(keys.has('KeyS')), r=Number(keys.has('KeyD'))-Number(keys.has('KeyA'));
    moving=!!(f||r||turn||pitch);
    if(f||r){
      const fast=keys.has('ShiftLeft')||keys.has('ShiftRight');
      const d=dt*(fast?6.3:2.25)/Math.hypot(r,f),s=Math.sin(player.yaw),c=Math.cos(player.yaw);
      const n=Math.max(1,Math.ceil(d/.13));
      for(let i=0;i<n;i++)step((r*c-f*s)*d/n,(-f*c-r*s)*d/n);
    }
    camera.position.x=player.x;camera.position.z=player.z;
    camera.position.y=T.MathUtils.lerp(camera.position.y,player.ground+1.65,1-Math.exp(-dt*20));
    camera.rotation.set(player.pitch,player.yaw,0,'YXZ');
  }
  function draw(now){
    uniforms.time.value=now*.001;
    const sorted=probes.map(p=>[p.p.distanceToSquared(camera.position),p]).sort((a,b)=>a[0]-b[0]);
    uniforms.cutoff.value=Math.sqrt(sorted[3][0]);
    const names=sorted.slice(0,3).map(s=>s[1].name).join('-');
    if(names!==nearest){
      nearest=names;
      sorted.slice(0,3).forEach(([,p],i)=>{
        uniforms['image'+i].value=p.image;uniforms['range'+i].value=p.range;uniforms['eye'+i].value=p.p;
      });
    }
    const closest=places.reduce((best,s)=>{
      const p=probes.find(p=>p.name===s[0]).p;
      const d=p.distanceToSquared(camera.position);
      return d<best.d?{d,s}:best;
    },{d:Infinity});
    if(closest.s[0]!==activePlace){activePlace=closest.s[0];$('place').textContent=closest.s[1];}
    camera.updateMatrixWorld();
    const renderCells=(cam)=>{
      combined.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
      frustum.setFromProjectionMatrix(combined,cam.coordinateSystem,cam.reversedDepth);
      for(const {mesh,bounds,levels} of cells){
        mesh.visible=frustum.intersectsBox(bounds);
        if(mesh.visible){
          const d=bounds.distanceToPoint(camera.position);
          mesh.geometry=levels[fullMesh||d<68?0:d<164?1:2];
        }
      }
      renderer.render(scene,cam);
    };
    const z=T.MathUtils.clamp(camera.position.z,-395,-56);
    const planePoint=new T.Vector3(0,z*z/7990-4.502,z);
    const normal=new T.Vector3(0,1,-z/3995).normalize();
    const reflectedPosition=camera.position.clone().addScaledVector(normal,-2*normal.dot(camera.position.clone().sub(planePoint)));
    const look=camera.getWorldDirection(new T.Vector3()).reflect(normal);
    mirror.position.copy(reflectedPosition);mirror.up.set(0,1,0).applyQuaternion(camera.quaternion).reflect(normal);
    mirror.lookAt(reflectedPosition.clone().add(look));
    mirror.projectionMatrix.copy(camera.projectionMatrix);
    mirror.updateMatrixWorld();
    uniforms.mirrorVP.value.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
    uniforms.reflectedPass.value=1;uniforms.riverMirror.value=null;
    water.visible=false;
    renderer.setRenderTarget(target);renderCells(mirror);
    renderer.setRenderTarget(null);water.visible=true;
    uniforms.riverMirror.value=target.texture;uniforms.reflectedPass.value=0;
    renderCells(camera);
  }
  const benchmark=new URLSearchParams(location.search).has('test');
  const gl=renderer.getContext(), pixel=new Uint8Array(4);
  const timer=benchmark&&gl.getExtension('EXT_disjoint_timer_query_webgl2');
  const samples=[],gpuSamples=[],gpuQueries=[];
  let last=0, windowStart=0, count=0,serial=0, previousFinish=0, path=null;
  function drivePath(dt){
    let remaining=dt*6.3;
    while(path&&remaining>.00001){
      const [x,z]=path.points[path.index],dx=x-player.x,dz=z-player.z,dist=Math.hypot(dx,dz);
      if(dist<.0001){
        if(++path.index===path.points.length){path.done=true;break;}
        continue;
      }
      const stride=Math.min(.12,remaining,dist),oldX=player.x,oldZ=player.z;
      step(dx*stride/dist,dz*stride/dist);
      if(Math.hypot(player.x-oldX,player.z-oldZ)<stride*.4){path.blocked=path.index;break;}
      remaining-=stride;
    }
    const target=path.points[Math.min(path.points.length-1,path.index+6)];
    const yaw=Math.atan2(player.x-target[0],player.z-target[1]),delta=yaw-player.yaw;
    player.yaw+=Math.atan2(Math.sin(delta),Math.cos(delta))*Math.min(1,dt*4);
    player.pitch=.06;
  }
  function tick(now){
    requestAnimationFrame(tick);
    if(paused||document.hidden){last=0;return;}
    const elapsed=last?now-last:0;last=now;
    const dt=Math.min(.10,elapsed*.001);
    if(path&&!path.done&&path.blocked==null)drivePath(dt);
    advance(dt);
    const q=timer&&++serial%20===0?gl.createQuery():null;
    if(q)gl.beginQuery(timer.TIME_ELAPSED_EXT,q);
    draw(now);
    if(q){gl.endQuery(timer.TIME_ELAPSED_EXT);gpuQueries.push(q);}
    // A readback on the diagnostic route waits for actual GPU completion. An
    // occluded browser can otherwise return display-clock RAF times at low load.
    if(benchmark){
      gl.readPixels(canvas.width>>1,canvas.height>>1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
      const finish=performance.now();
      if(previousFinish)samples.push(finish-previousFinish);
      previousFinish=finish;
      while(gpuQueries.length&&gl.getQueryParameter(gpuQueries[0],gl.QUERY_RESULT_AVAILABLE)){
        const ready=gpuQueries.shift(),ns=gl.getQueryParameter(ready,gl.QUERY_RESULT);
        if(!gl.getParameter(timer.GPU_DISJOINT_EXT))gpuSamples.push(ns/1e6);
        gl.deleteQuery(ready);
      }
    }
    if(!windowStart)windowStart=now;
    if(++count>1&&now-windowStart>=1000){
      fps=(count-1)*1000/(now-windowStart);
      $('rate').textContent=Math.round(fps)+' fps';
      if(quality==='auto'){
        slowWindows=fps<29?slowWindows+1:0;fastWindows=fps>53?fastWindows+1:0;
        const next=slowWindows>=2?Math.max(.53,scale-.12):fastWindows>=9?Math.min(1,scale+.06):scale;
        if(next!==scale){scale=next;slowWindows=fastWindows=0;resize();}
      }
      windowStart=now;count=1;
    }
  }
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();paused=true;keys.clear();$('load').hidden=false;$('status').textContent='显卡正在恢复…';});
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  addEventListener('resize',resize);
  resize();station('embankment');advance(.016);draw(0);
  // Drivers upload a cell on its first draw. Do that under the loading screen
  // to avoid first-visit stalls as a walker rounds a corner or crosses the bridge.
  $('status').textContent='正在准备各距离的街区细节…';
  await new Promise(resolve=>requestAnimationFrame(resolve));
  const warmTarget=new T.WebGLRenderTarget(1,1);
  renderer.setRenderTarget(warmTarget);
  for(let level=0;level<3;level++){
    for(const {mesh,levels} of cells){mesh.visible=true;mesh.geometry=levels[level];}
    renderer.render(scene,camera);
    renderer.readRenderTargetPixels(warmTarget,0,0,1,1,pixel);
  }
  renderer.setRenderTarget(null);warmTarget.dispose();draw(0);
  if(benchmark)window.walkTest={station,player,camera,places,floor:nav.floor,step,aim,
    diagnose:(photos,full)=>{uniforms.photoStrength.value=photos?1:0;fullMesh=full;},
    pose:(x,z,h,tx,ty,tz)=>{[player.x,player.ground,player.z]=nav.start(x,z,h);
      player.yaw=Math.atan2(player.x-tx,player.z-tz);player.pitch=Math.atan2(ty-player.ground-1.65,Math.hypot(tx-player.x,tz-player.z));
      camera.position.set(player.x,player.ground+1.65,player.z);},
    drive:points=>{path={points,index:0,done:false};},progress:()=>({index:path?.index,done:path?.done,blocked:path?.blocked}),
    sample:()=>samples.splice(0),gpuTimes:()=>gpuSamples.splice(0),status:()=>({width:gl.drawingBufferWidth,height:gl.drawingBufferHeight,scale,fps,moving,
    pixel:[...pixel],triangles:renderer.info.render.triangles,draws:renderer.info.render.calls,near:nearest})};
  $('load').hidden=true;$('hint').hidden=false;requestAnimationFrame(tick);
}
main().catch(err=>{$('load').hidden=false;$('status').textContent='打开失败 · '+err.message;console.error(err);});
