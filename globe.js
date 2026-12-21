 // Shared orthographic camera. All layers use the same inverse transform.
 const rad=Math.PI/180,wrap=x=>((x+540)%360+360)%360-180,limit=y=>Math.max(-90,Math.min(90,y))
 const seats=__SEATS__,people=__POPULATION__,home=root.replace('maps2/','')
 const base=document.createElement('canvas'),ink=document.createElement('canvas'),brush=ink.getContext('2d')
 const tools=ui('earthTools','<select id="earthStyle"></select><button id="earthFlat">2D</button><button id="earthHome">◎</button><button type="button" id="earthRotate"></button>')
 const nav=ui('earthNav','<button id="zoomIn">+</button><button id="zoomOut">−</button>')
 eu.replaceChildren(base,foreign,ink,tools,nav)
 const find=ui('findPlace','<input type="search" maxlength="90"><button>⌕</button><select hidden></select>')
 const report=ui('metar',''),countries=id('wcountry'),list=id('cities'),style=id('earthStyle')
 id('wxloc').parentNode.after(find,report)
 for(const node of [countries,list,id('citytitle'),id('wxloc'),id('worldTip'),id('worldTitle')])node.dataset.original=''
 const [query,go,results]=find.children
 const homeLon=31.3,homeLat=23
 let W,H,cx=homeLon,cy=homeLat,zoom=0,flat=false,dragging=false,R,S,C,atlas=[],obs=[],selected=null,rows=[],hits=[],frame,settle,flight,station=null,marker,temps,atlasError=false
 const labels=v=>en()&&v.e||v.n,format=n=>n?' · '+n.toLocaleString(en()?'en-GB':'de-DE'):''
 const files=new Map(),texture=new Map(),pending=new Set(),cooldown=new Map()
 const request=async path=>{
  const r=await fetch(path,{credentials:'omit',signal:AbortSignal.timeout(22000)})
  if(!r.ok)throw Error(path)
  return r
 }
 function json(path){
  if(!files.has(path))files.set(path,request(home+path).then(r=>r.json()).catch(e=>{files.delete(path);throw e}))
  if(files.size>64)files.delete(files.keys().next().value)
  return files.get(path)
 }
 // The ranges are observations, independent of the model timeline.
 function extremes(){
  const ticker=id('ticker')
  if(!ticker)return
  ticker.dataset.original=''
  ticker.replaceChildren()
  const t=now()
  let low,high
  for(const s of obs){
   if(!Number.isFinite(s[5])||s[5]<-90||s[5]>60||!Number.isFinite(s[4])||s[4]>t||t-s[4]>5400)continue
   if(!low||s[5]<low[5]||s[5]===low[5]&&s[4]>low[4])low=s
   if(!high||s[5]>high[5]||s[5]===high[5]&&s[4]>high[4])high=s
  }
  if(!low||low===high){
   ticker.textContent=tr('Keine aktuellen Stationswerte','No current station readings')
   return
  }
  for(const [s,name,cls] of [[high,tr('Heißester Ort','Hottest place'),'hot'],[low,tr('Kältester Ort','Coldest place'),'cold']]){
   const btn=document.createElement('button'),value=document.createElement('b'),place=document.createElement('span'),when=document.createElement('small')
   const country=atlas.find(v=>contains(v,s[1],s[2]))
   const stamp=new Date(s[4]*1000).toLocaleTimeString(en()?'en-GB':'de-DE',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/Berlin'})
   value.textContent=s[5].toLocaleString(en()?'en-GB':'de-DE')+' °C'
   place.textContent=s[0]+(country?' · '+labels(country):'')
   when.textContent=stamp
   btn.className=cls
   btn.title=name+' · '+place.textContent+' ('+s[3]+') · '+value.textContent+' · '+date(s[4])+' Berlin · '+tr('weltweit gemeldete METAR-Werte der letzten 90 Minuten','worldwide METAR reports from the last 90 minutes')
   btn.setAttribute('aria-label',btn.title)
   const title=document.createElement('span')
   title.className='extremeCaption';title.textContent=name
   btn.append(title,value,place,when)
   btn.onclick=()=>{
    if(now()-s[4]>5400){extremes();return}
    if(country){countries.value=country.c;regions(country)}
    selectStation({n:s[0],x:s[1],y:s[2],obs:s},true)
   }
   ticker.append(btn)
  }
 }
 setInterval(()=>{if(!document.hidden)extremes()},60000)
 // Pause is local to this visit. A previous manual stop cannot block a new view.
 const rotateButton=id('earthRotate')
 let spinning=true
 let spinTimer=0,lastTurn=0,inView=false
 function spinUI(){
  rotateButton.disabled=flat
  rotateButton.setAttribute('aria-pressed',String(spinning))
  rotateButton.textContent=spinning?tr('Ⅱ Drehung','Ⅱ Spin'):tr('▶ Drehen','▶ Spin')
  rotateButton.title=rotateButton.ariaLabel=flat?tr('Drehung nur in 3D','Rotation in 3D only'):spinning?tr('Automatische Drehung ausschalten','Disable auto-rotation'):tr('Automatische Drehung einschalten · Weltansicht','Enable auto-rotation · world view')
 }
 function scheduleSpin(){
  clearTimeout(spinTimer)
  if(!spinning||flat||document.hidden||!inView||document.body.classList.contains('ttn-info-open')||document.querySelector('dialog[open]')){
   lastTurn=0;return
  }
  spinTimer=setTimeout(()=>{
   const t=performance.now()
   if(lastTurn&&!dragging&&!document.hidden){
    cx=wrap(cx+Math.min(t-lastTurn,200)*.0015)
    earthUpdate()
   }
   lastTurn=t;scheduleSpin()
  },gpuEarth.active()?42:80)
 }
 function pauseSpin(){
  if(!spinning)return
  spinning=false;spinUI();scheduleSpin();earthUpdate()
 }
 rotateButton.onclick=()=>{
  if(flat)return
  if(spinning)pauseSpin()
  else{
   cancelAnimationFrame(flight);clearTimeout(settle);cancelDrag()
   dragging=false;zoom=0;marker=null;station=null;showReport()
   locate();spinning=true;spinUI();scheduleSpin()
  }
 }
 new IntersectionObserver(([entry])=>{inView=entry.isIntersecting;scheduleSpin();if(inView)earthUpdate()}).observe(eu)
 document.addEventListener('visibilitychange',scheduleSpin)
 new MutationObserver(scheduleSpin).observe(document.body,{attributes:true,subtree:true,attributeFilter:['open']})
 new MutationObserver(scheduleSpin).observe(document.body,{attributes:true,attributeFilter:['class']})

 query.addEventListener('focus',pauseSpin)
 function localize(){
  spinUI()
  extremes()
  extra.infraTitle()
  id('worldTip').textContent=tr('Land antippen zum Zoomen','Tap a country to zoom')
  const former=style.value
  style.replaceChildren(new Option(tr('Satellit','Satellite'),'s2cloudless'),new Option(tr('Gelände','Terrain'),'terrain'),new Option(tr('Karte','Map'),'osm'))
  if(former)style.value=former
  style.ariaLabel=tr('Grundkarte','Basemap')
  query.placeholder=query.ariaLabel=tr('Ort weltweit suchen','Find a place worldwide')
  go.textContent=tr('Suchen','Search')
  results.ariaLabel=query.placeholder
  id('earthHome').title=id('earthHome').ariaLabel=tr('Weltansicht','World view')
  id('zoomIn').ariaLabel=tr('Vergrößern','Zoom in')
  id('zoomOut').ariaLabel=tr('Verkleinern','Zoom out')
  id('credit').innerHTML='NASA Blue Marble · VIIRS 2012 · Timezone Boundary Builder / © OpenStreetMap (ODbL) · <a target="_blank" rel="noopener" href="https://maps.eox.at/">Sentinel-2 cloudless 2016 © EOX</a> · © OpenStreetMap · Natural Earth · GeoNames · NOAA METAR · '+tr('IFS °C · ≈ Modellwert · Einwohner der Orte (GeoNames, Schätzung) · Berliner Zeit','IFS °C · ≈ model value · city population (GeoNames estimate) · Berlin time')
  if(atlas.length){
   const code=countries.value
   countries.replaceChildren(...atlas.slice().sort((a,b)=>labels(a).localeCompare(labels(b))).map(v=>new Option(labels(v),v.c)))
   countries.value=code||'de'
  }
  showList();showReport()
 }
 function camera(){
  W=eu.clientWidth;H=eu.clientHeight
  R=(flat?Math.min(W/2,H)/Math.PI:Math.min(W,H)*.46)*2**zoom
  S=Math.sin(cy*rad);C=Math.cos(cy*rad)
 }
 function geo(x,y){
  const u=(x-W/2)/R,v=(H/2-y)/R
  if(flat){const b=cy+v/rad;return Math.abs(b)>90||Math.abs(u)>Math.PI?[NaN,NaN]:[wrap(cx+u/rad),b]}
  const z=Math.sqrt(1-u*u-v*v)
  return [wrap(cx+Math.atan2(u,z*C-v*S)/rad),Math.asin(Math.max(-1,Math.min(1,v*C+z*S)))/rad]
 }
 function screen(x,y){
  const d=wrap(x-cx)*rad,b=y*rad
  if(flat)return [W/2+R*d,H/2-R*(y-cy)*rad]
  const u=Math.cos(b),v=Math.sin(b),w=u*Math.cos(d)
  if(S*v+C*w<0)return null
  return [W/2+R*u*Math.sin(d),H/2-R*(C*v-S*w)]
 }
 function project(w,h,key){
  if(projection?.key===key)return projection
  const n=w*h,lon=new Float32Array(n),lat=new Float32Array(n),angle=new Float32Array(n)
  for(let j=0,p=0;j<h;j++)for(let i=0;i<w;i++,p++){
   const [x,y]=geo((i+.5)*W/w,(j+.5)*H/h)
   lon[p]=x;lat[p]=y;angle[p]=flat?0:wrap(x-cx)*rad*S
  }
  return projection={key,lon,lat,angle,center:cx}
 }
 // Decode remote imagery as pixels only. Retain the global fallback when tiles fail.
 let tileTimer,retryTimer,backgroundKey,textureVersion=0
 async function tile(k,url){
  if(texture.has(k)||pending.has(k)||cooldown.get(k)>now())return
  pending.add(k)
  try{
   const blob=await (await request(url)).blob()
   if(blob.size>(k==='marble'?7000000:3000000))throw Error()
   const im=await createImageBitmap(blob),c=document.createElement('canvas')
   c.width=im.width;c.height=im.height
   const g=c.getContext('2d');g.drawImage(im,0,0);im.close()
   texture.set(k,g.getImageData(0,0,c.width,c.height))
   if(texture.size>88)texture.delete([...texture.keys()].find(a=>a!=='blue'&&a!=='marble'))
  }catch{cooldown.set(k,now()+12)
   if(!retryTimer)retryTimer=setTimeout(()=>{retryTimer=0;textureVersion++;earthUpdate()},13000)}
  finally{
   pending.delete(k);textureVersion++
   if(!dragging&&!tileTimer)tileTimer=setTimeout(()=>{tileTimer=0;if(!dragging)earthUpdate()},65)
  }
 }
 // A single full-screen triangle samples the globe. Longitude and lighting
 // change through uniforms; textures and their mip levels stay on the GPU.
 const gpuEarth=(()=>{
  const surface=document.createElement('canvas')
  surface.style.display='none';base.after(surface)
  let gl,program,land,lamp,landSource,lightSource,failed=false,stamp='',uniform={}
  function disable(){
   failed=true;surface.style.display='none';base.style.display=''
   backgroundKey=paintKey='';earthUpdate()
  }
  surface.addEventListener('webglcontextlost',e=>{e.preventDefault();disable()})
  surface.addEventListener('webglcontextrestored',()=>{
   failed=false;gl=program=landSource=lightSource=null;stamp='';earthUpdate()
  })
  function shader(kind,code){
   const s=gl.createShader(kind)
   gl.shaderSource(s,code);gl.compileShader(s)
   if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s))
   gl.attachShader(program,s);gl.deleteShader(s)
  }
  function init(){
   gl=surface.getContext('webgl2',{alpha:true,antialias:false,depth:false,stencil:false,powerPreference:'low-power'})
   if(!gl)return false
   program=gl.createProgram()
   shader(gl.VERTEX_SHADER,`#version 300 es
   void main(){
    vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
    gl_Position=vec4(p*2.-1.,0.,1.);
   }`)
   shader(gl.FRAGMENT_SHADER,`#version 300 es
   precision highp float;
   uniform sampler2D earth,lights;
   uniform vec4 view;
   uniform vec2 tilt;
   uniform vec3 solar;
   uniform float intensity,lamps;
   out vec4 color;
   void main(){
    vec2 xy=(gl_FragCoord.xy-view.xy)/view.z;
    float dist=length(xy),aa=0.8/view.z;
    if(dist>1.+aa){color=vec4(0.);return;}
    float z=sqrt(max(0.,1.-dot(xy,xy)));
    float north=clamp(xy.y*tilt.y+z*tilt.x,-1.,1.);
    float forward=z*tilt.y-xy.y*tilt.x;
    float lon=atan(xy.x,forward)+view.w;
    float lat=asin(north);
    vec2 uv=vec2(.5+lon/6.28318530718,.5-lat/3.14159265359);
    vec2 dx=dFdx(uv),dy=dFdy(uv);
    dx.x-=round(dx.x);dy.x-=round(dy.x);
    vec3 rgb=textureGrad(earth,uv,dx,dy).rgb;
    if(intensity>0.){
     float sun=north*solar.x+sqrt(max(0.,1.-north*north))*solar.y*cos(solar.z+lon);
     float shade=.76*clamp((.03-sun)*5.,0.,1.);
     float glow=0.;
     if(lamps>0.&&sun<0.&&abs(north)<.996195){
      float value=textureGrad(lights,uv,dx,dy).r;
      glow=clamp((value*255.-18.)/145.,0.,1.)*clamp(-sun*7.,0.,1.);
     }
     vec3 tint=mix(vec3(8.,19.,47.),vec3(255.,202.,107.),glow)/255.;
     rgb=mix(rgb,tint,intensity*mix(shade,1.,glow));
    }
    float alpha=1.-smoothstep(1.-aa,1.+aa,dist);
    color=vec4(rgb*alpha,alpha);
   }`)
   gl.linkProgram(program)
   if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
   gl.useProgram(program)
   for(const name of ['view','tilt','solar','intensity','lamps','earth','lights'])uniform[name]=gl.getUniformLocation(program,name)
   gl.uniform1i(uniform.earth,0);gl.uniform1i(uniform.lights,1)
   land=gl.createTexture();lamp=gl.createTexture()
   return true
  }
  function upload(unit,tex,img){
   gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,tex)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR)
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
   gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,img.width,img.height,0,gl.RGBA,gl.UNSIGNED_BYTE,img.data)
   gl.generateMipmap(gl.TEXTURE_2D)
   if(gl.getError()!==gl.NO_ERROR)throw Error('Globe texture')
  }
  function draw(){
   const img=texture.get('marble')||texture.get('blue')
   if(failed||flat||!img||style.value!=='s2cloudless'||zoom>2.25){
    if(surface.style.display!=='none'){surface.style.display='none';base.style.display='';backgroundKey=paintKey=stamp=''}
    return false
   }
   try{
    if(!gl&&!init()){disable();return false}
    const night=layer==='night'&&loaded?.k==='sun'&&!clouds&&!flow
    const t=night?loaded.t:0
    const key=[W,H,cx,cy,zoom,devicePixelRatio,t,opacity,showLights,!!nightImage,img.width].join(',')
    if(stamp===key)return true
    if(landSource!==img){upload(0,land,img);landSource=img}
    if(!lightSource||nightImage&&lightSource!==nightImage){
     lightSource=nightImage||new ImageData(1,1);upload(1,lamp,lightSource)
    }
    const ratio=Math.min(devicePixelRatio||1,2,Math.sqrt(3000000/(W*H)),4096/W,4096/H)
    const w=Math.round(W*ratio),h=Math.round(H*ratio)
    if(surface.width!==w||surface.height!==h){surface.width=w;surface.height=h;gl.viewport(0,0,w,h)}
    gl.uniform4f(uniform.view,w/2,h/2,R*ratio,cx*rad)
    gl.uniform2f(uniform.tilt,S,C)
    const d=t/86400,decl=.4091*Math.sin((d-Date.UTC(new Date(t*1000).getUTCFullYear(),0,1)/86400000-79.5)*2*Math.PI/365.2422)
    gl.uniform3f(uniform.solar,Math.sin(decl),Math.cos(decl),(d%1-.5)*Math.PI*2)
    gl.uniform1f(uniform.intensity,night?opacity:0)
    gl.uniform1f(uniform.lamps,showLights&&nightImage?1:0)
    gl.drawArrays(gl.TRIANGLES,0,3)
    surface.style.display='block';base.style.display='none';stamp=key
    return true
   }catch(e){console.warn('Globe canvas fallback',e);disable();return false}
  }
  return {draw,active:()=>surface.style.display==='block',surface}
 })()
 // Linear interpolation for CPU-only displays and zoomed map tiles.
 function filteredPixel(dst,q,src,x,y){
  const w=src.width,h=src.height,p=src.data
  const u=Math.max(0,Math.min(w-1.00001,x*w-.5)),v=Math.max(0,Math.min(h-1.00001,y*h-.5))
  const i=u|0,j=v|0,a=(j*w+i)*4,b=a+4*w,fx=u-i,fy=v-j
  for(let k=0;k<3;k++){
   const top=p[a+k]+fx*(p[a+4+k]-p[a+k])
   dst[q+k]=top+fy*(p[b+k]+fx*(p[b+4+k]-p[b+k])-top)
  }
 }
 function ground(limit=14){
  if(limit===14&&gpuEarth.draw())return
  const view=[W,H,cx,cy,zoom,flat,style.value,textureVersion,dragging,spinning].join(',')
  if(limit===14&&view===backgroundKey)return
  backgroundKey=view
  const scale=Math.min(1,Math.sqrt((dragging?105000:spinning?440000:1050000)/(W*H)))
  const w=Math.ceil(W*scale),h=Math.ceil(H*scale)
  if(base.width!==w||base.height!==h){base.width=w;base.height=h}
  const g=base.getContext('2d'),im=g.createImageData(w,h),pixels=im.data
  const z=Math.max(0,Math.min(limit,style.value==='s2cloudless'?13:14,Math.round(Math.log2(R*Math.PI/256))))
  const m=2**z,keys=new Map(),blue=texture.get('marble')||texture.get('blue')
  // During a turn only longitude changes. Reuse the inverse orthographic projection.
  const keyLon=spinning?0:cx
  const projKey=[w,h,keyLon,cy,zoom,flat,spinning].join(',')
  const {lon,lat}=project(w,h,projKey)
  const offset=spinning?cx-projection.center:0
  const detail=style.value!=='s2cloudless'||z>=3
  for(let p=0;p<w*h;p++){
   if(!Number.isFinite(lon[p]))continue
   let x=Math.min(.99999999,((offset?wrap(lon[p]+offset):lon[p])+180)/360),y=Math.min(.99999999,(90-lat[p])/180),src=blue
   if(detail){
    const u=x*2*m,v=y*m,i=u|0,j=v|0,key=j*2*m+i
    let row=keys.get(key)
    if(!row){
     const path=style.value+'/default/WGS84/'+z+'/'+j+'/'+i+'.jpg'
     row={path,img:texture.get(path),n:0,f:1}
     if(row.img){texture.delete(path);texture.set(path,row.img)}
     // Keep the correct part of a coarser tile while details are in flight.
     for(let l=z-1;!row.img&&l>=0;l--){
      row.f*=2
      row.img=texture.get(style.value+'/default/WGS84/'+l+'/'+Math.floor(j/row.f)+'/'+Math.floor(i/row.f)+'.jpg')
     }
     keys.set(key,row)
    }
    row.n++
    if(row.img){src=row.img;x=(u-i+i%row.f)/row.f;y=(v-j+j%row.f)/row.f}
   }
   const q=p*4
   if(src){
    filteredPixel(pixels,q,src,x,y)
   }else{pixels[q]=22;pixels[q+1]=74;pixels[q+2]=112}
   pixels[q+3]=flat?255:Math.max(0,Math.min(1,R*scale+.5-Math.hypot(p%w+.5-w/2,(p/w|0)+.5-h/2)))*255
  }
  if(keys.size>56&&z>0)return ground(z-1)
  g.putImageData(im,0,0)
  if(!dragging)for(const {path,img} of [...keys.values()].sort((a,b)=>b.n-a.n)){
   if(pending.size>=5)break
   if(!texture.has(path))tile(path,'https://tiles.maps.eox.at/wmts/1.0.0/'+path)
  }
  base.style.filter=flat||zoom>1?'none':'drop-shadow(0 0 7px #48b9fd99)'
 }
 function bounds(r){
  if(!r.b){
   let a=180,b=90,c=-180,d=-90
   for(let i=0;i<r.length;i+=2){a=Math.min(a,r[i]);b=Math.min(b,r[i+1]);c=Math.max(c,r[i]);d=Math.max(d,r[i+1])}
   r.b=[a,b,c,d]
  }
  return r.b
 }
 function contains(v,x,y){
  return v.g?.some(r=>{
   const [a,b,c,d]=bounds(r)
   if(x<a||y<b||x>c||y>d)return false
   let hit=false
   for(let i=0,j=r.length-2;i<r.length;j=i,i+=2)
    if((r[i+1]>y)!==(r[j+1]>y)&&x<(r[j]-r[i])*(y-r[i+1])/(r[j+1]-r[i+1])+r[i])hit=!hit
   return hit
  })
 }
 // Cache unit vectors once. During a turn only the camera matrix changes.
 const spherePoints=new WeakMap()
 let zonePaths=null
 function traceLines(paths){
  const sin=Math.sin(cx*rad),cos=Math.cos(cx*rad)
  const range=flat?H/(2*R*rad):Math.asin(Math.min(1,Math.hypot(W,H)/(2*R)))/rad
  for(const r of paths){
   const [a,b,c,d]=bounds(r)
   if(d<cy-range||b>cy+range||(c-a+d-b)*R*rad<.85)continue
   let points=spherePoints.get(r)
   if(!flat&&!points){
    points=new Float64Array(r.length/2*3)
    for(let i=0,k=0;i<r.length;i+=2){
     const x=r[i]*rad,y=r[i+1]*rad,h=Math.cos(y)
     points[k++]=h*Math.cos(x);points[k++]=h*Math.sin(x);points[k++]=Math.sin(y)
    }
    spherePoints.set(r,points)
   }
   let px,py,pz
   for(let i=0,k=0;i<r.length;i+=2,k+=3){
    let x,y,z
    if(flat){
     x=W/2+R*wrap(r[i]-cx)*rad;y=H/2-R*(r[i+1]-cy)*rad;z=1
    }else{
     const u=points[k],v=points[k+1],n=points[k+2],f=u*cos+v*sin
     x=W/2+R*(v*cos-u*sin);y=H/2-R*(C*n-S*f);z=C*f+S*n
    }
    if(!i||flat&&Math.abs(x-px)>Math.PI*R){
     if(z>=0)brush.moveTo(x,y)
    }else if(z>=0&&pz>=0)brush.lineTo(x,y)
    else if(z>=0||pz>=0){
     const f=pz/(pz-z),u=px+f*(x-px)-W/2,v=py+f*(y-py)-H/2
     const scale=R/(Math.hypot(u,v)||1),ex=W/2+u*scale,ey=H/2+v*scale
     if(z>=0){brush.moveTo(ex,ey);brush.lineTo(x,y)}
     else brush.lineTo(ex,ey)
    }
    px=x;py=y;pz=z
   }
  }
 }
 function boundaries(){
  brush.save();brush.lineJoin='round';brush.lineCap='round'
  if(!flat){brush.beginPath();brush.arc(W/2,H/2,R,0,Math.PI*2);brush.clip()}
  const normal=style.value==='s2cloudless'||layer!=='base'?'#effbff9e':'#214764aa'
  brush.beginPath()
  for(const v of atlas)if(v!==selected)traceLines(v.g||[])
  if(zoom>=1.8)for(const v of rows)traceLines(v.g||[])
  brush.strokeStyle=normal;brush.lineWidth=.85;brush.stroke()
  if(selected?.g){brush.beginPath();traceLines(selected.g);brush.strokeStyle='#ffe9a7';brush.lineWidth=1.6;brush.stroke()}
  if(!extra.world()&&zonePaths&&showZones&&layer==='night'){
   brush.beginPath();traceLines(zonePaths)
   brush.strokeStyle='#8cdbffa6';brush.lineWidth=1.05;brush.stroke()
  }
  brush.restore()
 }
 function locationOf(v){
  if(v.seat)return v.seat.length===4?[v.seat[+en()],...v.seat.slice(2)]:v.seat
  if(Number.isFinite(v.x))return [labels(v),v.x,v.y]
  const [a,b,c,d]=bounds(v.g[0])
  return [labels(v),(a+c)/2,(b+d)/2]
 }
 function tempAt(x,y){
  if(!temps||Math.abs(temps.t-now())>14400)return ''
  const t=temps.data[Math.round((90-y)*2)*721+Math.round((x+180)*2)]
  return t==null||t===255?'':' '+Math.round((t-120)/2)+'°'
 }
 function drawPlace(v,kind){
  const [name,x,y]=locationOf(v),p=screen(x,y)
  if(!p||p[0]<0||p[0]>W||p[1]<0||p[1]>H)return
  const s=v.obs
  if(hits.some(h=>Math.abs(h.p[0]-p[0])<35&&Math.abs(h.p[1]-p[1])<26||
   h.name===name&&Math.hypot(h.p[0]-p[0],h.p[1]-p[1])<130))return
  const cityPop=(kind==='town'||kind==='capital')&&v.p>0?v.p:0
  const text=(name||'').slice(0,26)+(s?(s[5]!=null?' '+s[5]+'°':''):tempAt(x,y))
  const extra=s?.[15]==='Sensor.Community'?(s[14]!=null?s[14]+' %':''):s?.[15]==='DWD'?'DWD'+(s[7]!=null?' · '+s[7]+' km/h':''):s?s[7]!=null?(s[6]?s[6]+(s[6]==='VRB'?'':'°')+' ':'')+s[7]+' km/h':'METAR':format(cityPop).slice(3)
  const w=Math.ceil(Math.max(brush.measureText(text).width,brush.measureText(extra).width))+14,h=extra?35:21
  if(w>W)return
  const a=Math.max(0,Math.min(W-w,p[0]-w/2))
  const positions=[p[1]-h-4,p[1]+4]
  const b=positions.find(y=>y>=0&&y+h<=H&&!(a<controlRight&&y<controlBottom)&&!(a+w>W-50&&y+h>H-90)&&!hits.some(r=>a<r.a+r.w+3&&a+w+3>r.a&&y<r.b+r.h+3&&y+h+3>r.b))
  if(b===undefined)return
  hits.push({a,b,w,h,v,kind,p,name,extra,text})
  if(kind==='model'){
   brush.fillStyle='#061d36b8';brush.beginPath();brush.roundRect(a,b,w,h,7);brush.fill()
   brush.fillStyle='#a5e5ff';brush.fillText(text,a+w/2,b+14);return true
  }
  const community=s?.[15]==='Sensor.Community'
  brush.fillStyle=community?'#62f2b6':s?'#ffcd70':'#71e6ff';brush.beginPath();brush.arc(...p,3,0,Math.PI*2);brush.fill()
  brush.fillStyle=community?'#063e32ee':s?'#392c13ed':'#091a2bde';brush.beginPath();brush.roundRect(a,b,w,h,6);brush.fill()
  brush.fillStyle=community?'#9fffd4':s?'#ffe197':'#fff';brush.fillText(text,a+w/2,b+14)
  if(extra){brush.fillStyle='#cee8fa';brush.fillText(extra,a+w/2,b+28,w-6)}
 }
 // Smaller stations are fetched only at town scale. Keep them out of METAR extremes.
 const localFeeds={dwd:[],community:[]}
 let localCheck=0,localBusy=false,localEnabled=true
 const localScale=()=>localEnabled&&zoom>=6.7
 const legendLocal=ui('localLegend','')
 legendLocal.hidden=true
 id('credit').before(legendLocal)
 function fresh(s,t=now()){
  return t>=s[4]-180&&t-s[4]<(s[15]==='DWD'?5400:s[15]?3600:10800)
 }
 function updateStation(){
  if(!station)return
  const pool=station[15]?(station[15]==='DWD'?localFeeds.dwd:localFeeds.community):obs
  station=pool.find(s=>s[3]===station[3]&&fresh(s))
  showReport()
 }
 async function loadLocal(force=false){
  if(localBusy||document.hidden||!localScale()&&!station?.[15]||!force&&now()-localCheck<600)return
  localBusy=true;localCheck=now()
  await Promise.all(Object.keys(localFeeds).map(async key=>{
   try{
    const rows=await (await request(home+'globe/'+key+'.json')).json()
    localFeeds[key]=rows.filter(s=>Array.isArray(s)&&s.length===16&&Number.isFinite(s[5])&&fresh(s))
   }catch{localCheck=Math.min(localCheck,now()-510)}
  }))
  localBusy=false;updateStation()
  if(!dragging){showList();earthUpdate()}
 }
 function nearby(){
  const t=now(),result=[]
  const reach=2*Math.hypot(W,H)/R/rad
  for(const feed of localScale()?[obs,localFeeds.dwd,localFeeds.community]:[obs]){
   for(const s of feed){
    if(Math.abs(s[2]-cy)>reach||!fresh(s,t))continue
    const d=Math.hypot(wrap(s[1]-cx)*C,s[2]-cy)
    if(d<=reach)result.push({n:s[0],x:s[1],y:s[2],obs:s,d})
   }
  }
  return result.sort((a,b)=>a.d-b.d)
 }
 function localLegendText(){
  const show=visible&&localScale()
  legendLocal.hidden=!show
  if(!show)return
  const label=tr('Gold · DWD / METAR   |   Grün · private Außensensoren (SC), Standort gerundet','Gold · DWD / METAR   |   Green · community sensors (SC), approximate location')
  if(legendLocal.textContent!==label)legendLocal.textContent=label
 }
 // A secondary overlay remains independent of the forecast timeline.
 const extra=(()=>{
  const box=ui('envTools','<select></select><button type="button" hidden></button><span></span><output></output>')
  bar.after(box)
  const [picker,sample,info,detail]=box.children
  const gridViews=document.createElement('div')
  gridViews.hidden=true;box.prepend(gridViews)
  function gridShortcuts(){
   gridViews.replaceChildren()
   gridViews.style.cssText='max-width:100%;line-height:39px;min-width:0'
   for(const [name,x,y,z] of [[tr('Welt','World'),homeLon,homeLat,0],[tr('Europa','Europe'),11,50,1.8],[tr('Nordamerika','North America'),-98,42,1.35],[tr('Südamerika','South America'),-58,-23,1.45],...[ [tr('Afrika','Africa'),20,0,1],[tr('Asien','Asia'),95,35,1]],[tr('Kaukasus','Caucasus'),43,43,2.4],['Japan',137,38,2.4],[tr('Ozeanien','Oceania'),152,-32,1.35]]){
    const button=document.createElement('button')
    button.type='button';button.style.marginRight='3px';button.textContent=name;button.onclick=()=>{focusCode='';detail.textContent='';fly(x,y,z);panel(true)}
    gridViews.append(button)
   }
  }
  const sharedLayers=[['powerFlow','Stromfluss','Power flow'],['oceanMix','Temperatur & Strömung','Temperature & currents'],['currents','Oberflächenströmung','Surface currents'],['sst','Oberflächentemperatur','Surface temperature']]
  const groups=[
   ['Licht & Luft','Light & air',[
    ['lights','Lichtverschmutzung · Nachtlichter','Light pollution · night lights'],
    ['dust','Wüstenstaub','Desert dust'],['pm2_5','Feinstaub PM2,5','Fine particles PM2.5'],['pm10','Feinstaub PM10','Particulate matter PM10']]],
   ['Wasser & Boden','Water & soil',[
    ['W','Pegel · DE','Water level · DE'],['Q','Durchfluss · DE','Discharge · DE'],['WT','Wassertemperatur · DE','Water temperature · DE'],
    ['sea_surface_temperature','Meerestemperatur','Sea temperature'],['ocean_current_velocity','Meeresströmung','Ocean current'],
    ['wave_height','Wellenhöhe','Wave height'],['gws','Grundwasser · Vergleich','Groundwater · percentile'],
    ['rtzsm','Bodenfeuchte · Wurzelzone','Root zone moisture'],['soil_moisture_0_to_1cm','Bodenwasser · 0–1 cm','Soil water · 0–1 cm']]],
   ['Umlaufbahnen','Orbits',[
    ['stations','ISS & Raumstationen','ISS & space stations'],['starlink','Starlink','Starlink'],['weather','Wettersatelliten','Weather satellites'],['gnss','Navigation · GPS & Co.','Navigation · GNSS'],['science','Forschung','Science']]]]
  let key='',data,serial=0,targets=[],message='',view='',sampleAt=0
  const orbit=()=>groups[2][2].some(v=>v[0]===key)
  const gauge=()=>['W','Q','WT'].includes(key)
  const soil=()=>key==='gws'||key==='rtzsm'
  // Country centres denote exchanges, not the physical routing of cables.
  const nodes={qld:[148,-23],nsw:[147,-32],vic:[144,-37],sa1:[137,-33],tas:[147,-42],de:[10,51],fr:[2,46],es:[-4,40],it:[12,43],uk:[-2,53],ie:[-8,53],pt:[-8,39],nl:[5,52],be:[4.5,50.7],at:[14,47.5],ch:[8,47],cz:[15.5,50],sk:[19,49],pl:[19,52],dk:[10,56],no:[9,61],se:[16,61],fi:[26,63],ee:[25,59],lv:[25,57],lt:[24,55],hu:[19,47],ro:[25,46],bg:[25,43],gr:[22,39],si:[14.8,46],hr:[16,45],rs:[21,44],ad:[1.52,42.5],ma:[-6,33],ua:[31,49],tr:[35,39],ba:[18,44],me:[19,42.7],mk:[22,41.6],al:[20,41],md:[28,47],lu:[6,49.8]}
  const ocean=()=>['currents','sst','oceanMix','wave_height'].includes(key)
  const nodeNames={},realm={}
  function region(country,rows){
   for(const [code,x,y,name] of rows){
    nodes[code]=[x,y];nodeNames[code]=name;realm[code]=country
   }
  }
  region('US',[['CAL',-119,36,'California'],['NW',-116,45,'US Northwest'],['SW',-109,34,'US Southwest'],['CENT',-99,39,'US Central'],['MIDW',-90,41,'US Midwest'],['TEX',-99,31,'Texas'],['TEN',-86,35.6,'Tennessee'],['SE',-85,32,'US Southeast'],['FLA',-81.6,28,'Florida'],['CAR',-79,35,'Carolinas'],['MIDA',-77,39,'Mid-Atlantic'],['NY',-75,43,'New York'],['NE',-71,44,'New England'],['MI',-84,43.5,'Michigan'],['MN',-94,46,'Minnesota']])
  region('CA',[['NS',-63,45,'Nova Scotia'],['NL',-57,49,'Newfoundland'],['ON',-84,49,'Ontario'],['MB',-98,53,'Manitoba'],['QC',-72,50,'Québec'],['BC',-124,53,'British Columbia'],['NB',-66,46,'New Brunswick'],['AB',-114,54,'Alberta'],['SK',-106,52,'Saskatchewan']])
  region('AR',[['AR',-63,-34,'Argentina'],['ARCOM',-67,-39,'Comahue'],['ARPAT',-69,-46,'Patagonia'],['ARPBA',-59,-36,'Buenos Aires'],['ARNEA',-59,-27,'NEA'],['ARCUY',-68,-32,'Cuyo'],['ARCEN',-64,-32,'Centro'],['ARNOA',-65,-25,'NOA'],['ARLIT',-60,-32,'Litoral']])
  region('BR',[['BRS',-52,-28,'Sul'],['BRSE',-48,-20,'Sudeste / Centro-Oeste'],['BRNE',-40,-9,'Nordeste'],['BRN',-53,-4,'Norte'],['BRX',-47,-8,'Norte Fictício ∗']])
  region('NZ',[['NZS',171,-43,'South Island'],['NZN',175,-39,'North Island']])
  region('JP',[['JPH',142.5,43.5,'Hokkaidō'],['JPT',140.6,39,'Tōhoku'],['JPC',132.5,34.4,'Chūgoku'],['JPK',130.7,32.8,'Kyūshū']])
  for(const [k,x,y,n] of [['MX',-104,26,'México'],['PY',-58,-23,'Paraguay'],['CL',-71,-33,'Chile'],['UY',-56,-33,'Uruguay']])region(k,[[k,x,y,n]])
  for(const k of ['qld','nsw','tas','vic','sa1'])realm[k]='AU'
  const caption=k=>nodeNames[k]||(k==='sa1'?'SA':k.toUpperCase())
  const gridLabels=[
   ['crossFlow','Grenzüberschreitend','International'],
   ['localFlow','Innerhalb eines Landes','Domestic'],
   ['balanceNow','Nettoimport und -export','Net imports and exports'],
   ['supplyNow','Erzeugung und Last','Generation and load'],
   ['hertz','Netzfrequenz','Grid frequency'],
   ['scope','Datenabdeckung','Coverage']]
  const grid=()=>key==='powerFlow'||gridLabels.some(([k])=>k===key)
  const readings=()=>['balanceNow','supplyNow','hertz','scope'].includes(key)
  const pretty=v=>v.toLocaleString(en()?'en-GB':'de-DE',{maximumFractionDigits:2})
  const clockLabel=t=>date(t)+' Berlin'
  const networkOnly=()=>['highvolt','hvdc','seaPower'].includes(key)
  region('RU',[['RUW',44,55,'Russia · West'],['RUS',89,55,'Siberia'],['RUE',132,49,'Russia · East']])
  for(const [code,x,y,name] of [['GE',43.5,42,'Georgia'],['AZ',47.5,40,'Azerbaijan'],['AM',45,40,'Armenia'],['CN',126,46,'China · Northeast'],['KZ',67,48,'Kazakhstan'],['MNG',104,47,'Mongolia'],['BY',28,54,'Belarus']])region(code,[[code,x,y,name]])
  const nativeGrid=location.hostname==='appassets.androidplatform.net'
  const haGrid=!!id('updateStatus')&&/\/v\d+\.\d+\.\d+\//.test(location.pathname)
  const gridCache='ttn-grid-426'
  const feeds=['REE','Energy-Charts GE','SO UPS','PJM','NYISO','BC Hydro','NS Power','ONS','CAMMESA','IESO','EIA-930','HEPCO','Kyuden','Transpower','Elexon']
  function validReport(r){
   if(!Array.isArray(r)||!Number.isFinite(r[0])||r[0]<=0||r[0]>120||!Array.isArray(r[1])||!Array.isArray(r[2]))return
   const fresh=t=>Number.isFinite(t)&&t<=now()&&now()-t<3600*r[0]
   const lines=r[1].filter(e=>Array.isArray(e)&&nodes[e[0]]&&nodes[e[1]]&&Number.isFinite(e[2])&&fresh(e[3]))
   const stats=r[2].filter(e=>Array.isArray(e)&&nodes[e[0]]&&fresh(e[1]))
   const stamp=Math.max(0,...lines.map(e=>e[3]),...stats.map(e=>e[1]))
   if(stamp)return {stamp,row:[r[0],lines,stats,r[3]]}
  }
  async function directGrid(name){
   const url={ONS:'https://tr.ons.org.br/Content/GetBalancoEnergetico/null',CAMMESA:'https://api.cammesa.com/demanda-svc/demanda/IntercambioCorredoresGeo/','BC Hydro':'https://appassets.androidplatform.net/grid-bc.txt'}[name]
   const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(6000),cache:'no-store'})
   if(!res.ok)throw Error()
   if(name==='BC Hydro'){
    const [date,us,ab]=(await res.text()).trim().split(/[\r\n]+/)[1].split(',')
    const m=date.match(/^(\d+)-(\w+)-(\d+) (\d+):(\d+):(\d+)$/)
    const z=Date.UTC(2000+ +m[3],'JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(m[2])/3,+m[1],+m[4],+m[5],+m[6])
    const fmt=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Vancouver',dateStyle:'short',timeStyle:'medium'})
    const matches=[7,8].map(h=>z+h*3600000).filter(t=>fmt.format(t)===new Date(z).toISOString().slice(0,19).replace('T',' '))
    if(matches.length!==1||!us||!ab)throw Error()
    return [4,[['BC','NW',+us,matches[0]/1000],['BC','AB',+ab,matches[0]/1000]],[],'Android']
   }
   const d=await res.json()
   if(name==='ONS'){
    const t=Date.parse(d.Data)/1000,v=d.intercambio,i=d.internacional
    return [8,[['BRS','BRSE',v.sul_sudeste,t],['BRSE','BRNE',v.sudeste_nordeste,t],['BRSE','BRX',v.sudeste_norteFic,t],['BRN','BRX',v.norte_norteFic,t],['BRX','BRNE',v.norteFic_nordeste,t],['BRS','ARNEA',i.argentina,t],['BRS','UY',i.uruguai,t],['PY','BRS',i.paraguai,t]],
     ['sul','sudesteECentroOeste','norte','nordeste'].map((k,j)=>[['BRS','BRSE','BRN','BRNE'][j],t,d[k].geracao.total,d[k].cargaVerificada]),'direct']
   }
   const angles={'COM-PAT':270,'PBA-COM':225,'PBA-LIT':90,'CUY-COM':315,'CEN-CUY':225,'LIT-CEN':225,'PBA-CEN':135,'CEN-COM':270,'CEN-NOA':135,'CUY-NOA':45,'LIT-NEA':45,'NEA-NOA':180,'LIT-NOA':135,'ARG-CHI':180,'ARG-PAR':45,'ARG-URU':0,'ARG-BRA':45}
   const aliases={ARG:'AR',CHI:'CL',PAR:'PY',URU:'UY',BRA:'BRS'}
   const lines=[]
   for(const {properties:p} of d.features){
    if(!Object.hasOwn(angles,p.nombre)||!/^flecha\d+$/.test(p.url)||!String(p.text??'').trim())continue
    const [a,b]=p.nombre.split('-').map(x=>aliases[x]||'AR'+x),diff=(360+Number(p.url.slice(6))-angles[p.nombre])%360
    if(diff===0||diff===180)lines.push([b==='BRS'?'ARNEA':a,b,Number(p.text)*(diff?-1:1),Date.parse(p.fecha.replace(/([+-]\d\d)(\d\d)$/,'$1:$2'))/1000])
   }
   return [8,lines,[],'direct']
  }
  // Keyless Grid Monitor, UTC hour ending. Ignore regional totals and imputations.
  async function eiaDirect(){
   const zones={"AECI": "MIDW", "AESO": "CAN", "AVA": "NW", "AVRN": "NW", "AZPS": "SW", "BANC": "CAL", "BCHA": "CAN", "BHBA": "NW", "BPAT": "NW", "CEN": "MEX", "CHPD": "NW", "CISO": "CAL", "CPLE": "CAR", "CPLW": "CAR", "DEAA": "SW", "DOPD": "NW", "DUK": "CAR", "EPE": "SW", "ERCO": "TEX", "FMPP": "FLA", "FPC": "FLA", "FPL": "FLA", "GCPD": "NW", "GRID": "NW", "GVL": "FLA", "GWA": "NW", "HQT": "CAN", "HST": "FLA", "IESO": "CAN", "IID": "CAL", "IPCO": "NW", "ISNE": "NE", "JEA": "FLA", "LDWP": "CAL", "LGEE": "MIDW", "MHEB": "CAN", "MISO": "MIDW", "NBSO": "CAN", "NEVP": "NW", "NWMT": "NW", "NYIS": "NY", "PACE": "NW", "PACW": "NW", "PGE": "NW", "PJM": "MIDA", "PNM": "SW", "PSCO": "NW", "PSEI": "NW", "SC": "CAR", "SCEG": "CAR", "SCL": "NW", "SEC": "FLA", "SEPA": "SE", "SIKE": "MIDW", "SOCO": "SE", "SPA": "CENT", "SPC": "CAN", "SRP": "SW", "SWPP": "CENT", "SWPW": "NW", "TAL": "FLA", "TEC": "FLA", "TEPC": "SW", "TIDC": "CAL", "TPWR": "NW", "TVA": "TEN", "WALC": "SW", "YAD": "CAR"},canada={"BCHA": "BC", "MHEB": "MB", "SPC": "SK", "HQT": "QC", "NBSO": "NB", "AESO": "AB"}
   const day=t=>new Date(t*1000).toISOString().slice(0,10).replace(/(\d{4})-(\d\d)-(\d\d)/,'$2$3$1')
   const t=now()
   const url='https://www.eia.gov/electricity/930-api/interchange/data?start='+day(t-172800)+'&end='+day(t)+'&limit=25000'
   const res=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:AbortSignal.timeout(25000)})
   if(!res.ok)throw Error()
   const {data,totalCount}=await res.json()
   if(!Array.isArray(data)||data.length!==Number(totalCount)||data.length>25000)throw Error()
   const hours=new Map()
   for(const {RESPONDENT_ID:x,TO_RESPONDENT_ID:y,TIMESTAMP_:date,REPORTED_VAL:v} of data){
    const a=zones[x],b=zones[y]==='CAN'?canada[y]:zones[y]==='MEX'?'MX':zones[y]
    if(!a||!b||a===b||a==='CAN'||a==='MEX'||!Number.isFinite(v))continue
    const m=/^(\d\d)\/(\d\d)\/(\d{4}) (\d\d):00:00$/.exec(date)
    if(!m)continue
    const stamp=Date.UTC(+m[3],m[1]-1,+m[2],+m[4])/1000
    if(stamp>t||stamp<t-432000)continue
    if(!hours.has(stamp))hours.set(stamp,new Map())
    const pairs=hours.get(stamp),pair=[x,y].sort().join('/')
    if(!pairs.has(pair))pairs.set(pair,a<b?[a,b,v]:[b,a,-v])
   }
   const min=Math.max(30,Math.ceil(.95*Math.max(...Array.from(hours.values(),h=>h.size))))
   const stamp=Math.max(...Array.from(hours.keys()).filter(h=>hours.get(h).size>=min))
   if(!Number.isFinite(stamp))throw Error()
   const sums=new Map()
   for(const [a,b,v] of hours.get(stamp).values()){
    const k=a+'/'+b
    sums.set(k,(sums.get(k)||0)+v)
   }
   return [120,Array.from(sums,([k,v])=>[...k.split('/'),v,stamp]),[],nativeGrid?'Android':'direct']
  }
  let eiaNext=0
  function supplementEIA(reports,status){
   const name='EIA-930',current=validReport(reports[name]),route=status.find(s=>s[0]===name)?.[2]
   if(current&&['Monitor','API','HA'].includes(route)&&now()-current.stamp<48*3600)return
   try{eiaNext=Math.max(eiaNext,Math.min(now()+3600,Number(localStorage.getItem('ttn-eia-next'))||0))}catch{}
   if(now()<eiaNext)return
   function delay(s){
    eiaNext=now()+s
    try{localStorage.setItem('ttn-eia-next',String(eiaNext))}catch{}
   }
   delay(900)
   eiaDirect().then(row=>{
    const incoming=validReport(row)
    if(!incoming)throw Error()
    delay(3600)
    if(current&&incoming.stamp<current.stamp)return
    reports[name]=incoming.row
    const info=[name,incoming.stamp,row[3],120]
    status.splice(status.findIndex(s=>s[0]===name),1,info)
    try{
     const db=JSON.parse(localStorage.getItem(gridCache))
     if(db&&!(validReport(db.reports[name])?.stamp>incoming.stamp)){
      db.reports[name]=incoming.row;db.status=status
      localStorage.setItem(gridCache,JSON.stringify(db))
     }
    }catch{}
    window.dispatchEvent(new CustomEvent('gridstatus',{detail:[info]}))
    if(grid()&&document.body.contains(menu)&&(!current||incoming.stamp>current.stamp))load()
   }).catch(()=>window.dispatchEvent(new Event('eiafailure')))
  }
  let pendingGrid,gridChecked=0
  async function collectGrid(){
   const readGrid=file=>request(file).then(r=>r.json()).catch(()=>({}))
   let old={}
   try{old=JSON.parse(localStorage.getItem(gridCache))||{}}catch{}
   const [base,remote,local,euLocal]=await Promise.all([readGrid(home+'globe/flows.json'),readGrid(home+'globe/global.json'),haGrid?readGrid('../grid-local.json'):{},haGrid?readGrid('../europa.json'):{}])
   const merged={},reports={},status=[]
   for(const db of [old.base,euLocal,base])for(const [k,v] of Object.entries(db||{})){
    if(k==='_stats'&&Array.isArray(v)){merged[k]=v;continue}
    if(nodes[k]&&Array.isArray(v?.f)&&v.f[1]&&Number.isFinite(v.f[0])&&v.f[0]<=now()&&now()-v.f[0]<28800&&v.f[0]>=(merged[k]?.f[0]||0))merged[k]={f:v.f}
   }
   for(const [name,au] of [['Energy-Charts',false],['AEMO',true]]){
    const rows=edges(merged).filter(e=>(realm[e.a]==='AU')===au)
    const active=edges(base||{}).filter(e=>(realm[e.a]==='AU')===au)
    status.push([name,Math.max(0,...rows.map(e=>e.t)),active.length?'GitHub':'cache',8])
   }
   const direct=['ONS','CAMMESA',...(nativeGrid?['BC Hydro']:[])]
   status.push(...await Promise.all(feeds.map(async name=>{
    let best,route='—'
    function use(row,via){
     const x=validReport(row)
     if(x&&(!best||x.stamp>=best.stamp)){best=x;route=via}
    }
    use(old.reports?.[name],'cache')
    use(remote?.[name],remote?.[name]?.[3]||'GitHub')
    use(local?.[name],'HA')
    if(direct.includes(name)&&(!best||now()-best.stamp>1800||route==='error'||route==='cache')){
     try{use(await directGrid(name),nativeGrid?'Android':'direct')}catch{}
    }
    if(best)reports[name]=best.row
    return [name,best?.stamp||0,route,best?.row[0]||0]
   })))
   try{localStorage.setItem(gridCache,JSON.stringify({base:merged,reports,status}))}catch{}
   window.dispatchEvent(new CustomEvent('gridstatus',{detail:status}))
   supplementEIA(reports,status)
   return [merged,reports]
  }
  function hybridGrid(){
   if(!pendingGrid||now()-gridChecked>180){
    gridChecked=now();pendingGrid=collectGrid().catch(e=>{pendingGrid=null;throw e})
   }
   return pendingGrid
  }
  // Layout in CSS pixels. A short leader keeps displaced values tied to their anchor.
  let tags=[],outputs=new Map(),atlasIndex,atlasSource
  function countryName(code){
   if(atlasSource!==atlas){atlasSource=atlas;atlasIndex=new Map(atlas.map(v=>[v.c,v]))}
   const v=atlasIndex.get(code.toLowerCase())
   return v?labels(v):''
  }
  function fullName(code){
   return (['AM','AZ','BY','KZ','GE','PY','UY','CL','MX'].includes(code)?countryName(code):'')||nodeNames[code]||countryName(code)||caption(code)
  }
  function power(v){
   return (Math.abs(v)>=100?Math.round(v).toLocaleString(en()?'en-GB':'de-DE'):Math.abs(v)<.01&&v!==0?'<0.01':pretty(v))+' MW'
  }
  const side=id('wdetail'),facts=ui('layerFacts','')
  side.prepend(facts)
  let focusCode='',panelKey='',panelData,panelTimer
  function panel(force=false){
   const on=!!key
   side.classList.toggle('context',on)
   if(!on){panelKey='';side.scrollTop=0;return}
   const sig=[key,en(),focusCode,detail.textContent,atlas.length,grid()?[Math.round(cx/20),Math.round(cy/20),zoom.toFixed(1)]:[Math.round(cx),Math.round(cy),zoom.toFixed(2),flat]].join('|')
   if(!force&&sig===panelKey&&panelData===data)return
   if(facts.contains(document.activeElement)&&document.activeElement.tagName==='SELECT'&&!force)return
   const same=panelKey.split('|')[0]===key
   panelKey=sig;panelData=data
   const saved=same?side.scrollTop:0
   const scroll=same?facts.querySelector('.values')?.scrollTop:0
   const opened=same&&facts.querySelector('details')?.open
   facts.replaceChildren()
   function el(parent,tag,text){
    const e=document.createElement(tag);if(text!=null)e.textContent=text;parent.append(e);return e
   }
   function card(title){
    const e=el(facts,'section');el(e,'h2',title);return e
   }
   function item(parent,name,value,note,handler){
    const e=el(parent,handler?'button':'div');e.className='fact'
    el(e,'span',name);if(value)el(e,'b',value);if(note)el(e,'small',note)
    if(handler){e.type='button';e.onclick=handler}
    return e
   }
   const title=isInfra()&&filters[infraKey()]&&!key.includes(':')?infraDefs[infraKey()].slice(0,2):extra.names.get(key)
   const head=card(title?tr(...title):id('worldTitle').textContent)
   if(detail.textContent)el(head,'p',detail.textContent)
   if(!data){el(head,'small',message||tr('Lade …','Loading …'));return}
   const inView=(x,y)=>{const p=screen(x,y);return p&&p[0]>=0&&p[0]<=W&&p[1]>=0&&p[1]<=H}
   const list=el(head,'div');list.className='values'
   if(grid()){
    if(!readings()){
     const rows=data.filter(r=>r.until>now()&&(!focusCode||r.a===focusCode||r.b===focusCode))
     const visible=r=>inView(...nodes[r.a])&&inView(...nodes[r.b])
     rows.sort((a,b)=>Number(visible(b))-Number(visible(a))||b.w-a.w)
     let group
     el(head,'small',tr('Pfeil = Nettofluss · ⚡ = Erzeugung des Gebiets · Zeiten in Berlin','Arrow = net flow · ⚡ = area generation · Berlin time'))
     for(const r of rows){
      if(group!==visible(r)){
       group=visible(r)
       el(list,'strong',group?tr('Im Kartenausschnitt','In view'):tr('Weitere Verbindungen','Other transfers'))
      }
      const label=fullName(r.a)+' → '+fullName(r.b)
      item(list,label,power(r.w*1000),r.provider+' · '+date(r.t),()=>{
       const [x,y]=nodes[r.a],[u,v]=nodes[r.b]
       detail.textContent=label+' · '+power(r.w*1000)+' · '+r.provider+' · '+clockLabel(r.t)
       fly(wrap(x+wrap(u-x)/2),(y+v)/2,Math.min(5,Math.max(1.3,Math.log2(52/Math.max(1,Math.abs(wrap(u-x)),Math.abs(v-y))))))
      })
     }
     if(!rows.length)el(list,'small',tr('Keine gemeldeten Verbindungen','No reported transfers'))
    }else{
     for(const r of data){
      if(r.items.some(i=>i.until<=now()))continue
      const value=key==='scope'?String(r.items.length):key==='balanceNow'?(r.net>0?'+':'')+power(r.net):r.items[0].label
      item(list,fullName(r.code),value,key==='scope'||key==='balanceNow'?tr('Älteste Messung ','Oldest sample ')+date(Math.min(...r.items.map(i=>i.t))):r.items.map(i=>i.label+' · '+i.source+' · '+date(i.t)).join(' / '),()=>{detail.textContent=fullName(r.code)+' · '+r.items.map(i=>i.label+' · '+i.source+' · '+clockLabel(i.t)).join(' | ');fly(...nodes[r.code],2)})
     }
    }
    const box=card(tr('Netzdaten nach Gebiet','Regional grid data'))
    const select=el(box,'select')
    select.ariaLabel=tr('Gebiet auswählen','Choose area')
    select.append(new Option(tr('Welt · alle Verbindungen','World · all links'),''))
    const codes=new Set([...outputs.keys(),...Object.keys(regional).filter(k=>nodes[k])])
    for(const entry of data)for(const code of [entry.code,entry.a,entry.b])if(code)codes.add(code)
    for(const code of [...codes].sort((a,b)=>fullName(a).localeCompare(fullName(b))))select.append(new Option(fullName(code),code))
    select.value=focusCode
    select.onchange=()=>{focusCode=select.value;detail.textContent='';if(focusCode)fly(...nodes[focusCode],2.2);else fly(homeLon,homeLat,0);panel(true)}
    facts.prepend(box)
    const code=focusCode||'de',reg=regional[code]||{},gen=reg.g,load=reg.l,price=reg.p?.find(r=>r[0]<=now()&&now()<r[1])
    const fresh=t=>t<=now()&&now()-t<28800
    const g=outputs.get(code)
    if(!focusCode)el(box,'small',tr('Deutschland im Überblick','Germany at a glance'))
    if(g&&g.until>now())item(box,tr('Erzeugung','Generation'),power(g.mw),g.source+' · '+clockLabel(g.t))
    if(load&&fresh(load[0]))item(box,tr('Netzlast','Demand'),power(load[1]*1000),clockLabel(load[0]))
    if(code==='de'&&(!load||!fresh(load[0]))&&german.gen?.v?.length){
     const [t,mw]=german.gen.v.at(-1)
     if(fresh(t))item(box,tr('Netzlast','Demand'),power(mw*1000),clockLabel(t))
    }
    if(price)item(box,tr('Börsenpreis','Spot price'),pretty(price[2])+' ct/kWh',date(price[0])+' – '+date(price[1]))
    if(gen&&fresh(gen[0])){
     const mix=el(box,'details');mix.open=!!opened
     el(mix,'summary',tr('Strommix','Energy mix')+' · '+pretty(gen[2])+' % '+tr('erneuerbar','renewable'))
     const fuels=tr('Wind|Solar|Wasser|Biomasse|Kernkraft|Erdgas|Kohle|Speicher|Sonstige','Wind|Solar|Hydro|Biomass|Nuclear|Gas|Coal|Storage|Other').split('|')
     gen[1].forEach((v,i)=>item(mix,fuels[i],power(v*1000)))
     el(mix,'small','Energy-Charts · '+clockLabel(gen[0]))
    }
    if(highlights.nuclear?.length&&now()-highlights.nuclear[0][2]<14400){
     const n=card(tr('Kernkraft · Ontario','Nuclear power · Ontario'))
     for(const [plant,mw,t] of highlights.nuclear)item(n,plant,power(mw),'IESO · '+clockLabel(t))
    }
    if(highlights.pumps?.length&&now()-highlights.pumps[0]<14400){
     const [t,values]=highlights.pumps,n=card(tr('Pumpspeicher · Einspeisung','Pumped storage · Generation'))
     el(n,'small','Energy-Charts · '+clockLabel(t))
     for(const [k,v] of values)item(n,fullName(k),power(v))
    }
    if(!readings()){
     const out=card(tr('Erzeugung nach Gebiet','Generation by area'))
     const values=el(out,'div');values.className='values'
     for(const [code,row] of [...outputs].sort((a,b)=>b[1].mw-a[1].mw)){
      if(row.until>now())item(values,fullName(code),power(row.mw),row.source+' · '+date(row.t),()=>{focusCode=code;detail.textContent='';fly(...nodes[code],2.1);panel(true);side.scrollTop=0})
     }
    }
   }else if(isInfra()){
    el(head,'small',data.text)
    if(data.points.length){
     const rows=data.points.filter(r=>inView(r[0],r[1]))
     el(list,'small',rows.length.toLocaleString()+' '+tr('im Ausschnitt · bis zu 60 Einträge','in view · up to 60 entries'))
     for(const r of rows.slice(0,60))item(list,r[2],null,describe(r).split(' · ').slice(1).join(' · '),()=>pinSite(r,true))
    }else{
     const lines=[...new Set(targets.map(t=>t.desc).filter(Boolean))]
     for(const name of lines.slice(0,40))item(list,name)
     if(!lines.length)el(list,'small',tr('Keine benannten Abschnitte im Ausschnitt','No named segments in view'))
    }
   }else if(key==='lights'){
    el(head,'p',tr('Nächtliche Lichtquellen aus Satellitenaufnahmen von 2012. Die Helligkeit zeigt keine aktuelle Messung am Boden.','Night lights from 2012 satellite images. Brightness is not a current ground measurement.'))
    el(head,'small',message)
   }else if(orbit()){
    el(head,'small',message)
    for(const [i,row] of data.meta[2].entries()){
     const pt=position(data,i)
     if(!pt||!inView(...pt))continue
     item(list,row[0],null,'NORAD '+row[1]+' · '+coord(...pt),()=>{focused=i;fly(...pt,1.4)})
     if(list.children.length>=40)break
    }
   }else if(ocean()||soil()){
    const seaData=ocean()?sea(cx,cy):null
    el(head,'small',message)
    el(list,'small',tr('Kartenmitte · ','Map centre · ')+coord(cx,cy))
    if(seaData&&key==='wave_height')item(list,tr('Signifikante Wellenhöhe','Significant wave height'),pretty(seaData[0])+' m')
    else if(seaData){
     item(list,tr('Wassertemperatur','Water temperature'),pretty(seaData[0])+' °C')
     item(list,tr('Strömung','Current'),pretty(Math.hypot(seaData[1],seaData[2]))+' m/s')
    }else if(soil()&&percentile(cx,cy)<=100)item(list,tr('Perzentil','Percentile'),String(percentile(cx,cy)))
    else el(list,'p',tr('Karte für Messwerte antippen','Tap the map for values'))
   }else if(Array.isArray(data)){
    el(head,'small',message)
    for(const v of data.filter(v=>inView(v.x,v.y)).slice(0,50))item(list,v.desc,null,null,()=>fly(v.x,v.y,6))
   }
   if(scroll)list.scrollTop=scroll
   side.scrollTop=saved
  }
  new MutationObserver(()=>panel()).observe(detail,{childList:true})
  function syncPanel(){
   if(!key||dragging||panelTimer||spinning&&panelData===data)return
   panelTimer=setTimeout(()=>{panelTimer=0;if(!dragging&&key)panel()},550)
  }
  function mapLabels(){
   if(!visible||dragging)return
   const small=W<520,limit=Math.max(5,Math.min(75,Math.floor(W*H/(small?12500:16500))))
   const fg='#ecf7ff',mint='#78f2bd',cyan='#93dcff'
   const boxes=[[0,0,controlRight,controlBottom],[W-56,H-107,W,H]]
   const inside=(x,y)=>x>=2&&x<=W-2&&y>=2&&y<=H-2
   const taken=(a,b,c,d)=>boxes.some(([l,t,r,h])=>a<r+3&&c>l-3&&b<h+3&&d>t-3)
   brush.save();brush.textAlign='center';brush.textBaseline='middle'
   brush.font='600 '+(small?10:12)+'px system-ui'
   const line=small?13:15
   function tag(x,y,title,value,color,desc,offset=5,point=null){
    if(!title||!inside(x,y)||tags.length>=limit)return false
    const w=Math.ceil(Math.max(brush.measureText(title).width,value?brush.measureText(value).width:0))+10
    const h=(value?2:1)*line+5
    const gap=offset+3
    for(const [dx,dy] of [[0,-1],[0,1],[1,0],[-1,0],[1,-1],[-1,1],[-1,-1],[1,1],...(grid()&&!readings()?[[0,-2],[0,2],[1,2],[-1,-2],[1,-2],[-1,2]]:[])]){
     const u=Math.round(x+dx*(w/2+gap)),v=Math.round(y+dy*(h/2+gap))
     const a=u-w/2,b=v-h/2,c=a+w,d=b+h
     if(a<3||c>W-3||b<3||d>H-3||taken(a,b,c,d))continue
     if(!flat&&Math.hypot(u-W/2,v-H/2)>R+3)continue
     boxes.push([a,b,c,d])
     tags.push({a,b,c,d,desc,point})
     brush.strokeStyle=color;brush.lineWidth=1;brush.beginPath();brush.moveTo(x,y)
     brush.lineTo(Math.max(a+3,Math.min(c-3,x)),Math.max(b+3,Math.min(d-3,y)));brush.stroke()
     brush.fillStyle='#061728ec';brush.beginPath();brush.roundRect(a,b,w,h,5);brush.fill()
     brush.strokeStyle='#bdddf055';brush.stroke()
     brush.fillStyle=fg;brush.fillText(title,u,v-(value?line/2:0))
     if(value){brush.fillStyle=color;brush.fillText(value,u,v+line/2)}
     return true
    }
    return false
   }
   function dot(x,y,color){
    brush.fillStyle=color;brush.strokeStyle='#04121e';brush.lineWidth=1.2
    brush.beginPath();brush.arc(x,y,3.5,0,7);brush.fill();brush.stroke()
   }
   if(!data){brush.restore();return}
   if(grid()&&!readings()){
    const points=new Map()
    for(const {a,b} of data)for(const k of [a,b])points.set(k,true)
    if(key==='powerFlow')for(const k of outputs.keys())points.set(k,true)
    const list=[]
    for(const k of points.keys()){
     const p=screen(...nodes[k])
     if(!p||!inside(...p))continue
     const [x,y]=p,g=outputs.get(k),has=g&&g.until>now()
     const name=fullName(k)
     const value=has?power(g.mw):''
     const desc=has?[name,tr('Erzeugung','Generation')+' '+value,g.source,clockLabel(g.t)].join(' · '):name
     list.push({x,y,name,value,desc,rank:(k===focusCode||!focusCode&&k==='de'?1e6:0)+(has?g.mw:0)})
     if(R>850)boxes.push([x-3,y-3,x+3,y+3])
     dot(x,y,has?mint:cyan)
    }
    list.sort((a,b)=>b.rank-a.rank)
    const links=targets.filter(t=>inside(t.x,t.y))
    function node(t){
     if(t)tag(t.x,t.y,t.name,t.value?'⚡ '+t.value:'',mint,t.desc)
    }
    function link(t){
     if(t)tag(t.x,t.y,t.route,t.mw,t.color,t.desc,3)
    }
    for(let i=0;i<Math.max(list.length,links.length)&&tags.length<limit;i++){
     if(i%2){link(links[i]);node(list[i])}else{node(list[i]);link(links[i])}
    }
    for(const t of list)tags.push({a:t.x-6,b:t.y-6,c:t.x+6,d:t.y+6,desc:t.desc,dot:true})
   }else if(readings()){
    for(const t of targets)boxes.push([t.x-t.r,t.y-10,t.x+t.r,t.y+10])
    for(const t of targets)tag(t.x,t.y,fullName(t.code),'',cyan,t.desc,10)
   }else if(isInfra()&&data?.points.length){
    for(const t of targets)boxes.push([t.x-t.r,t.y-t.r,t.x+t.r,t.y+t.r])
    for(const t of targets){
     if(tags.length>=limit)break
     const r=t.pt
     if(t.rows.length!==1){
      if(['plants','mastr'].includes(data.name)){
       const sum=t.rows.reduce((a,r)=>a+(Number.isFinite(r[5])?r[5]:0),0)
       if(sum>0)tag(t.x,t.y,tr('Nennleistung','Rated power'),power(sum),data.color,tr('Gruppe · ','Group · ')+t.rows.length+' · '+power(sum),t.r)
      }
      continue
     }
     if(!r[2]||r[2]==='OSM')continue
     const name=String(r[2]).split(' · ')[0],note=String(r[3]||'')
     const value=key==='annual'?pretty(r[5])+' TWh · '+note:
      ['plants','mastr'].includes(data.name)&&Number.isFinite(r[5])?tr('Nennl. ','Rated ')+power(r[5]):
      note.split(' · ').find(s=>/MW|kW|m³|km\/h| kn/.test(s))||''
     tag(t.x,t.y,name.length>20?name.slice(0,19)+'…':name,value,data.color,describe(r),t.r,r)
    }
   }else if(isInfra()&&data?.paths.length){
    const used=new Set()
    for(const t of targets){
     if(tags.length>=Math.ceil(limit/2))break
     if(!used.has(t.desc)&&tag(t.x,t.y,String(t.desc).slice(0,24),'',cyan,t.desc,2))used.add(t.desc)
    }
   }else if(!world()){
    for(const t of targets)boxes.push([t.x-t.r,t.y-10,t.x+t.r,t.y+10])
    if(orbit()||gauge())for(const t of targets){
     if(t.n===1&&!t.iss)tag(t.x,t.y,t.desc.split(' · ')[0].slice(0,20),'',cyan,t.desc,10)
     if(tags.length>=limit/2)break
    }
   }
   // Add geographic context even where there are no live measurements.
   if(!orbit()&&tags.length<limit){
    const maxGeo=Math.max(2,Math.floor(limit*(grid()?.4:.7)))
    let count=0
    for(const v of atlas){
     if(count>=maxGeo||tags.length>=limit)break
     if(!v.seat||grid()&&nodes[v.c])continue
     const p=screen(...(nodes[v.c]||locationOf(v).slice(1)))
     if(!p||!inside(...p))continue
     const name=labels(v)
     if(tag(...p,name,'',cyan,'',1))count++
    }
   }
   brush.restore()
  }
  function combined(base,reports){
   outputs=new Map()
   const links=new Map(),values=new Map()
   function add(a,b,mw,t,provider,hours){
    if(!nodes[a]||!nodes[b]||!Number.isFinite(mw)||!Number.isFinite(t)||t>now()||now()-t>=hours*3600)return
    const id=[a,b].sort().join('/')
    if(links.has(id)&&links.get(id).t>=t)return
    if(mw<0)[a,b]=[b,a]
    links.set(id,{a,b,t,w:Math.abs(mw)/1000,provider,until:t+hours*3600,internal:(realm[a]||a)===(realm[b]||b)})
   }
   for(const e of edges(base))add(e.a,e.b,e.w*1000,e.t,realm[e.a]==='AU'?'AEMO':'Energy-Charts',8)
   function meter(code){
    if(!values.has(code))values.set(code,{code,items:[],net:0})
    return values.get(code)
   }
   const sources={...reports,'Energy-Charts':[8,[],base._stats||[]]}
   for(const [source,[hours,lines,stats]] of Object.entries(sources)){
    for(const [a,b,v,t] of lines)add(a,b,v,t,source,hours)
    for(const [code,t,generation,load,hz] of stats){
     if(!nodes[code]||t>now()||now()-t>=hours*3600)continue
     const item={t,source,until:t+hours*3600}
     if(Number.isFinite(generation)&&t>(outputs.get(code)?.t||0))outputs.set(code,{...item,mw:generation})
     if(key==='hertz'&&Number.isFinite(hz))meter(code).items.push({...item,label:hz.toFixed(3)+' Hz'})
     if(key==='supplyNow'){
      if(Number.isFinite(generation))meter(code).items.push({...item,label:tr('Erzeugung ','Generation ')+pretty(generation)+' MW'})
      if(Number.isFinite(load))meter(code).items.push({...item,label:tr('Last ','Load ')+pretty(load)+' MW'})
     }
    }
   }
   const all=[...links.values()].sort((a,b)=>b.w-a.w)
   if(!readings())return all.filter(e=>e.w>0&&(key==='powerFlow'||(key==='localFlow')===e.internal))
   if(key==='scope'||key==='balanceNow')for(const e of all){
    for(const [code,other,v] of [[e.a,e.b,-e.w],[e.b,e.a,e.w]]){
     const m=meter(code)
     m.net+=v*1000
     m.items.push({source:e.provider,t:e.t,until:e.until,label:caption(other)+' '+(v>0?'+':'')+pretty(v*1000)+' MW'})
    }
   }
   return [...values.values()]
  }
  function drawMeters(ms){
   brush.textAlign='center';brush.textBaseline='middle';brush.font='bold 11px system-ui'
   for(const m of data){
    const p=screen(...nodes[m.code])
    if(!p||m.items.some(x=>x.until<=now()))continue
    const [x,y]=p
    if(x<0||x>W||y<0||y>H)continue
    const t=Math.min(...m.items.map(i=>i.t)),balance=key==='balanceNow'
    const color=balance?(m.net>0?'#62d9fc':m.net<0?'#ffbf6a':'#dfe5ec'):now()-t>=3600?'#d2afff':'#ffd36e'
    const net=(m.net>0?'+':'')+pretty(m.net)+' MW'
    const tag=key==='hertz'?m.items[0].label:balance?net:key==='scope'?String(m.items.length):m.code.toUpperCase()
    const r=6+brush.measureText(tag).width/2
    if(targets.some(b=>Math.abs(b.x-x)<r+b.r+2&&Math.abs(b.y-y)<23))continue
    if(anim){
     const f=(ms/2300+Math.abs(nodes[m.code][0]))%1
     brush.globalAlpha=.5*(1-f);brush.strokeStyle=color;brush.beginPath();brush.arc(x,y,r+f*10,0,7);brush.stroke();brush.globalAlpha=1
    }
    brush.fillStyle='#061728ed';brush.strokeStyle=color;brush.lineWidth=1.3
    brush.beginPath();brush.roundRect(x-r,y-10,r*2,20,7);brush.fill();brush.stroke()
    brush.fillStyle=color;brush.fillText(tag,x,y)
    const desc=[fullName(m.code),balance?net:'',...m.items.map(i=>i.label+' · '+i.source+' · '+clockLabel(i.t))].filter(Boolean).join(' | ')
    targets.push({x,y,r,desc,code:m.code})
   }
  }

  // Each selection loads a single dataset. Keep related filters local.
  const infraDefs={
   highvolt:['Hochspannung ≥ 220 kV','Transmission ≥ 220 kV','#8cd8ff'],
   hvdc:['Gleichstrom ≥ 220 kV','HVDC ≥ 220 kV','#ea9bff'],
   seaPower:['Seekabel ≥ 220 kV','Subsea cables ≥ 220 kV','#69ffe3'],
   switchyards:['Umspannwerke','Substations','#9fe8ff'],
   annual:['Jahresbilanz je Land','Annual country data','#96eac8'],
   plants:['Kraftwerke weltweit','World power plants','#ffcf69'],
   mastr:['Deutschland ≥ 1 MW','Germany ≥ 1 MW','#ffdf84',10,51,3.2],
   waterworks:['Wasserkraft · Europa','Hydropower · Europe','#62deff',9,48,1.8],
   gasstores:['Gas · Europa','Gas · Europe','#f2a4ff',11,50,1.8],
   PipeSegments:['Gasleitungen · Europa','Gas pipelines · Europe','#e591ff',12,49,1.8],
   ev:['Ladenetz · DE','Charging · DE','#89ffc2',10,51,3.3],
   roads:['Fernstraßen','Major roads','#ffb96a'],
   railroads:['Schienennetz','Rail network','#82f3de'],
   railStops:['Bahnstationen · Europa','Rail stations · Europe','#89f2c5',9,49,2],
   trains:['Zugpositionen · Finnland','Train positions · Finland','#fff08a',25,62,3.3],
   ports:['Seehäfen','Ports','#5ce5ff'],
   seanet:['Seewege','Shipping lanes','#61dcff'],
   ships:['Schiffspositionen · Ostsee','AIS · Baltic Sea','#9befff',23,60,3.3],
   rivers:['Flüsse','Rivers','#5ab9ff'],
   airports:['Flughäfen','Airports','#e4d7ff'],
   flights:['Flugrouten · 2014','Flight routes · 2014','#b0c6ff']
  }
  const filters={
   plants:[['Solar','Solar'],['Wind','Wind'],['Gas','Erdgas'],['Biomass','Biomasse'],['Coal','Kohle'],['Oil','Öl'],['Nuclear','Kernkraft'],['Hydro','Wasserkraft'],['Geothermal','Geothermie'],['Waste','Abfall'],['Storage','Speicher weltweit (WRI)','Storage worldwide (WRI)'],['Other','Sonstige'],['Cogeneration','Kraft-Wärme-Kopplung'],['Petcoke','Petrolkoks'],['Wave and Tidal','Wellen und Gezeiten']],
   mastr:[['bat','Batteriespeicher','Batteries'],['pump','Pumpspeicher','Pumped storage'],['bio','Biomasse','Biomass'],['wind','Wind','Wind'],['gas','Gas','Gas'],['ground','Freiflächen-PV','Solar parks'],['pv','Gebäude- und sonstige PV','Other solar'],['hydro','Wasserkraft','Hydro'],['coal','Kohle','Coal'],['fuel','Verbrennung','Combustion'],['other','Sonstige','Other']],
   waterworks:[['HPHS','Pumpspeicher','Pumped storage'],['HDAM','Speicherkraftwerke','Reservoirs'],['HROR','Laufwasser','Run of river']],
   gasstores:[['Storages','Gasspeicher','Gas storage'],['LNGs','LNG-Terminals','LNG terminals']],
   ev:[['fast','Schnellladen','Fast charging'],['normal','Normalladen','Standard charging']]
  }
  const infraNames=[]
  for(const [k,[de,eng]] of Object.entries(infraDefs)){
   infraNames.push([k,filters[k]?'Alle':de,filters[k]?'All':eng])
   for(const [v,a,b] of filters[k]||[])infraNames.push([k+':'+v,a,b||v])
  }
  const infraKey=()=>key.split(':')[0],isInfra=()=>Object.hasOwn(infraDefs,infraKey())
  const infraMenu=k=>filters[k]?[k+'Group',...infraDefs[k].slice(0,2),[k,...filters[k].map(a=>k+':'+a[0])]]:k
  const infraUI=ui('infraUI','<input type="search" maxlength="80"><select hidden></select><button type="button"></button><a target="_blank" rel="noopener" href="https://github.com/starbase64/TTN-Stromnetz-Live-HA#infrastruktur-auf-dem-weltglobus"></a>')
  box.after(infraUI);infraUI.hidden=true
  const [searchSites,siteList,overview,citation]=infraUI.children
  let savedLayer=null,focusSite=null,siteTimer
  function infraTitle(){
   id('worldTitle').textContent=isInfra()?tr(...infraDefs[infraKey()].slice(0,2)):grid()?tr('Stromnetz weltweit','World power grid'):ocean()?tr('Ozeane weltweit','World oceans'):tr('Wetter weltweit','World weather')
  }
  function focusLayer(){
   const [,,,x=homeLon,y=homeLat,z=0]=infraDefs[infraKey()]
   focusSite=null;detail.textContent='';fly(x,y,z)
  }
  overview.onclick=focusLayer
  function describe(row){
   const [x,y,name,note,type,t]=row
   if(key==='annual')return [name,note,tr('Erzeugung ','Generation ')+pretty(t)+' TWh',tr('Verbrauch ','Demand ')+pretty(row[6])+' TWh',(row[7]<0?tr('Nettoexport ','Net exports '):tr('Nettoimport ','Net imports '))+pretty(Math.abs(row[7]))+' TWh'].join(' · ')
   const f=filters[infraKey()]?.find(r=>r[0]===type)
   const kind=f?tr(f[1],f[2]||f[0]):type
   return [name,kind,note,data.live?date(t)+' Berlin':'',coord(x,y)].filter(Boolean).join(' · ')
  }
  function pinSite(row,zoomIn){
   focusSite=row;detail.textContent=describe(row)
   if(zoomIn)fly(row[0],row[1],Math.max(6,zoom))
   else earthUpdate()
  }
  function choices(rows){
   siteList.replaceChildren(new Option(tr('Standort wählen','Select site')+' ('+rows.length+')',''))
   for(const [i,row] of rows.entries())siteList.append(new Option(describe(row),String(i)))
   siteList.hidden=false
   siteList.onchange=()=>{if(siteList.value!=='')pinSite(rows[+siteList.value],true)}
  }
  searchSites.oninput=()=>{
   clearTimeout(siteTimer)
   const q=searchSites.value.trim().toLowerCase()
   siteList.hidden=true
   if(!q)return
   siteTimer=setTimeout(()=>{
    if(!isInfra()||!data)return
    const rows=[]
    for(const r of data.points){
     if((r[2]+' '+r[3]).toLowerCase().includes(q))rows.push(r)
     if(rows.length>=50)break
    }
    choices(rows)
   },170)
  }
  async function infrastructure(k){
   const name=k.split(':')[0],filter=k.split(':')[1]
   const live=name==='ships'||name==='trains'
   let source=savedLayer?.name===name?savedLayer.source:null
   if(!source||live){
    const res=await request(home+'globe/infra-'+(name==='railStops'?'stations':name)+'.gz')
    let raw=new Uint8Array(await res.arrayBuffer())
    if(raw[0]===31)raw=new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
    source=JSON.parse(new TextDecoder().decode(raw))
   }
   const [provider,stamp,ttl,points,lines]=source
   const rows=points.filter(r=>(!filter||r[4]===filter)&&(!live||now()-r[5]<ttl))
   const count=rows.length||lines.length
   if(!count||live&&now()-stamp>ttl)throw Error()
   const paths=[]
   for(const [i,[rank,coords,label]] of lines.entries()){
    if(coords.length<4)continue
    let west=180,east=-180,south=90,north=-90
    for(let j=0;j<coords.length;j+=2){
     const x=coords[j],y=coords[j+1]
     west=Math.min(west,x);east=Math.max(east,x);north=Math.max(north,y);south=Math.min(south,y)
    }
    paths.push({rank,coords,label,west,east,south,north,i})
   }
   const note=name==='annual'?tr('TWh · Blau Import · Orange Export · Land antippen','TWh · Blue import · Orange export · Tap a country'):['highvolt','hvdc','seaPower'].includes(name)?tr('Abschnitte · Verlauf ohne Messwerte','Segments · Geometry only'):lines.length?tr('Animation schematisch','Illustrative motion'):live?tr('Meldungen · Zeit beim Antippen','Reports · Tap for time'):tr('Gruppen antippen','Tap groups')
   const unit=name==='waterworks'?tr(' · P = Pumpleistung',' · P = pumping power'):name==='plants'||name==='mastr'?tr(' · Nennleistung',' · Rated power'):name==='gasstores'?tr(' · Modellkapazität',' · Modelled capacity'):''
   return {name,source,live,points:rows,paths,color:infraDefs[name][2],text:count.toLocaleString(en()?'en-GB':'de-DE')+' · '+provider+' · '+note+unit}
  }
  const fuelColors={Wind:'#72e9fb',Solar:'#ffda56',Nuclear:'#dda5ff',Gas:'#ffa062',Biomass:'#8ee387',Coal:'#d4d7e4',Hydro:'#62c6ff',Storage:'#ff97bb'}
  function siteGeometry(){
   const cells=new Map(),cell=zoom>6?30:Math.min(W,H)<500?39:45
   for(const r of data.points){
    if(data.live&&now()-r[5]>=3600)continue
    const p=screen(r[0],r[1])
    if(!p)continue
    const [x,y]=p
    if(x<0||y<0||x>W||y>H)continue
    const id=Math.floor(y/cell)*10000+Math.floor(x/cell)
    const b=cells.get(id)
    if(b){b.rows.push(r);b.x+=(x-b.x)/b.rows.length;b.y+=(y-b.y)/b.rows.length}
    else cells.set(id,{x,y,rows:[r]})
   }
   const groups=[]
   for(const b of cells.values()){
    const n=b.rows.length
    if(n>1){
     let nearest=Infinity
     for(const row of b.rows){
      const p=screen(row[0],row[1]),d=(p[0]-b.x)**2+(p[1]-b.y)**2
      if(d<nearest){nearest=d;b.pt=row;b.pos=p}
     }
     ;[b.x,b.y]=b.pos
    }else b.pt=b.rows[0]
    b.r=n===1?6:n>999?17:n>99?14:11
    groups.push(b)
   }
   // Merge across cell boundaries without shifting markers off their sites.
   const bins=new Map(),visible=[]
   for(const b of groups.sort((a,b)=>b.rows.length-a.rows.length)){
    const k=Math.floor(b.x/39)+10000*Math.floor(b.y/39)
    let neighbor
    for(const delta of [-10001,-10000,-9999,-1,0,1,9999,10000,10001]){
     const a=bins.get(k+delta)
     if(a&&(delta===0||Math.hypot(a.x-b.x,a.y-b.y)<38)){neighbor=a;break}
    }
    if(neighbor){
     for(const row of b.rows)neighbor.rows.push(row)
     const n=neighbor.rows.length
     neighbor.r=n>999?17:n>99?14:11
    }else{bins.set(k,b);visible.push(b)}
   }
   return visible
  }
  function drawSites(ms){
   const sig=state()
   if(data.sig!==sig||data.live&&now()-data.check>15){
    data.groups=siteGeometry();data.sig=sig;data.check=now()
   }
   brush.textAlign='center';brush.textBaseline='middle';brush.font='bold 11px system-ui'
   for(const b of data.groups){
    const {x,y,r,rows,pt}=b,n=rows.length
    const color=n===1&&key==='annual'?(pt[7]<0?'#ffbf6a':'#62d9fc'):n===1&&data.name==='plants'?fuelColors[pt[4]]||data.color:data.color
    const wave=anim?(ms/2200+Math.abs(pt[0]+pt[1])%1)%1:0
    if(anim){
     brush.globalAlpha=.42*(1-wave);brush.lineWidth=1.6;brush.strokeStyle=color
     brush.beginPath();brush.arc(x,y,r+wave*8,0,7);brush.stroke();brush.globalAlpha=1
    }
    brush.fillStyle=n===1?color:'#05182be8';brush.strokeStyle=n===1?'#092032':color;brush.lineWidth=1.5
    brush.beginPath();brush.arc(x,y,r,0,7);brush.fill();brush.stroke()
    if(n>1){
     brush.fillStyle='#fff';brush.fillText(n>=10000?Math.round(n/1000)+'k':String(n),x,y,2*r-2)
    }
    targets.push(b)
   }
   if(focusSite){
    const p=screen(...focusSite.slice(0,2))
    if(p){brush.strokeStyle='white';brush.lineWidth=2;brush.beginPath();brush.arc(...p,18,0,7);brush.stroke()}
   }
  }
  function pathGeometry(){
   const path=new Path2D(),tracks=[],labels=[]
   const span=Math.min(180,1.15*Math.hypot(W,H)/2/R/rad)
   const air=data.name==='flights',stride=Math.max(1,Math.floor(85/2**zoom))
   for(const line of data.paths){
    const {rank,coords,label,west,east,south,north,i}=line
    if(north<cy-span||south>cy+span)continue
    if(air&&i%stride||rank>Math.min(10,5+zoom*1.6))continue
    if(span<60&&Math.abs(cy)+span<87&&Math.abs(wrap((west+east)/2-cx))>(east-west)/2+span/Math.cos((Math.abs(cy)+span)*rad))continue
    let prev=null,best=0,segment
    const step=(p)=>{
     if(p&&prev&&Math.abs(p[0]-prev[0])<Math.PI*R){
      const [x,y]=p,[a,b]=prev
      if(Math.max(x,a)>=0&&Math.min(x,a)<=W&&Math.max(y,b)>=0&&Math.min(y,b)<=H){
       path.moveTo(a,b);path.lineTo(x,y)
       const length=(x-a)**2+(y-b)**2
       if(length>best){best=length;segment=[a,b,x,y]}
      }
     }
     prev=p
    }
    if(air){
     const [a,b,x,y]=coords
     const A=screen(a,b),B=screen(x,y)
     if(!A||!B||Math.abs(A[0]-B[0])>=Math.PI*R)continue
     if(Math.max(A[0],B[0])<0||Math.min(A[0],B[0])>W||Math.max(A[1],B[1])<0||Math.min(A[1],B[1])>H)continue
     const d=Math.hypot(A[0]-B[0],A[1]-B[1])
     if(d<10)continue
     const mid=[(A[0]+B[0])/2+.13*(B[1]-A[1]),(A[1]+B[1])/2-.13*(B[0]-A[0])]
     path.moveTo(...A);path.quadraticCurveTo(...mid,...B)
     segment=[...A,...B,...mid];best=d*d
    }else for(let j=0;j<coords.length;j+=2)step(screen(coords[j],coords[j+1]))
    if(best>20&&tracks.length<320)tracks.push([...segment,i])
    if(best>100&&label)labels.push({x:(segment[0]+segment[2])/2+(air?.065*(segment[3]-segment[1]):0),y:(segment[1]+segment[3])/2-(air?.065*(segment[2]-segment[0]):0),r:10,desc:label})
   }
   return {path,tracks,labels}
  }
  function drawNetwork(ms){
   if(data.sig!==state()){data.sig=state();data.geometry=pathGeometry()}
   const {path,tracks,labels}=data.geometry
   targets=labels
   if(!flat){brush.beginPath();brush.arc(W/2,H/2,R,0,Math.PI*2);brush.clip()}
   brush.lineCap='round';brush.lineWidth=zoom<1?1:1.55;brush.strokeStyle=data.color
   brush.globalAlpha=data.name==='flights'?.42:.84;brush.stroke(path);brush.globalAlpha=1
   if(!anim||networkOnly())return
   brush.fillStyle='#ffffff'
   for(const [a,b,x,y,...rest] of tracks){
    const f=(ms/3500+rest.at(-1)*.618)%1,g=1-f
    let u=g*a+f*x,v=g*b+f*y
    if(rest.length===3){u=g*g*a+2*g*f*rest[0]+f*f*x;v=g*g*b+2*g*f*rest[1]+f*f*y}
    brush.beginPath();brush.arc(u,v,1.9,0,7);brush.fill()
   }
  }

  categories.push(
   ['generation','Kraftwerke','Power plants',['plants','mastr'].map(infraMenu),true],
   ['storage','Speicher','Storage',[
    ['bess','Stromspeicher','Power storage',['mastr:bat','mastr:pump','plants:Storage']],
    infraMenu('waterworks'),infraMenu('gasstores')],true],
   ['networks','Infrastruktur','Infrastructure',['PipeSegments',infraMenu('ev'),'rivers'],true],
   ['rail','Bahn & Straßen','Rail & roads',['railroads','railStops','trains','roads'],true],
   ['shipsAir','Schiff & Flug','Sea & air',['seanet','ports','ships','flights','airports'],true])
  const world=()=>grid()||ocean()||isInfra()
  const heat=palette('362e82 2764c3 0abfce 73dfaa f7e567 ff8b34 df2746')
  const waveColors=palette('10235d 155abc 00b8bc 9ada68 f0d04e f07938 bd2663')
  let trails=[],clock=0,seaCache,waveCache
  function edges(db){
   const pairs=new Map()
   for(const [c,row] of Object.entries(db)){
    if(!nodes[c]||!Array.isArray(row.f))continue
    const [t,values]=row.f
    if(!Number.isFinite(t)||t>now()||now()-t>28800)continue
    for(const [n,v] of Object.entries(values||{})){
     if(!nodes[n]||c===n||!Number.isFinite(v))continue
     const pair=[c,n].sort().join()
     if(!pairs.has(pair)||pairs.get(pair).t<t)pairs.set(pair,{a:v>0?n:c,b:v>0?c:n,w:Math.abs(v),t})
    }
   }
   return [...pairs.values()].sort((a,b)=>b.w-a.w)
  }
  function drawGrid(ms){
   brush.save();brush.lineCap='round'
   if(!flat){brush.beginPath();brush.arc(W/2,H/2,R,0,Math.PI*2);brush.clip()}
   for(const {a,b,w,t,provider,until} of data){
    if(now()>=until)continue
    const A=screen(...nodes[a]),B=screen(...nodes[b])
    if(!A||!B||Math.abs(A[0]-B[0])>Math.PI*R)continue
    const dx=B[0]-A[0],dy=B[1]-A[1],d=Math.hypot(dx,dy)
    const midX=(A[0]+B[0])/2+.135*dy,midY=(A[1]+B[1])/2-.135*dx
    if(d<5||R<900&&targets.some(p=>Math.hypot(p.x-midX,p.y-midY)<(R<350?16:12)))continue
    const width=Math.min(5,1+Math.sqrt(w)*1.5)*Math.min(1,.48+R/1100)
    brush.save();brush.translate(...A);brush.rotate(Math.atan2(dy,dx))
    brush.beginPath();brush.moveTo(0,0);brush.quadraticCurveTo(d/2,-d*.27,d,0)
    brush.strokeStyle='#041420cf';brush.lineWidth=width+2;brush.stroke()
    brush.strokeStyle=now()-t>=3600?'#ce9fff':'#ffc45d';brush.lineWidth=width;brush.stroke()
    const f=anim?.12+.76*((ms*(.00035+Math.min(w,4)*.0001))%1):.62
    brush.translate(d*f,-.54*d*f*(1-f));brush.rotate(Math.atan(.54*(2*f-1)))
    const size=Math.min(R<350?2.7:4.5,d/4)
    brush.beginPath();brush.moveTo(size,0);brush.lineTo(-size,-size);brush.lineTo(-size,size);brush.closePath()
    brush.fillStyle='#fff';brush.fill();brush.restore()
    const desc=fullName(a)+' → '+fullName(b)+' · '+(w<.00001?'<0.01':pretty(w*1000))+' MW · '+provider+' · '+clockLabel(t)+(a==='BRX'||b==='BRX'?tr(' · ∗ virtueller Knoten',' · ∗ virtual node'):'')
    const hit=[.15,.3,.5,.7,.85,f].map(q=>[A[0]+dx*q+.54*dy*q*(1-q),A[1]+dy*q-.54*dx*q*(1-q)])
    targets.push({x:midX,y:midY,r:12,desc,hit,route:a.toUpperCase()+' → '+b.toUpperCase(),mw:power(w*1000),color:now()-t>=3600?'#d7baff':'#ffd36e'})
   }
   brush.restore()
  }
  function lower(arr,x){
   let i=0,j=arr.length
   while(i<j){const m=(i+j)>>1;if(arr[m]<=x)i=m+1;else j=m}
   return i-1
  }
  function sea(x,y){
   const [,xs,ys]=data.meta,n=xs.length
   if(x<xs[0])x+=360
   const i=lower(xs,x),j=lower(ys,y)
   if(j<0||j>=ys.length-1||i<0)return null
   const f=(x-xs[i])/((xs[i+1]??xs[0]+360)-xs[i]),g=(y-ys[j])/(ys[j+1]-ys[j])
   const a=j*n+i,b=j*n+(i+1)%n,z=data.values
   const out=[]
   const stride=key==='wave_height'?1:3
   for(let k=0;k<stride;k++){
    const p=z[stride*a+k],q=z[stride*b+k],r=z[stride*(a+n)+k],s=z[stride*(b+n)+k]
    if(Math.min(p,q,r,s)===-32768)return null
    out.push(((p*(1-f)+q*f)*(1-g)+(r*(1-f)+s*f)*g)/100)
   }
   return out
  }
  function currents(ms){
   const dt=Math.min(100,ms-clock);clock=ms
   brush.save();brush.lineWidth=1.5;brush.lineCap='round'
   const count=Math.min(1600,Math.ceil(W*H/470))
   for(let i=0;i<count;i++){
    let p=trails[i]
    if(!p||p.age>1600){
     const [x,y]=geo(Math.random()*W,Math.random()*H)
     if(!Number.isFinite(x))continue
     trails[i]=p={x,y,age:Math.random()*1300,path:[]}
    }
    const v=sea(p.x,p.y)
    if(!v||!screen(p.x,p.y)){trails[i]=null;continue}
    const speed=Math.hypot(v[1],v[2]),step=(anim?dt:p.path.length?0:150)*.012/(.25+speed)/Math.max(1,R/350)
    if(!p.path.length)p.path.push([p.x,p.y])
    p.x=wrap(p.x+step*v[1]/Math.max(.15,Math.cos(p.y*rad)));p.y+=step*v[2];p.age+=dt
    if(!sea(p.x,p.y)){trails[i]=null;continue}
    if(step)p.path.push([p.x,p.y]);if(p.path.length>9)p.path.shift()
    let prev
    for(let k=0;k<p.path.length;k++){
     const next=screen(...p.path[k])
     if(prev&&next&&Math.abs(next[0]-prev[0])<W/3){
      brush.strokeStyle=speed>.75?'#fff5b4':'#e2ffff';brush.globalAlpha=k/(p.path.length-1)
      brush.beginPath();brush.moveTo(...prev);brush.lineTo(...next);brush.stroke()
     }
     prev=next
    }
   }
   brush.restore()
  }
  let pulse
  function animateWorld(){
   clearTimeout(pulse)
   if(networkOnly()||spinning||!world()||!data||!anim||!inView||document.hidden||dragging||key==='sst'||key==='wave_height'||document.body.classList.contains('ttn-info-open'))return
   pulse=setTimeout(()=>{if(!spinning&&W&&H&&world()&&anim&&inView&&!document.hidden)earthUpdate()},55)
  }
  const model=()=>!world()&&key&&!orbit()&&!gauge()&&!soil()&&key!=='lights'
  const state=()=>[cx,cy,zoom,flat,W,H].join()
  const coord=(x,y)=>y.toFixed(2)+'°, '+x.toFixed(2)+'°'
  function language(){
   picker.replaceChildren(new Option(tr('Zusatzebene · Aus','Extra layer · Off'),''))
   picker.ariaLabel=tr('Zusatzebene','Extra layer')
   for(const [a,b,rows] of groups){
    const g=document.createElement('optgroup');g.label=tr(a,b)
    for(const [k,de,eng] of rows)g.append(new Option(tr(de,eng),k))
    picker.append(g)
   }
   picker.value=world()?'':key
   sample.textContent=tr('Ausschnitt laden','Sample view')
  }
  async function binary(path){
   let a=new Uint8Array(await (await request(home+'globe/'+path+'.gz')).arrayBuffer())
   if(a[0]===31)a=new Uint8Array(await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
   const i=a.indexOf(10)
   if(i<0)throw Error()
   return {meta:JSON.parse(new TextDecoder().decode(a.subarray(0,i))),bytes:a.slice(i+1)}
  }
  async function load(run=false){
   const token=++serial
   focused=-1;targets=[];data=null;detail.textContent='';message='';sample.hidden=!model()
   earthUpdate()
   trails=[];clearTimeout(pulse)
   gridViews.hidden=!(grid()||networkOnly()||['switchyards','annual'].includes(key));if(!gridViews.hidden)gridShortcuts()
   infraTitle();clearTimeout(siteTimer)
   focusSite=null;infraUI.hidden=!isInfra();siteList.hidden=true;searchSites.value=''
   if(isInfra()){
    searchSites.placeholder=searchSites.ariaLabel=tr('Name, Ort oder Kennung','Name, place or ID')
    siteList.ariaLabel=tr('Treffer','Matches')
    overview.textContent=tr('Übersicht','Overview')
    citation.textContent=tr('Quellen','Sources')
    searchSites.hidden=true
   }
   if(!key)return
   if(model()&&!run){
    message=tr('Modell · 25 Rasterpunkte an Open-Meteo senden','Model · send 25 grid points to Open-Meteo')
    return
   }
   message=tr('Lade …','Loading …')
   try{
    let next
    if(isInfra()){
     next=await infrastructure(key)
     if(token!==serial)return
     message=next.text;savedLayer={source:next.source,name:next.name}
     searchSites.hidden=!next.points.length
    }else if(grid()){
     const [base,reports]=await hybridGrid()
     if(token!==serial)return
     next=combined(base,reports)
     if(!next.length)throw Error()
     message=key==='balanceNow'?tr('+ Import · − Export · nur angezeigte Verbindungen, teils unterschiedliche Zeiten','+ Imports · − Exports · available links only, times vary'):
      key==='supplyNow'?tr('Erzeugung und Last in MW · Region antippen','Generation and load in MW · Tap region'):
      key==='scope'?tr('Zahl der Meldungen · antippen für Messzeiten','Report count · Tap for timestamps'):
      key==='hertz'?next.map(m=>caption(m.code)+' '+m.items[0].label+' · '+clockLabel(m.items[0].t)).join(' / '):
      next.length+' '+tr('Verbindungen · Pfeil antippen für Quelle und Messzeit','links · Tap an arrow for source and time')
     if(key==='balanceNow')message+=tr(' · Blau + / Orange −',' · Blue + / Orange −')
     if(!['hertz','balanceNow'].includes(key))message+=tr(' · Gelb < 1 h · Violett ≥ 1 h',' · Yellow < 1 h · Purple ≥ 1 h')
    }else if(ocean()){
     const wave=key==='wave_height'
     next=(wave?waveCache:seaCache)||await binary(wave?'waves':'ocean')
     if(token!==serial)return
     const [t,x,y]=next.meta
     if(!Number.isFinite(t)||t>now()+3600||now()-t>(wave?86400:259200)||next.bytes.length!==(wave?2:6)*x.length*y.length)throw Error()
     next.values=new Int16Array(next.bytes.buffer)
     if(wave)waveCache=next
     else seaCache=next
     last=''
     message=(wave?'ECMWF · '+tr('Signifikante Wellenhöhe','Significant wave height')+' · ':'HYCOM · ')+tr('Modell','Model')+' · '+date(t)+' Berlin · '+tr('Meer antippen','Tap ocean')
    }else if(model()){
     sampleAt=now();view=state()
     const points=[]
     for(let j=0;j<5;j++)for(let i=0;i<5;i++){
      const [x,y]=geo((i+.5)*W/5,(j+.5)*H/5)
      if(Number.isFinite(x))points.push([+x.toFixed(4),+y.toFixed(4)])
     }
     const air=['dust','pm10','pm2_5'].includes(key),land=key.startsWith('soil')
     const host=air?'air-quality-api.open-meteo.com/v1/air-quality':land?'api.open-meteo.com/v1/forecast':'marine-api.open-meteo.com/v1/marine'
     const current=key+(key==='ocean_current_velocity'?',ocean_current_direction':'')
     const params=new URLSearchParams({longitude:points.map(p=>p[0]).join(','),latitude:points.map(p=>p[1]).join(','),current,timeformat:'unixtime'})
     const res=await (await request('https://'+host+'?'+params)).json()
     if(token!==serial)return
     next=(Array.isArray(res)?res:[res]).flatMap((r,i)=>{
      const v=r.current?.[key],a=r.current?.ocean_current_direction
      if(!Number.isFinite(v)||!points[i])return []
      const [x,y]=points[i],value=land?(v*100).toFixed(1)+' Vol.%':v+' '+r.current_units[key]
      return [{x,y,value,desc:coord(x,y)+' · '+value+(Number.isFinite(a)?' · '+a+'°':'')+' · '+date(r.current.time)}]
     })
     if(!next.length)throw Error()
     message=(air?'CAMS · ':land?'':'Copernicus Marine · ')+'Open-Meteo · '+date(res[0].current.time)
    }else if(gauge()){
     next=(await (await request(home+'globe/gauges.json')).json()).flatMap(([x,y,name,m])=>{
      if(!m[key])return []
      const [v,u,t]=m[key],value=v+' '+u
      return [{x,y,value,desc:name+' · '+value+' · '+new Date(t).toLocaleString(en()?'en-GB':'de-DE')}]
     })
     if(!next.length)throw Error()
     message='WSV · PEGELONLINE · '+next.length
    }else if(key==='lights'){
     next=await lightsImage()
     message='NASA VIIRS 2012 · '+tr('Lichtquellen, keine Himmelshelligkeit','Light sources, not sky brightness')
    }else{
     next=await binary(key)
     if(token!==serial)return
     if(soil()){
      const [d,,,,,w,h]=next.meta
      if(w*h!==next.bytes.length)throw Error()
      message='NASA GRACE · '+d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6)+' · '+tr('Perzentil · Braun trocken → Blau feucht','Percentile · brown dry → blue wet')
     }else{
      const [t,n,names]=next.meta
      if(names.length*n*4!==next.bytes.length)throw Error()
      next.pos=new Int16Array(next.bytes.buffer)
      message='CelesTrak · SGP4 · '+names.length+' · '+tr('berechnete Bodenpunkte','estimated ground positions')
      if(key==='stations'&&!run){
       const i=names.findIndex(a=>a[1]===25544),p=position(next,i)
       if(i>=0&&p)fly(...p,1.3)
      }
     }
    }
    if(token===serial)data=next
   }catch{if(token===serial)message=tr('Keine Daten · erneut aktualisieren','No data · try refreshing')}
   finally{if(token===serial){panel(true);earthUpdate()}}
  }
  function position(obj,i,instant=now()){
   const [start,n]=obj.meta,k=(instant-start)/60
   if(i<0||k<0||k>=n-1)return null
   const j=2*(i*n+Math.floor(k)),f=k%1,a=obj.pos,x=a[j]/100
   return [wrap(x+wrap(a[j+2]/100-x)*f),(a[j+1]*(1-f)+a[j+3]*f)/100]
  }
  function percentile(x,y){
   const [,left,top,dx,dy,w,h]=data.meta,i=Math.floor((x-left)/dx),j=Math.floor((top-y)/dy)
   return i>=0&&j>=0&&i<w&&j<h?data.bytes[j*w+i]:255
  }
  const ramp=['#ae5428','#dc883b','#f2bf75','#f5d894','#eee7bf','#bce2da','#79cfce','#3daac7','#208ac0','#1654b4','#132f90']
  const raster=document.createElement('canvas')
  let last=''
  function paint(){
   if(!data||(!soil()&&key!=='lights'&&(!ocean()||key==='currents')))return
   const sig=state()+key+dragging+opacity
   if(sig!==last){
    last=sig
    const scale=Math.min(1,Math.sqrt((dragging?24000:spinning&&ocean()?88000:390000)/(W*H)))
    const w=raster.width=Math.ceil(W*scale),h=raster.height=Math.ceil(H*scale)
    const g=raster.getContext('2d'),img=g.createImageData(w,h),a=img.data
    const colors=ramp.map(c=>parseInt(c.slice(1),16))
    for(let i=0;i<w*h;i++){
     const [x,y]=geo((i%w+.5)*W/w,((i/w|0)+.5)*H/h)
     if(!Number.isFinite(x))continue
     const j=i*4
     if(ocean()){
      const v=sea(x,y)
      if(!v)continue
      const color=key==='wave_height'?waveColors[Math.round(clamp(v[0]/8)*255)]:heat[Math.round(clamp((v[0]+2)/36)*255)]
      a[j]=color[0];a[j+1]=color[1];a[j+2]=color[2];a[j+3]=opacity*255
     }else if(key==='lights'){
      if(Math.abs(y)>85)continue
      const k=4*(Math.floor((90-y)*data.height/180)*data.width+Math.floor((x+180)*data.width/360))
      a[j]=data.data[k];a[j+1]=data.data[k+1];a[j+2]=data.data[k+2];a[j+3]=225
     }else{
      const v=percentile(x,y)
      if(v>100)continue
      const c=colors[Math.floor(v/10)]
      a[j]=c>>16;a[j+1]=(c>>8)&255;a[j+2]=c&255;a[j+3]=186
     }
    }
    g.putImageData(img,0,0)
   }
   brush.drawImage(raster,0,0,W,H)
  }
  let focused=-1
  function groundTracks(cells){
   if(!showTracks)return
   const [start,n,names]=data.meta,t=now(),index=(t-start)/60
   const buckets=new Set()
   const paths=[]
   for(const b of cells.values()){
    const k=Math.floor(b.x/75)+','+Math.floor(b.y/60)
    if(!b.iss&&buckets.has(k))continue
    buckets.add(k)
    paths.push(b.index)
   }
   if(focused>=0&&focused<names.length&&!paths.includes(focused))paths.push(focused)
   brush.save();brush.lineCap='round';brush.lineJoin='round'
   for(const i of paths.sort((a,b)=>Number(a===focused)-Number(b===focused))){
    const iss=names[i][1]===25544,focus=i===focused
    const span=focus?40:iss?18:key==='starlink'?4:8
    brush.strokeStyle=focus?'#ffe59bd9':iss?'#ffcd49a0':'#a0e9ff88'
    brush.lineWidth=focus?1.8:iss?1.5:1
    brush.setLineDash(focus?[]:[3,4])
    brush.beginPath()
    let last=null
    const from=Math.max(0,index-Math.min(index,span*.35)),to=Math.min(n-1.001,index+span)
    for(let k=from;k<=to+.249;k+=.25){
     const pt=position(data,i,start+Math.min(k,to)*60)
     const p=pt&&screen(...pt)
     if(!p){last=null;continue}
     if(!last||flat&&Math.abs(p[0]-last[0])>Math.PI*R)brush.moveTo(...p)
     else brush.lineTo(...p)
     last=p
    }
    brush.stroke()
   }
   brush.restore()
  }
  function draw(){
   syncPanel()
   tags=[]
   targets=[]
   if(info.textContent!==message)info.textContent=message
   if(model()&&data&&view!==state())info.textContent+=' · '+tr('Ausschnitt geändert','View changed')
   if(!data||dragging||soil()||key==='lights'){if(key&&!dragging)mapLabels();return}
   if(world()){
    if(isInfra()){
     brush.save()
     if(data.paths.length)drawNetwork(performance.now())
     else drawSites(performance.now())
     brush.restore()
    }else if(readings())drawMeters(performance.now())
    else if(grid())drawGrid(performance.now())
    else if(key!=='sst'&&key!=='wave_height')currents(performance.now())
    mapLabels();animateWorld();return
   }
   const space=orbit(),items=space?data.meta[2]:data
   if(space&&!position(data,0)){info.textContent=tr('Bahndaten abgelaufen','Orbit predictions expired');return}
   const dense=space&&items.length>500
   const size=dense?Math.max(30,Math.min(W,H)<520?64-zoom*4:55-zoom*3):space?27:66
   const cells=new Map()
   for(let i=0;i<items.length;i++){
    const v=items[i],pt=space?position(data,i):[v.x,v.y]
    if(!pt)continue
    const p=screen(...pt)
    if(!p||p[0]<0||p[1]<0||p[0]>W||p[1]>H)continue
    const iss=space&&v[1]===25544
    const k=iss?'iss':Math.floor(p[0]/size)+','+Math.floor(p[1]/(space?size:29))
    const b=cells.get(k)
    if(b){
     b.n++;b.x+=(p[0]-b.x)/b.n;b.y+=(p[1]-b.y)/b.n
     if(dense){
      const d=Math.hypot(p[0]-b.mx,p[1]-b.my)
      if(d<b.dist){b.index=i;b.pt=pt;b.dist=d}
     }
     continue
    }
    const mx=(Math.floor(p[0]/size)+.5)*size,my=(Math.floor(p[1]/size)+.5)*size
    cells.set(k,{index:i,mx,my,dist:Math.hypot(p[0]-mx,p[1]-my),x:p[0],y:p[1],pt,n:1,iss,label:space?(iss?'ISS':''):v.value,desc:space?v[0]+' · NORAD '+v[1]+' · '+coord(...pt):v.desc})
   }
   if(dense){
    // Align each group badge with a real track near the cell centre.
    for(const [k,b] of cells){
     const [x,y]=screen(...b.pt)
     if((x<controlRight+12&&y<controlBottom+8)||(x>W-60&&y>H-104)){cells.delete(k);continue}
     b.x=x;b.y=y
    }
   }
   if(space)groundTracks(cells)
   if(dense)info.textContent+=' · '+tr('Zahl = Gruppe','Number = group')
   brush.save();brush.textAlign='center';brush.textBaseline='middle';brush.font='bold 11px system-ui'
   for(const b of [...cells.values()].sort((a,b)=>a.iss-b.iss)){
    if(dense&&b.n>1){
     b.r=b.n>99?13:10
     brush.fillStyle='#061d35c9';brush.strokeStyle='#89eaffcc';brush.lineWidth=1
     brush.beginPath();brush.arc(b.x,b.y,b.r,0,Math.PI*2);brush.fill();brush.stroke()
     brush.fillStyle='#b9f4ff';brush.fillText(String(b.n),b.x,b.y,b.r*2-2)
     targets.push(b);continue
    }
    const label=b.n>1?'×'+b.n:b.label
    b.r=label?Math.ceil(brush.measureText(label).width/2)+5:4
    brush.fillStyle=b.iss?'#ffcd49':space?'#69e6fd':'#90f1cb';brush.strokeStyle='#092036';brush.lineWidth=1.5
    brush.beginPath();brush.roundRect(b.x-b.r,b.y-(label?9:4),b.r*2,label?18:8,8);brush.fill();brush.stroke()
    if(label){brush.fillStyle='#092036';brush.fillText(label,b.x,b.y)}
    targets.push(b)
   }
   brush.restore()
   mapLabels()
  }
  function tap(x,y,lon,lat){
   const label=tags.find(t=>t.desc&&x>=t.a&&x<=t.c&&y>=t.b&&y<=t.d)
   if(label){if(label.point)pinSite(label.point,false);else detail.textContent=label.desc;return true}
   if(data&&isInfra()&&data.points.length){
    const hit=targets.filter(t=>Math.hypot(x-t.x,y-t.y)<=Math.max(14,t.r)).sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y))[0]
    if(!hit)return false
    const {rows,pt}=hit
    if(rows.length===1){pinSite(pt,false);return true}
    if(zoom>=14||rows.every(r=>r[0]===pt[0]&&r[1]===pt[1])){
     choices(rows);detail.textContent=tr('Mehrere Einträge am Standort','Multiple entries at this site');return true
    }
    fly(pt[0],pt[1],zoom+2)
    return true
   }
   if(data&&ocean()&&Number.isFinite(lon)){
    const v=sea(lon,lat)
    if(!v)return false
    if(key==='wave_height'){detail.textContent=coord(lon,lat)+' · '+v[0].toFixed(2)+' m';return true}
    const [temp,u,n]=v,speed=Math.hypot(u,n)
    detail.textContent=coord(lon,lat)+' · '+temp.toFixed(1)+' °C · '+speed.toFixed(2)+' m/s'+(speed?' · '+Math.round((Math.atan2(u,n)/rad+360)%360)+'°':'')
    return true
   }
   if(data&&soil()&&Number.isFinite(lon)){
    const v=percentile(lon,lat)
    detail.textContent=coord(lon,lat)+' · '+(v<=100?tr('Perzentil ','Percentile ')+v:tr('Keine Daten','No data'))
    return true
   }
   const b=grid()?(readings()?targets.find(t=>Math.abs(t.x-x)<=t.r+3&&Math.abs(t.y-y)<14):
    targets.map(t=>[Math.min(...t.hit.map(([u,v])=>Math.hypot(u-x,v-y))),t]).filter(([d])=>d<16).sort((a,b)=>a[0]-b[0])[0]?.[1]):targets.findLast(t=>Math.abs(t.x-x)<=Math.max(10,t.r)&&Math.abs(t.y-y)<=12)
   if(!b)return false
   if(b.n>1&&zoom<16){detail.textContent='';fly(...b.pt,zoom+2)}
   else {detail.textContent=b.desc;if(orbit()){focused=focused===b.index?-1:b.index;earthUpdate()}}
   return true
  }
  setInterval(()=>{seaCache=waveCache=null;if(!document.hidden&&world()&&(!isInfra()||data?.live||!data))load()},900000)
  document.addEventListener('visibilitychange',()=>{if(!document.hidden&&data?.live)load();else animateWorld()})
  function choose(value){
   const old=infraKey()
   focusCode='';key=({sea_surface_temperature:'sst',ocean_current_velocity:'currents'})[value]||value;picker.value=world()?'':value;last='';load();panel(true)
   if(isInfra()&&old!==infraKey()&&!networkOnly()&&!['switchyards','annual'].includes(key))focusLayer()
  }
  picker.onchange=()=>{pauseSpin();choose(picker.value)}
  sample.onclick=()=>{if(now()-sampleAt>=5){load(true);sample.disabled=true;setTimeout(()=>sample.disabled=false,5000)}}
  id('refreshData').addEventListener('click',()=>{last='';seaCache=waveCache=null;savedLayer=null;gridChecked=0;load()})
  window.addEventListener('ttnlanguage',()=>{language();load()})
  setInterval(()=>{if(!document.hidden&&orbit()&&!dragging)earthUpdate()},5000)
  setInterval(()=>{if(!document.hidden&&(orbit()||gauge()))load(true)},900000)
  language()
  return {focusCountry:c=>{if(grid()&&(!c||nodes[c])){focusCode=c;detail.textContent='';panel(true)}},panel,world,grid,isInfra,infraTitle,binary,draw,paint,tap,active:()=>!!data,picker,choose,
   names:new Map([...sharedLayers,...gridLabels,...infraNames,...groups.flatMap(g=>g[2])].map(([k,...names])=>[k,names]))}
 })()
 // Live clocks remain independent of the forecast scrubber.
 let zoneMap,nightImage,nightPromise,zonesBusy=false
 const zoneFormat=new Map(),zoneCache=new Map()
 let clockMinute=-1
 function utcTick(){
  if(document.hidden)return
  const d=new Date(),clock=id('utcNow')
  if(clock)clock.textContent=d.toISOString().slice(11,19)+' UTC'
  if(clockMinute===Math.floor(+d/60000))return
  clockMinute=Math.floor(+d/60000);zoneCache.clear()
  if(layer==='night'&&follow&&!playing&&loaded?.k==='sun'){
   loaded.t=now();stamp.textContent=date(loaded.t)+' · '+tr('Sonnenstand','Sun position')
  }
  if(layer==='night'||shade){paintKey='';earthUpdate()}
 }
 function zoneAt(x,y){
  if(!zoneMap)return 0
  const i=Math.min(3599,Math.max(0,Math.floor((x+180)*10)))
  const j=Math.min(1799,Math.max(0,Math.floor((90-y)*10)))
  return zoneMap.bytes[j*3600+i]
 }
 function clockAt(code){
  if(!code||!zoneMap)return null
  if(zoneCache.has(code))return zoneCache.get(code)
  let result=null
  try{
   const zone=zoneMap.meta[0][code]
   if(!zoneFormat.has(zone))zoneFormat.set(zone,new Intl.DateTimeFormat('en-GB',{timeZone:zone,hourCycle:'h23',hour:'2-digit',minute:'2-digit',timeZoneName:'longOffset'}))
   const parts=Object.fromEntries(zoneFormat.get(zone).formatToParts(new Date()).map(a=>[a.type,a.value]))
   const offset=parts.timeZoneName.replace('GMT','UTC').replace(/:00$/,'').replace(/([+-])0(\d)/,'$1$2')
   result={offset,time:parts.hour+':'+parts.minute}
  }catch{}
  zoneCache.set(code,result)
  return result
 }
 async function lightsImage(){
  if(!nightPromise)nightPromise=(async()=>{
   const img=await createImageBitmap(await (await request(home+'globe/lights.jpg')).blob())
   const c=document.createElement('canvas');c.width=img.width;c.height=img.height
   const g=c.getContext('2d');g.drawImage(img,0,0);img.close()
   return g.getImageData(0,0,c.width,c.height)
  })().catch(e=>{nightPromise=null;throw e})
  return nightPromise
 }
 function loadNight(){
  if(!nightImage)lightsImage().then(img=>{nightImage=img;paintKey='';earthUpdate()}).catch(()=>{})
  if(zoneMap||zonesBusy)return
  zonesBusy=true
  extra.binary('zones').then(obj=>{
   if(obj.meta[1]!==3600||obj.meta[2]!==1800||obj.bytes.length!==6480000)throw Error()
   zoneMap=obj;paintKey='';earthUpdate()
  }).catch(()=>{}).finally(()=>{zonesBusy=false})
 }
 // Read the equatorial spans from the zone grid and refine both edges.
 let equatorList=[],equatorMinute=-1,crossings
 function snapEquator(lon){
  if(!zonePaths)return lon
  if(!crossings){
   crossings=[]
   for(const path of zonePaths)for(let i=2;i<path.length;i+=2){
    const a=path[i-1],b=path[i+1]
    if((a>0)===(b>0)||Math.abs(path[i]-path[i-2])>180)continue
    crossings.push(path[i-2]+a/(a-b)*(path[i]-path[i-2]))
   }
  }
  let best=lon,gap=.35
  for(const x of crossings)if(Math.abs(x-lon)<gap){best=x;gap=Math.abs(x-lon)}
  return best
 }
 function equatorAnchors(){
  if(!zoneMap)return []
  if(equatorMinute===clockMinute)return equatorList
  equatorMinute=clockMinute
  const bands=[]
  let last
  for(let i=0;i<3600;i++){
   const lon=i/10-180,c=clockAt(zoneAt(lon+.05,0))
   if(!c)continue
   if(last?.clock.offset===c.offset){last.span++;continue}
   last={lon,span:1,clock:c};bands.push(last)
  }
  if(bands.length>1&&bands[0].clock.offset===last.clock.offset)last.span+=bands.shift().span
  // Locate the midpoint inside the widest continuous stretch of each offset.
  // Never move a clock to a different longitude as the camera turns.
  const seen=new Set()
  equatorList=bands.sort((a,b)=>b.span-a.span).filter(b=>{
   if(seen.has(b.clock.offset))return false
   seen.add(b.clock.offset)
   const west=snapEquator(b.lon),east=snapEquator(wrap(b.lon+b.span/10))
   const mid=wrap(west+wrap(east-west)/2)
   b.lon=clockAt(zoneAt(mid,0))?.offset===b.clock.offset?mid:wrap(b.lon+b.span/20)
   return true
  })
  return equatorList
 }
 function equatorFields(){
  const hw=Math.min(25,Math.max(19,R*.052)),hh=W<520?15:17
  const fields=[],anchors=[]
  const smooth=t=>{t=Math.min(1,Math.max(0,t));return t*t*(3-2*t)}
  // Choose a stable subset at small scales. The minimum chord guarantees
  // a clear gap when two neighbours swap order of proximity to the camera.
  const bands=equatorAnchors().slice()
  if(R<230){
   const stride=R<120?4:2
   const priority=b=>Math.abs(parseInt(b.clock.offset.slice(3)))%stride
   bands.sort((a,b)=>priority(a)-priority(b))
  }
  for(const {lon,clock} of bands){
   if(anchors.some(a=>2*R*Math.sin(Math.abs(wrap(lon-a.lon))*rad/2)<2*hw+10))continue
   const d=wrap(lon-cx)*rad
   const x=W/2+R*(flat?d:Math.sin(d)),y=H/2+R*(flat?cy*rad:S*Math.cos(d))
   anchors.push({lon,x,y,clock,d:Math.abs(d),hw,hh})
  }
  // Start at the central meridian. A clock near the limb must never
  // suppress its inward neighbour, even while the former is fading out.
  anchors.sort((a,b)=>a.d-b.d)
  for(const a of anchors){
   const {x,y,d}=a
   if(!flat&&d>=Math.PI/2)break
   let fade=flat?1:smooth((R-Math.hypot(Math.abs(x-W/2)+hw,Math.abs(y-H/2)+hh))/11)
   fade*=smooth(Math.min(x-hw,W-x-hw,y-hh,H-y-hh)/18)
   fade*=smooth(Math.max(x-hw-controlRight,y-hh-controlBottom)/13)
   fade*=smooth(Math.max(W-54-x-hw,H-96-y-hh)/13)
   if(!flat)for(const b of anchors){
    if(b===a)break
    fade*=smooth(Math.max(Math.abs(x-b.x)-2*hw-3,Math.abs(y-b.y)-2*hh-3)/7)
   }
   if(fade>0)fields.push({...a,fade})
  }
  return fields
 }
 function zoneLabels(){
  if(extra.world()||!zoneMap||!showZones||layer!=='night'||visible||extra.active())return
  brush.save();brush.textAlign='center';brush.textBaseline='middle'
  for(const {x,y,hw,hh,clock,fade} of equatorFields()){
   brush.globalAlpha=fade
   brush.fillStyle='#06162df5';brush.beginPath();brush.roundRect(x-hw,y-hh,2*hw,2*hh,6);brush.fill()
   brush.lineWidth=.7;brush.strokeStyle='#94deff66';brush.stroke()
   brush.font='600 10px system-ui';brush.fillStyle='#afe6ff';brush.fillText(clock.offset,x,y-7,2*hw-4)
   brush.font='bold 12px system-ui';brush.fillStyle='#fff';brush.fillText(clock.time,x,y+7)
  }
  brush.restore()
 }
 setInterval(utcTick,1000)
 document.addEventListener('visibilitychange',utcTick)
 // Country boundaries and the sidebar follow the selection. City labels span the whole viewport.
 let cityBins=null,cityLoading=false,cityView='',cityPicks=[]
 async function loadCities(){
  if(cityBins||cityLoading)return
  cityLoading=true
  try{
   let bytes=new Uint8Array(await (await request(home+'globe/cities.gz')).arrayBuffer())
   if(bytes[0]===31&&bytes[1]===139)bytes=new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
   const bins=new Map()
   for(const [n,x,y,p,c,rank] of JSON.parse(new TextDecoder().decode(bytes))){
    const i=Math.floor(x/5),j=Math.floor(y/5),key=i+100*j
    if(!bins.has(key))bins.set(key,{x:5*i+2.5,y:5*j+2.5,places:[]})
    bins.get(key).places.push({n,x,y,p,c,rank,score:Math.max(p,rank===2?1500000:rank===1?150000:0)})
   }
   if(!bins.size)throw Error()
   cityBins=bins;cityView='';earthUpdate()
  }catch{ /* The per-country list and unnumbered capitals still work offline. */ }
  finally{cityLoading=false}
 }
 function visibleCities(){
  const key=[W,H,cx,cy,zoom,flat,en()].join()
  if(cityView===key)return cityPicks
  const caps=new Map(atlas.map(v=>[v.c,v]))
  const cells=new Map(),dx=W<520?88:106,dy=W<520?58:64
  // A 5° cell fits inside a 3.54° spherical cap. Include the far limb.
  const pad=4*rad*R,angle=Math.asin(Math.min(1,Math.hypot(W,H)/(2*R)))+4*rad
  const minDot=Math.cos(angle)
  for(const bin of cityBins.values()){
   if(flat){
    if(Math.abs(wrap(bin.x-cx))*rad*R>W/2+pad||Math.abs(bin.y-cy)*rad*R>H/2+pad)continue
   }else if(S*Math.sin(bin.y*rad)+C*Math.cos(bin.y*rad)*Math.cos((bin.x-cx)*rad)<minDot)continue
   for(const v of bin.places){
    if(zoom<.6&&v.score<30000)continue
    const p=screen(v.x,v.y)
    if(!p||p[0]<0||p[0]>=W||p[1]<0||p[1]>=H)continue
    const k=Math.floor(p[0]/dx)+','+Math.floor(p[1]/dy)
    let list=cells.get(k)
    if(!list){list=[];cells.set(k,list)}
    if(list.length===4&&list[3].score>=v.score)continue
    list.push(v);list.sort((a,b)=>b.score-a.score||b.p-a.p)
    if(list.length>4)list.pop()
   }
  }
  cityPicks=[]
  for(let i=0;i<4;i++){
   const choices=[]
   for(const list of cells.values())if(list[i])choices.push(list[i])
   for(const v of choices.sort((a,b)=>b.score-a.score||b.p-a.p)){
    const country=v.rank===2&&caps.get(v.c)
    if(country?.seat){
     const [name,x,y]=locationOf(country)
     // Keep translations only for the same capital. Never transfer population between places.
     if(Math.hypot(wrap(x-v.x)*Math.cos(v.y*rad),y-v.y)<.25){
      cityPicks.push({...v,n:v.c==='kz'?'Astana':name,country})
      continue
     }
    }
    cityPicks.push(v)
   }
  }
  cityView=key
  return cityPicks
 }
 function fillTemperatures(){
  if(!temps||zoom>7||Math.abs(temps.t-now())>14400)return
  // Sample existing IFS cells only. Avoid repeating a cell at street scale.
  const used=new Set(),cols=Math.max(1,Math.floor(W/123)),lines=Math.max(1,Math.floor(H/86))
  for(let j=0;j<lines;j++)for(let i=0;i<cols;i++){
   const px=(i+.5)*W/cols,py=(j+.5)*H/lines
   if(hits.some(h=>Math.abs(h.a+h.w/2-px)<88&&Math.abs(h.b+h.h/2-py)<58))continue
   const [x,y]=geo(px,py)
   if(!Number.isFinite(x))continue
   const cell=Math.round(x*2)+','+Math.round(y*2)
   if(used.has(cell)||!tempAt(x,y))continue
   if(drawPlace({n:'≈',x,y},'model'))used.add(cell)
  }
 }
 function placeLabels(){
  const max=Math.max(4,Math.floor(W*H/(W<520?7600:8500)))
  if(localScale())loadLocal()
  if(zoom>=5){
   const stations=nearby().filter(v=>{
    const p=screen(v.x,v.y)
    return p&&p[0]>=0&&p[1]>=0&&p[0]<W&&p[1]<H
   })
   for(const v of stations.sort((a,b)=>Number(a.obs[15]==='Sensor.Community')-Number(b.obs[15]==='Sensor.Community'))){
    if(hits.length>=Math.ceil(max*.55))break
    drawPlace(v,'station')
   }
  }
  if(cityBins){
   for(const v of visibleCities()){
    if(hits.length>=max)break
    drawPlace(v,v.country&&zoom<4?'capital':'town')
   }
  }else{
   if(zoom<5)for(const v of atlas)if(v.seat)drawPlace(v,'country')
   for(const v of townsHere())drawPlace(v,'town')
  }
  if(zoom>=1.8)for(const v of rows){
   if(hits.length>=max)break
   drawPlace(v,'area')
  }
  fillTemperatures()
 }
 let controlRight=270,controlBottom=48
 function decorate(){
  const ratio=Math.min(2,Math.max(1.35,devicePixelRatio),Math.sqrt(5200000/(W*H)))
  if(ink.width!==Math.floor(W*ratio)||ink.height!==Math.floor(H*ratio)){
   ink.width=W*ratio;ink.height=H*ratio;brush.setTransform(ratio,0,0,ratio,0,0)
  }else brush.clearRect(0,0,W,H)
  hits=[]
  controlRight=tools.offsetWidth+10;controlBottom=tools.offsetHeight+12
  extra.paint()
  boundaries()
  brush.textAlign='center';brush.font='600 12px system-ui'
  if(!dragging)localLegendText()
  if(visible&&!dragging&&!extra.active()&&!extra.world()&&['earth','weather','precip','airflow'].includes(category.value)){
   placeLabels()
  }
  zoneLabels()
  extra.draw()
  if(marker){
   const p=screen(marker.x,marker.y)
   if(p){brush.strokeStyle='#ffcf54';brush.lineWidth=3;brush.beginPath();brush.arc(...p,6,0,7);brush.stroke()}
  }
 }
 function earthUpdate(){
  if(frame)return
  frame=requestAnimationFrame(()=>{
   frame=0;camera()
   if(!W||!H)return
   ground();decorate();render(true)
  })
 }
 let resizeTimer
 new ResizeObserver(()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>{if(!dragging&&eu.clientWidth&&selected?.c==='de'){camera();locate()}},180)}).observe(eu)
 window.earthUpdate=earthUpdate
 const asTown=([n,x,y,p,d])=>({n,x,y,p,d})
 let towns=[],areaKey='',serial=0
 function townsHere(){
  const span=90*Math.min(1,H/2/R)
  return towns.filter(v=>Math.abs(v.y-cy)<span&&Math.abs(wrap(v.x-cx))*C<90*W/2/R).slice(0,200)
 }
 function decode(v){
  const g=v.d.split('M').slice(1).map(s=>s.match(/-?\d+/g).map((a,i)=>i%2?-a/10000:a/6400)).sort((a,b)=>b.length-a.length)
  return {...v,g,p:v.pop||people[v.id],seat:v.seat||seats[v.id]}
 }
 // Always derive German boundaries from the viewport, never the previous district.
 async function germany(token){
  const dy=H*.55/R/rad,dx=W*.55/R/rad/(flat?1:Math.max(.35,Math.cos((cy+dy)*rad)))
  const visible=({box:[a,b,c,d]})=>a<=(cx+dx)*6400&&c>=(cx-dx)*6400&&-b>=(cy-dy)*10000&&-d<=(cy+dy)*10000
  const load=id=>json('bundesgebiet/'+id+'.json')
  let areas=await load('de')
  for(const threshold of [5,7.6]){
   if(zoom<threshold||token!==serial)break
   const parents=areas.filter(visible)
   if(!parents.length||parents.length>36)break
   const children=await Promise.all(parents.map(async a=>{
    try{return await load(a.id)}catch{return [a]}
   }))
   areas=children.flat().filter(visible)
  }
  return areas.map(decode)
 }
 async function regions(v,path='',explicit=false){
  const key=v?.c==='de'&&zoom>=5?[v.id,cx,cy,zoom,flat,W,H].join(':'):v?.id+path
  if(!v||key===areaKey)return
  areaKey=key;selected=v;rows=[];towns=[];showList()
  const token=++serial
  try{
   const data=await json('globe/'+v.id+'.json')
   let areas=data.a,places=data.t
   if(v.c==='de')areas=await germany(token)
   else if(window.earthData.towns[v.c]){
    try{areas=(await json('wetterkarten/'+v.c+'.json')).map(decode)}catch{}
   }
   if(token!==serial)return
   rows=areas
   const names=areas.map(a=>locationOf(a))
   towns=places.map(asTown).filter(t=>!names.some(([n,x,y])=>n===t.n&&Math.abs(x-t.x)<.12&&Math.abs(y-t.y)<.08))
   semantic=path
   showList();earthUpdate()
   
  }catch{if(token===serial){areaKey='';id('citytitle').textContent=tr('Regionen nicht verfügbar','Regions unavailable')}}
 }
 function showList(){
  const v=selected
  id('citytitle').textContent=atlasError?tr('Kartendaten fehlen','Map data unavailable'):v?labels(v)+format(v.p)+' · '+rows.length+' '+tr('Regionen','regions'):tr('Länder','Countries')
  list.replaceChildren()
  function add(text,fn){
   const b=document.createElement('button');b.textContent=text;b.onclick=fn;list.append(b)
  }
  if(v)add('↖ '+labels(v),()=>country(v))
  if(zoom>=5)for(const m of nearby().slice(0,localScale()?15:6))if(m.d<3)add('◉ '+m.n+(m.obs[5]!=null?' '+m.obs[5]+'°':''),()=>selectStation(m,true))
  for(const a of (v?rows:atlas).slice().sort((a,b)=>labels(a).localeCompare(labels(b))))add(labels(a)+format(a.p),()=>v?area(a):country(a))
  if(v)for(const a of townsHere().slice(0,24))add('• '+a.n+format(a.p),()=>town(a))
 }
 function showReport(){
  report.replaceChildren()
  const s=station
  if(!s)return
  const head=document.createElement('strong')
  const sc=s[15]==='Sensor.Community'
  head.textContent=(sc?s[15]:s[0])+' · '+s[3]+' · '+date(s[4])+' Berlin'
  report.append(head)
  const parts=[]
  for(const [a,b,n,u] of [['Messung','Observed',5,' °C'],['Wind','Wind',7,' km/h'],['Böen','Gusts',8,' km/h'],['Taupunkt','Dew point',9,' °C'],[sc?'Luftdruck':s[15]?'Luftdruck NN':'QNH',sc?'Pressure':s[15]?'Sea level pressure':'QNH',10,' hPa'],['Luftfeuchte','Humidity',14,' %'],['Sicht','Visibility',11,s[15]?' km':' mi'],['Höhe','Elevation',12,' m']]){
   if(s[n]!=null&&s[n]!=='')parts.push(tr(a,b)+' '+s[n]+u+(n===7&&s[6]?' '+s[6]+(s[6]==='VRB'?'':'°'):''))
  }
  const raw=document.createElement('details'),head2=document.createElement('summary')
  if(s[15]){
   const note=document.createElement('small')
   note.textContent=sc?tr('Privater Außensensor · ungeprüft · Standort gerundet','Community outdoor sensor · unverified · approximate location'):'Deutscher Wetterdienst · SYNOP'
   report.append(document.createElement('br'),parts.join(' · '),document.createElement('br'),note,document.createElement('br'),tr('Ortsmodell und Vorhersage ↓','Local model and forecast ↓'))
   return
  }
  head2.textContent='METAR';raw.append(head2,s[13])
  report.append(document.createElement('br'),parts.join(' · '),raw,tr('Ortsmodell und Vorhersage ↓','Local model and forecast ↓'))
 }
 function pick(v){
  pauseSpin()
  const [name,x,y]=locationOf(v)
  marker={x,y};station=v.obs||null;showReport()
  window.pickWeather(v.c||selected?.c,name,x,y);id('wdetail').scrollTop=0;earthUpdate()
 }
 function selectStation(v,focus){
  if(!fresh(v.obs))return
  pick(v)
  if(focus)fly(v.x,v.y,Math.max(zoom,8))
 }
 let semantic=''
 function country(v){
  extra.focusCountry(v.c);countries.value=v.c;semantic=''
  regions(v,'',true);pick(v);fit(v)
 }
 function area(v){
  pick(v)
  if(v.districts?.length||v.towns?.length){
   rows=(v.districts?.length?v.districts:v.towns).map(asTown)
   towns=v.towns.map(asTown);showList()
  }
  if(v.g)fit(v);else fly(v.x,v.y,Math.max(zoom,9))
 }
 function town(v,search=false){pick(v);fly(v.x,v.y,Math.max(zoom,9),search)}
 function fit(v){
  const [a,b,c,d]=bounds(v.g[0]),lat=(b+d)/2
  const factor=Math.max((c-a)*(flat?1:Math.cos(lat*rad))*rad/W,(d-b)*rad/H,.000001)
  fly((a+c)/2,lat,Math.max(1.3,Math.log2(.77/(factor*(R/2**zoom)))))
 }
 function fly(x,y,z,search=false){
  pauseSpin()
  dragging=true
  clearTimeout(settle);cancelAnimationFrame(flight)
  const start=performance.now(),a=cx,b=cy,c=zoom
  function move(t){
   const f=anim?1-(1-clamp((t-start)/540))**3:1
   cx=wrap(a+wrap(x-a)*f);cy=b+(y-b)*f;zoom=c+(Math.min(16,z)-c)*f
   dragging=f<1;camera();earthUpdate()
   if(dragging)flight=requestAnimationFrame(move)
   else if(search||selected?.c==='de')locate()
   else showList()
  }
  flight=requestAnimationFrame(move)
 }
 function locate(){
  if(fingers.size&&dragging)return
  dragging=false;earthUpdate()
  if(zoom<1.6){selected=null;rows=[];towns=[];areaKey=semantic='';serial++;showList();return}
  const v=atlas.slice().reverse().find(v=>contains(v,cx,cy))
  if(v)regions(v)
  else if(selected){selected=null;rows=[];towns=[];areaKey=semantic='';serial++}
  showList()
 }
 function action(x,y){
  const [lon,lat]=geo(x,y)
  if(extra.tap(x,y,lon,lat))return
  const hit=hits.find(r=>x>=r.a&&x<=r.a+r.w&&y>=r.b&&y<=r.b+r.h)
  if(hit){
   if(hit.kind==='model'){
    const {x,y}=hit.v
    return pick({n:y.toFixed(2)+'°, '+x.toFixed(2)+'°',x,y})
   }
   if(hit.kind==='capital')return country(hit.v.country)
   if(hit.kind==='town'&&hit.v.c){
    const c=atlas.find(v=>v.c===hit.v.c)
    if(c){countries.value=c.c;regions(c)}
   }
   if(hit.kind==='station')return selectStation(hit.v)
   if(hit.kind==='town')return town(hit.v)
   if(hit.kind==='area')return area(hit.v)
   return country(hit.v)
  }
  if(!Number.isFinite(lon))return
  const a=zoom>=1.8&&rows.find(v=>contains(v,lon,lat))
  if(a&&zoom<11)return area(a)
  const v=atlas.slice().reverse().find(v=>contains(v,lon,lat))
  if(v&&(selected!==v||zoom<1.8))return country(v)
  pick({n:lat.toFixed(3)+'°, '+lon.toFixed(3)+'°',x:lon,y:lat})
  fly(lon,lat,zoom+1.5)
 }
 function adjust(x,y,z,dx=0,dy=0){
  pauseSpin()
  cancelAnimationFrame(flight);clearTimeout(settle)
  const [a,b]=geo(x-dx,y-dy)
  zoom=Math.min(16,Math.max(0,zoom+z));camera()
  // Rotate by screen displacement. Inverting the cursor on every drag
  // accumulates latitude drift and has a singularity at the poles.
  if(!z){
   const speed=flat?1:Math.max(C,.25)
   cx=wrap(cx-dx/(R*rad*speed));cy=limit(cy+dy/(R*rad))
  }else if(Number.isFinite(a)){
   for(let i=0;i<5;i++){
    const [u,v]=geo(x,y)
    if(!Number.isFinite(u))break
    cx=wrap(cx+wrap(a-u));cy=limit(cy+b-v);camera()
   }
  }else{cx=wrap(cx-dx/R/rad);cy=limit(cy+dy/R/rad)}
  dragging=true;earthUpdate();if(!fingers.size)settle=setTimeout(locate,170)
 }
 const fingers=new Map()
 let tap,origin
 function point(e){const b=origin||eu.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]}
 function gesture(){
  const [a,b=a]=fingers.values()
  return [(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(a[0]-b[0],a[1]-b[1]))]
 }
 function cancelDrag(){
  const ids=[...fingers.keys()]
  fingers.clear();tap=null;origin=null
  for(const id of ids)if(eu.hasPointerCapture(id))eu.releasePointerCapture(id)
  if(ids.length&&dragging){clearTimeout(settle);settle=setTimeout(locate,0)}
 }
 eu.onpointerdown=e=>{
  if(e.target.closest('button,select,input,a')||e.button!==0)return
  pauseSpin()
  if(e.pointerType==='mouse'&&fingers.size)cancelDrag()
  e.preventDefault()
  if(!fingers.size)origin=eu.getBoundingClientRect()
  eu.setPointerCapture(e.pointerId)
  fingers.set(e.pointerId,point(e));tap=fingers.size===1?point(e):null
 }
 function movePointer(e){
  if(!fingers.has(e.pointerId))return
  const [u,v,d]=gesture()
  fingers.set(e.pointerId,point(e))
  const [x,y,l]=gesture()
  if(tap&&Math.hypot(x-tap[0],y-tap[1])<5)return
  const [prevX,prevY]=tap||[u,v]
  tap=null
  if(x!==prevX||y!==prevY||l!==d)adjust(x,y,Math.log2(l/d),x-prevX,y-prevY)
 }
 eu.onpointermove=e=>{
  if(e.pointerType==='mouse'&&!(e.buttons&1)){if(fingers.has(e.pointerId))cancelDrag();return}
  movePointer(e)
 }
 eu.onpointerup=e=>{
  if(!fingers.has(e.pointerId))return
  movePointer(e)
  fingers.delete(e.pointerId)
  if(!fingers.size){
   origin=null
   if(dragging){clearTimeout(settle);settle=setTimeout(locate,110)}
  }
  const click=tap;tap=null
  if(click)action(...click)
 }
 eu.onpointercancel=eu.onlostpointercapture=e=>{if(fingers.has(e.pointerId))cancelDrag()}
 window.addEventListener('blur',cancelDrag)
 document.addEventListener('visibilitychange',()=>{if(document.hidden)cancelDrag();else extremes()})
 eu.addEventListener('wheel',e=>{e.preventDefault();adjust(...point(e),-Math.sign(e.deltaY)*Math.min(.6,Math.abs(e.deltaY)*(e.deltaMode?.12:.003)))},{passive:false})
 id('zoomIn').onclick=()=>adjust(W/2,H/2,.8)
 id('zoomOut').onclick=()=>adjust(W/2,H/2,-.8)
 id('earthHome').onclick=()=>{extra.focusCountry('');clearTimeout(settle);serial++;rows=[];towns=[];areaKey=semantic='';selected=marker=station=null;showReport();fly(flat?0:homeLon,flat?0:homeLat,0)}
 id('earthFlat').onclick=e=>{pauseSpin();flat=!flat;spinUI();e.target.textContent=flat?'3D':'2D';if(!zoom)id('earthHome').click();else locate()}
 style.onchange=earthUpdate
 countries.onchange=()=>{const v=atlas.find(a=>a.c===countries.value);if(v)pick(v)}
 let searchId=0
 go.onclick=async()=>{
  const text=query.value.trim(),n=++searchId
  if(text.length<2)return
  results.hidden=false;results.replaceChildren(new Option('…',''))
  try{
   const r=await request('https://geocoding-api.open-meteo.com/v1/search?'+new URLSearchParams({name:text,count:15,language:en()?'en':'de'}))
   const found=(await r.json()).results||[]
   if(n!==searchId)return
   results.replaceChildren(new Option(found.length?tr('Ort auswählen','Select a place'):tr('Kein Ergebnis','No results'),''),...found.map((v,i)=>new Option([v.name,v.admin1,v.country].filter(Boolean).join(' · '),i)))
   results.onchange=()=>{
    const a=found[results.value]
    if(!a)return
    const v=atlas.find(v=>contains(v,a.longitude,a.latitude))
    if(v){regions(v);countries.value=v.c}
    town({n:a.name,x:a.longitude,y:a.latitude},true)
   }
  }catch{results.replaceChildren(new Option(tr('Suche nicht verfügbar','Search unavailable'),''))}
 }
 query.onkeydown=e=>{if(e.key==='Enter')go.click()}
 async function observations(){
  try{
   obs=await (await request(home+'globe/stations.json')).json()
  }catch{}
  updateStation()
  extremes();showList();earthUpdate()
 }
 async function temperature(){
  const items=frames.ifs||[],row=items[nearest(items,now())]
  if(row)try{temps={data:await bytes(row,'ifs'),t:row[0]};earthUpdate()}catch{}
 }
 function initAtlas(){
  loadCities();loadNight()
  tile('blue',home+'globe/blue.jpg')
  if(W>=640||innerWidth>=760||devicePixelRatio>1.5)tile('marble',home+'globe/marble.jpg')
  if(!zonePaths)extra.binary('zone-lines').then(({meta})=>{zonePaths=meta;equatorMinute=-1;paintKey='';earthUpdate()}).catch(()=>{})
  json('globe/atlas.json').then(data=>{atlas=data;cityView='';atlasError=false;localize();earthUpdate()}).catch(()=>{atlasError=true;showList()})
  observations()
 }
 id('refreshData').addEventListener('click',()=>{initAtlas();loadLocal(true)})
 setInterval(()=>{
  if(document.hidden)return
  if(station&&!fresh(station)){station=null;showReport()}
  if(localScale()||station?.[15]){
   loadLocal()
   if(!dragging){showList();earthUpdate()}
  }
 },60000)
 setInterval(()=>{if(!document.hidden)observations()},600000)
 // Keep the selected story still while it is being read or clicked.
 const newsBar=ui('wxHeadlines','<div class="wxFeed"><a rel="noopener noreferrer"></a></div><button type="button"></button>')
 const article=newsBar.querySelector('a'),pauseNews=newsBar.querySelector('button'),lane=article.parentElement
 id('ticker').after(newsBar)
 article.target=window.Region?'_self':'_blank'
 let pendingReports=null,reports=[],story=0,scrollNews,newsTimer,holdNews=false,fetching=false
 const sourceHosts={'GDACS':'www.gdacs.org','wetter.com':'www.wetter.com','tagesschau':'www.tagesschau.de'}
 const hzBand=ui('hzBand','<div><small></small><strong></strong><small></small></div><canvas width="380" height="90"></canvas><div></div><div></div>')
 hzBand.dataset.original=''
 newsBar.after(hzBand)
 let regional={},german={},highlights={},tech=[],loadingFacts=false
 const stampHz=t=>new Date(t*1000).toLocaleString(en()?'en-GB':'de-DE',{timeZone:'Europe/Berlin',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit'})
 const fmtHz=v=>v.toLocaleString(en()?'en-GB':'de-DE',{minimumFractionDigits:4,maximumFractionDigits:4})+' Hz'
 const dayHz=document.createElement('dialog')
 dayHz.id='dayHz'
 dayHz.setAttribute('aria-labelledby','hzTitle')
 dayHz.innerHTML='<div class="hzHead"><strong id="hzTitle"></strong><button type="button" autofocus>×</button></div><div class="hzStats"><button></button><button></button></div><canvas></canvas><div class="hzRead"></div><small></small>'
 document.body.append(dayHz)
 const [hzHead,hzStats,hzPlot,hzRead,hzNote]=dayHz.children
 const hzRanges=document.createElement('div')
 hzRanges.className='hzRanges'
 hzRanges.setAttribute('role','group')
 hzHead.after(hzRanges)
 const periods=[1,6,12,24,168]
 let hours=24
 try{const saved=Number(localStorage.getItem('ttn-hz-hours'));if(periods.includes(saved))hours=saved}catch{}
 for(const h of periods){
  const button=document.createElement('button')
  button.type='button'
  button.onclick=()=>{
   hours=h;hzPick=null
   try{localStorage.setItem('ttn-hz-hours',String(h))}catch{}
   paintDay()
  }
  hzRanges.append(button)
 }
 hzHead.lastChild.onclick=()=>dayHz.close()
 dayHz.onclick=e=>{
  if(e.target===dayHz){const r=dayHz.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dayHz.close()}}
 hzBand.tabIndex=0
 hzBand.setAttribute('role','button')
 hzBand.setAttribute('aria-haspopup','dialog')
 let hzPick=null
 hzBand.onclick=()=>{hzPick=null;dayHz.showModal();paintDay()}
 hzBand.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();hzBand.click()}}
 new ResizeObserver(()=>{if(dayHz.open)paintDay()}).observe(hzPlot)
 function paintDay(){
  const end=now(),duration=hours*3600,start=end-duration,week=hours===168
  const samples=new Map(week?german.frWeek||[]:[])
  for(const [t,v] of german.frDay||[])samples.set(t,v)
  for(const [t,v] of german.fr?.v||[])samples.set(t,v)
  const rows=[...samples].filter(([t,v])=>t>=start&&t<=end&&Number.isFinite(v)).sort((a,b)=>a[0]-b[0])
  const period=h=>h===168?tr('7 Tage','7 days'):h+' '+(h===1?tr('Stunde','hour'):tr('Stunden','hours'))
  hzHead.firstChild.textContent=tr('Netzfrequenz','Grid frequency')+' · '+period(hours)
  hzRanges.ariaLabel=tr('Zeitraum','Time range')
  periods.forEach((h,i)=>{
   const btn=hzRanges.children[i]
   btn.textContent=h===168?period(h):h+' h'
   btn.ariaLabel=period(h)
   btn.setAttribute('aria-pressed',String(h===hours))
  })
  hzHead.lastChild.ariaLabel=tr('Schließen','Close')
  const theme=getComputedStyle(dayHz),ink=theme.color,accent=theme.getPropertyValue('--accent').trim()||'#1298ac'
  const lo='#1688ef',hi='#f06932'
  const w=hzPlot.clientWidth,h=hzPlot.clientHeight,d=Math.min(devicePixelRatio||1,3)
  hzPlot.width=w*d;hzPlot.height=h*d
  const c=hzPlot.getContext('2d')
  c.scale(d,d)
  const l=48,r=w-9,b=h-26,mid=(b+10)/2
  let min=rows[0],max=rows[0]
  for(const a of rows){if(a[1]<min[1])min=a;if(a[1]>max[1])max=a}
  const range=Math.max(.066,50-(min?.[1]??50)+.009,(max?.[1]??50)-50+.009)
  const x=t=>l+(r-l)*(t-start)/duration,y=v=>mid-(v-50)*(mid-10)/range
  const fmt=v=>v.toLocaleString(en()?'en-GB':'de-DE',{minimumFractionDigits:2})
  const line=(x1,y1,x2,y2,color,width=1)=>{c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()}
  c.font='11px system-ui';c.textAlign='right';c.textBaseline='middle'
  for(const [v,col,edge] of [[49.95,lo,b],[50.05,hi,10],[50,ink,null]]){
   if(edge){c.fillStyle=col+'20';c.fillRect(l,y(v),r-l,edge-y(v))}
   c.setLineDash([4,3]);line(l,y(v),r,y(v),col);c.setLineDash([])
   c.fillStyle=ink;c.fillText(fmt(v),l-6,y(v))
  }
  c.textAlign='center'
  const step=({1:600,6:3600,12:7200,24:10800,168:86400})[hours]*(w<520?2:1)
  const ticks=new Intl.DateTimeFormat(en()?'en-GB':'de-DE',{timeZone:'Europe/Berlin',...(week?{day:'2-digit',month:'2-digit'}:{hour:'2-digit',minute:'2-digit'})})
  for(let t=Math.ceil(start/step)*step;t<end;t+=step){
   if(x(t)>r-20)continue
   c.globalAlpha=.15;line(x(t),10,x(t),b,ink);c.globalAlpha=1
   c.fillText(ticks.format(t*1000),x(t),b+14)
  }
  c.beginPath();c.strokeStyle=accent;c.lineWidth=1.1
  rows.forEach(([t,v],i)=>c[i&&t-rows[i-1][0]<=(week&&t<end-86400?600:65)?'lineTo':'moveTo'](x(t),y(v)))
  c.stroke()
  const dot=(a,color,size)=>{c.fillStyle=color;c.beginPath();c.arc(x(a[0]),y(a[1]),size,0,Math.PI*2);c.fill()}
  for(const a of rows)if(a[1]<49.95||a[1]>50.05)dot(a,a[1]<49.95?lo:hi,3)
  for(const [i,a,col,title] of [[0,min,lo,'↓ Min'],[1,max,hi,'↑ Max']]){
   const btn=hzStats.children[i]
   btn.style.borderLeft='4px solid '+col
   btn.disabled=!a
   btn.textContent=title+' · '+(a?fmtHz(a[1]):'—')
   if(a){const time=document.createElement('small');time.textContent=stampHz(a[0]);btn.append(time);btn.onclick=()=>select(a[0])}
  }
  hzNote.textContent=tr('Blau unter 49,95 Hz · Orange über 50,05 Hz · Berliner Zeit · Energy-Charts','Blue below 49.95 Hz · Orange above 50.05 Hz · Berlin time · Energy-Charts')
  if(rows.length&&(rows[0][0]>start+(week?600:90)||rows.at(-1)[0]<end-900))hzNote.textContent+=tr(' · Teilweise Daten',' · Partial data')
  if(!rows.length){hzRead.textContent=tr('Keine Messdaten für diesen Zeitraum','No readings in this period');hzPlot.onpointermove=hzPlot.onpointerdown=null;return}
  // Read the plotted line once. Moving the cursor only copies the bitmap.
  const base=document.createElement('canvas')
  base.width=hzPlot.width;base.height=hzPlot.height
  base.getContext('2d').drawImage(hzPlot,0,0)
  function select(t){
   hzPick=t
   const a=t===null?rows.at(-1):rows.reduce((a,p)=>Math.abs(p[0]-t)<Math.abs(a[0]-t)?p:a)
   c.clearRect(0,0,w,h);c.drawImage(base,0,0,w,h)
   line(x(a[0]),10,x(a[0]),b,ink)
   dot(a,ink,4);dot(a,a[1]<49.95?lo:a[1]>50.05?hi:accent,2.7)
   hzRead.textContent=stampHz(a[0])+' · '+fmtHz(a[1])
  }
  select(hzPick)
  hzPlot.onpointerdown=hzPlot.onpointermove=e=>select(start+duration*(e.clientX-hzPlot.getBoundingClientRect().left-l)/(r-l))
 }
 function drawFrequency(){
  hzBand.title=tr('Frequenzverlauf öffnen','Open frequency chart')
  if(dayHz.open)paintDay()
  const [main,spark,low,high]=hzBand.children,rows=german.fr?.v||[]
  const last=rows.at(-1),log=german.excursions||{}
  main.firstChild.textContent=tr('Netzfrequenz · Kontinentaleuropa','Grid frequency · Continental Europe')
  main.children[1].textContent=last?fmtHz(last[1]):'— Hz'
  main.children[1].style.color=last&&Math.abs(last[1]-50)>.05?'#f4a44b':'var(--accent)'
  main.lastChild.textContent=last?(now()-last[0]>300?tr('Stand · ','As of '):'')+stampHz(last[0])+' Berlin':tr('Keine Messung','No reading')
  for(const [el,dir,bound,sign,strong] of [[low,'low',49.95,'↓','deep'],[high,'high',50.05,'↑','peak']]){
   const r=log[dir]||rows.findLast(a=>dir==='low'?a[1]<bound:a[1]>bound)
   const title=document.createElement('small'),val=document.createElement('b'),when=document.createElement('small')
   title.textContent=sign+' '+(dir==='low'?tr('Zuletzt unter ','Last below '):tr('Zuletzt über ','Last above '))+bound.toLocaleString(en()?'en-GB':'de-DE')+' Hz'
   val.textContent=r?fmtHz(r[1]):'—'
   when.textContent=r?stampHz(r[0])+' Berlin':tr('Kein Treffer im Verlauf','No recorded event')
   el.replaceChildren(title,val,when)
   if(log[strong]){
    const more=document.createElement('small')
    more.textContent=sign+' '+fmtHz(log[strong][1])+' · '+stampHz(log[strong][0])
    el.append(more)
   }
  }
  const ctx=spark.getContext('2d')
  ctx.clearRect(0,0,380,90)
  spark.title=tr('Messverlauf · 50 Hz mittig','Recorded frequency · 50 Hz centre')
  ctx.strokeStyle='#7fa0bd88';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(0,45);ctx.lineTo(380,45);ctx.stroke()
  if(rows.length<2)return
  const spread=Math.max(.05,...rows.map(r=>Math.abs(r[1]-50)))
  ctx.strokeStyle=getComputedStyle(hzBand).getPropertyValue('--accent').trim()||'#45cdfc'
  ctx.lineWidth=2;ctx.beginPath()
  rows.forEach(([t,v],i)=>ctx[i&&t-rows[i-1][0]<10?'lineTo':'moveTo'](380*(t-rows[0][0])/Math.max(1,last[0]-rows[0][0]),45-41*(v-50)/spread))
  ctx.stroke()
 }
 function technical(){
  const out=[]
  const add=(source,t,title,ttl=14400)=>{if(t<=now()&&now()-t<ttl)out.push({source,t,title,en:title,technical:true,until:t+ttl})}
  const n=highlights.nuclear?.[0]
  if(n)add('IESO',n[2],tr('Ontario · Höchste stündliche Kernkraftleistung der drei erfassten Standorte','Ontario · Highest hourly nuclear output of the three reporting sites')+' · '+n[0]+' '+n[1].toLocaleString(en()?'en-GB':'de-DE')+' MW')
  if(highlights.pumps?.length){
   const [t,rows]=highlights.pumps,[[code,v]]=rows
   const country=atlas.find(a=>a.c===code)
   if(v>0)add('Energy-Charts',t,tr('Pumpspeicher · Höchste Einspeisung unter '+rows.length+' gemeldeten Ländern','Pumped storage · Highest generation among '+rows.length+' reporting countries')+' · '+(country?labels(country):code.toUpperCase())+' '+Math.round(v).toLocaleString(en()?'en-GB':'de-DE')+' MW')
  }
  const gen=german.gen?.v?.at(-1)
  if(gen)add('DE',gen[0],tr('Erneuerbare Energien · Anteil an der öffentlichen Erzeugung ','Renewable share of public generation ')+gen[2].toLocaleString(en()?'en-GB':'de-DE')+' % · Wind + Solar '+Math.round((gen[4][0]+gen[4][1])*1000).toLocaleString(en()?'en-GB':'de-DE')+' MW',28800)
  const price=german.pr?.v?.findLast(r=>r[0]<=now())
  if(price)add('DE-LU',price[0],tr('Börsenstrompreis ','Day-ahead electricity price ')+price[1].toLocaleString(en()?'en-GB':'de-DE')+' ct/kWh',900)
  tech=out
 }
 async function refreshFacts(){
  if(loadingFacts||document.hidden)return
  loadingFacts=true
  const local=/\/v\d+\.\d+\.\d+\//.test(location.pathname)
  const root=local?'../':home
  const get=path=>request(path).then(r=>r.json()).catch(()=>null)
  try{
   const [d,e,h]=await Promise.all([get(root+'daten.json'),get(root+'europa.json'),get(home+'globe/highlights.json')])
   window.dispatchEvent(new CustomEvent('ttnfacts',{detail:[d?.fr?.v?.at(-1)?.[0]||0,!!e,!!h]}))
   if(d)german=d
   if(e)regional=e
   if(h)highlights=h
   drawFrequency();technical();extra.panel(true)
   if(!scrollNews)showNews()
  }finally{loadingFacts=false}
 }
 window.addEventListener('ttnlanguage',()=>{drawFrequency();technical()})
 id('refreshData').addEventListener('click',refreshFacts)
 setInterval(refreshFacts,location.pathname.includes('/v4.')?60000:300000)
 function newsControls(){
  pauseNews.textContent=holdNews?'▶':'Ⅱ'
  pauseNews.title=pauseNews.ariaLabel=holdNews?tr('Meldungen abspielen','Play headlines'):tr('Meldungen anhalten','Pause headlines')
  const stop=holdNews||document.hidden
  if(scrollNews){if(stop)scrollNews.pause();else if(scrollNews.playState!=='finished')scrollNews.play()}
 }
 function showNews(){
  scrollNews?.cancel();scrollNews=null
  const weather=reports.filter(r=>r.t>now()-604800&&r.t<now()+120&&(en()?r.en:r.title))
  const facts=tech.filter(r=>r.until>now()),list=[]
  for(let i=0;i<Math.max(weather.length,facts.length);i++){
   if(facts.length)list.push(facts[i%facts.length])
   if(weather[i])list.push(weather[i])
  }
  story=story%Math.max(1,list.length)
  const r=list[story]
  pauseNews.hidden=!r
  if(!r){
   article.removeAttribute('href');article.removeAttribute('title')
   article.textContent=fetching?'…':tr('Keine aktuellen Wettermeldungen','No current weather reports')
   return
  }
  if(r.technical)article.removeAttribute('href');else article.href=r.url
  const credit=document.createElement('b'),headline=en()?r.en:r.title
  const day=new Date(r.t*1000).toLocaleDateString(en()?'en-GB':'de-DE',{day:'2-digit',month:'2-digit',timeZone:'Europe/Berlin'})
  credit.textContent=r.source+' · '+(r.technical?date(r.t)+' Berlin':day)
  article.replaceChildren(credit,document.createTextNode(headline+(r.technical?'':' ↗')))
  article.title=headline+' · '+r.source
  const width=article.scrollWidth,box=lane.clientWidth
  if(!box)return
  const dx=Math.max(0,width-box),duration=6500+dx/52*1000
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
  // Keep automatic rotation even when the OS requests less motion.
  const start={transform:'translateX(0)',opacity:1},end={transform:'translateX(-'+dx+'px)',opacity:1}
  const frames=[start,{...start,offset:3000/duration,easing:reduced?'steps('+Math.max(1,Math.ceil(dx/Math.max(1,box*.8)))+')':'linear'},
   {...end,offset:1-3500/duration},{...end,offset:1-300/duration},
   reduced?end:{transform:'translateX(-'+(dx+30)+'px)',opacity:0}]
  scrollNews=article.animate(frames,{duration,iterations:dx>0?3:1,fill:'forwards'})
  scrollNews.onfinish=e=>{
   if(e.target!==scrollNews)return
   if(pendingReports){
    reports=pendingReports;pendingReports=null;story=0
   }else story++
   showNews()
  }
  newsControls()
 }
 pauseNews.onclick=()=>{holdNews=!holdNews;newsControls()}
 document.addEventListener('visibilitychange',()=>{
  newsControls()
  if(!document.hidden&&!reports.length)refreshHeadlines()
 })
 window.addEventListener('ttnlanguage',showNews)
 new ResizeObserver(()=>{clearTimeout(newsTimer);newsTimer=setTimeout(showNews,120)}).observe(lane)
 async function refreshHeadlines(){
  if(fetching||document.hidden)return
  fetching=true
  try{
   const rows=await (await request(home+'globe/weather-news.json')).json()
   const safe=rows.filter(r=>{
    try{const u=new URL(r.url);return u.protocol==='https:'&&u.host===sourceHosts[r.source]&&!u.username&&!u.password&&Number.isFinite(r.t)&&typeof r.title==='string'}catch{return false}
   })
   if(JSON.stringify(safe)===JSON.stringify(reports))pendingReports=null
   else if(scrollNews&&reports.length)pendingReports=safe
   else{reports=safe;story=0;showNews()}
  }catch{}finally{fetching=false;if(!reports.length)showNews()}
 }
 refreshHeadlines()
 id('refreshData').addEventListener('click',refreshHeadlines)
 setInterval(refreshHeadlines,900000)
 localize();initAtlas();drawFrequency();refreshFacts();earthUpdate()
