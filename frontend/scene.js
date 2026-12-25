import * as T from 'three'

// Everything in the bowl is geometry. Local coordinates keep the eyes and
// smile attached to the face as the character looks around.
export function mount(canvas,button) {
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true})
  if(!gl) return
  const renderer=new T.WebGLRenderer({canvas,context:gl,alpha:true,antialias:true})
  renderer.setPixelRatio(Math.min(devicePixelRatio,2))
  renderer.setSize(480,280,false)
  const scene=new T.Scene()
  const camera=new T.OrthographicCamera(-4.2,4.2,2.45,-2.45,.1,40)
  camera.position.set(0,1.8,13)
  camera.lookAt(0,0,0)
  scene.add(new T.HemisphereLight(0xfff6ed,0xffc9af,1.8))
  for(const [color,intensity,x,y,z] of [[0xfff3da,2.25,-4,7,4],[0xffdc9e,3.4,3,4,-3],[0xffffff,.62,5,0,3]]){
    const light=new T.DirectionalLight(color,intensity)
    light.position.set(x,y,z)
    scene.add(light)
  }
  function group(parent,x=0,y=0,z=0){
    const g=new T.Group()
    g.position.set(x,y,z)
    parent.add(g)
    return g
  }
  const materials=new Map()
  function mesh(parent,geometry,color,x=0,y=0,z=0){
    if(!materials.has(color))materials.set(color,new T.MeshStandardMaterial({
      color,roughness:color===ink?.28:.39,side:T.DoubleSide
    }))
    const obj=new T.Mesh(geometry,materials.get(color))
    obj.position.set(x,y,z)
    parent.add(obj)
    return obj
  }
  const ink=0x35171b,orange=0xff5620,cream=0xfff5e6,gold=0xffa00d
  const globe=new T.SphereGeometry(1,32,24)
  function ball(g,c,x,y,z,w,h=w,d=w){
    const b=mesh(g,globe,c,x,y,z)
    b.scale.set(w,h,d)
    return b
  }
  function line(g,c,r,points){
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)))
    return mesh(g,new T.TubeGeometry(curve,24,r,10,false),c)
  }
  function ring(g,c,y,r,t){
    const m=mesh(g,new T.TorusGeometry(r,t,16,80),c,0,y)
    m.rotation.x=Math.PI/2
  }
  const root=group(scene), bowl=group(root), face=group(root,0,.32,0)
  // Porcelain foot, curved body, glaze bands and rolled lip.
  mesh(bowl,new T.LatheGeometry([[0,-1.88],[.57,-1.88],[.62,-1.83],[.62,-1.72],
    [.89,-1.62],[1.14,-1.46],[1.36,-1.22],[1.52,-.91],[1.56,-.67],[1.46,-.65],
    [1.4,-.88],[1.26,-1.15],[.9,-1.46],[0,-1.66]].map(p=>new T.Vector2(...p)),80),cream)
  ring(bowl,0xf35428,-1.02,1.47,.057)
  ring(bowl,0xffac36,-1.15,1.412,.022)
  ring(bowl,cream,-.665,1.549,.093)
  ring(bowl,0xe34a26,-1.837,.591,.035)
  ball(bowl,0xffae25,0,-.715,0,1.489,.12,1.489)
  for(let i=0;i<2;i++){
    const stick=group(bowl,1.02+i*.16,-.71,-.36)
    stick.rotation.z=-.48-i*.28
    const length=i?2:2.33
    mesh(stick,new T.CylinderGeometry(.077,.042,length,16),0x78321e,0,length/2)
    for(const n of [.14,.26])mesh(stick,new T.CylinderGeometry(.079,.079,.054,16),gold,0,length-n)
  }
  // A continuous curved flame silhouette, bending away at the tip.
  const curve=new T.CatmullRomCurve3([[0,-1.3,0],[.89,-.96,0],[1.16,-.48,0],
    [1.15,.04,0],[.91,.53,.02],[.49,.95,.08],[.22,1.29,.05],[.079,1.57,-.08],[0,1.68,-.2]]
    .map(p=>new T.Vector3(...p)))
  const points=curve.getPoints(64)
  const body=new T.LatheGeometry(points.map(p=>new T.Vector2(Math.max(0,p.x),p.y)),72)
  const positions=body.attributes.position
  for(let i=0;i<positions.count;i++){
    const p=points[i%points.length]
    positions.setX(i,positions.getX(i)+p.z*1.8)
  }
  body.computeVertexNormals()
  mesh(face,body,orange)
  const eyes=[]
  for(const side of [-1,1]){
    const eye=group(face,side*.432,-.065,1.076)
    eyes.push(eye)
    ball(eye,ink,0,0,0,.112,.17,.086)
    ball(eye,0xffffff,-.026,.064,.076,.034)
    const cheek=ball(face,0xff856b,side*.748,-.316,.883,.183,.087,.046)
    cheek.rotation.y=side*.69
    ball(bowl,0xff702d,side*.865,-.545,1.19,.273,.228,.26)
  }
  line(face,ink,.045,[[-.174,-.296,1.166],[0,-.417,1.166],[.174,-.296,1.166]])
  for(const side of [-1,1])ball(face,ink,.174*side,-.296,1.166,.045)
  const glint=ball(face,0xffb767,-.61,.47,.739,.064,.16,.045)
  glint.rotation.z=-.62
  glint.rotation.y=-.56
  const extras=[]
  function star(x,y,r){
    const s=new T.Shape()
    s.moveTo(0,1)
    s.quadraticCurveTo(.12,.12,.83,0)
    s.quadraticCurveTo(.12,-.12,0,-1)
    s.quadraticCurveTo(-.12,-.12,-.83,0)
    s.quadraticCurveTo(-.12,.12,0,1)
    const item=mesh(scene,new T.ExtrudeGeometry(s,{depth:.15,bevelSegments:4,bevelSize:.075,bevelThickness:.09}),gold,x,y)
    item.scale.setScalar(r)
    extras.push({item,x,y})
  }
  star(-2.18,.66,.36);star(1.61,1.58,.24);star(2.64,-.75,.22)
  function herb(x,y,angle){
    const leaf=group(scene,x,y,0)
    const shape=group(leaf)
    shape.rotation.z=angle
    ball(shape,0x66b840,0,0,0,.19,.391,.092)
    line(shape,0xabe568,.014,[[0,-.35,.051],[0,0,.096],[0,.29,.066]])
    extras.push({item:leaf,x,y})
  }
  herb(-2.62,-.72,.96);herb(2.93,.33,-.8)
  for(const [x,y,r,c] of [[-3.01,.12,.08,gold],[-1.4,1.36,.093,orange],[2.3,1.42,.07,gold],[-1.94,-1.2,.065,orange]]){
    extras.push({item:ball(scene,c,x,y,0,r),x,y})
  }
  const motion=matchMedia('(prefers-reduced-motion: reduce)')
  let raf=0,last=0,lookX=0,lookY=0,x=0,y=0,jump=-5000,visible=true
  function point(e){
    const r=canvas.getBoundingClientRect()
    lookX=T.MathUtils.clamp((e.clientX-r.left-r.width/2)/(r.width*.8),-1,1)
    lookY=T.MathUtils.clamp((e.clientY-r.top-r.height/2)/r.height,-1,1)
  }
  function bounce(){jump=performance.now()}
  function reset(){lookX=lookY=0}
  function render(now){
    const still=motion.matches
    if(!still&&visible)raf=requestAnimationFrame(render)
    if(!still&&now-last<31)return
    last=now
    const t=still?0:now/1000
    const phase=still?1:Math.min(1,(now-jump)/820)
    const pop=Math.sin(phase*Math.PI)**2
    x=still?0:x+(lookX-x)*.12
    y=still?0:y+(lookY-y)*.12
    root.position.y=.065*Math.sin(2.2*t)+.24*pop
    root.rotation.z=.026*Math.sin(t*1.8)+.14*Math.sin(phase*2*Math.PI)*pop
    root.rotation.y=x*.16
    face.rotation.y=x*.32
    face.rotation.x=y*.24-.065
    face.position.y=.304+.049*Math.sin(2.2*t-.55)+.14*pop
    const blink=Math.pow(Math.max(0,Math.cos(t*1.72+2)),150)
    eyes.forEach((eye,i)=>eye.scale.y=Math.max(.1,1-blink-(i?pop:0)))
    extras.forEach(({item,x:cx,y:cy},i)=>{
      item.rotation.y=.48*Math.sin(t*1.65+i)+pop*3.14
      item.position.set(cx*(1+.19*pop)+x*.15,cy+Math.sin(t*2+i)*.094+pop*.21,0)
    })
    renderer.render(scene,camera)
    canvas.dataset.ready='true'
  }
  function resume(){
    cancelAnimationFrame(raf)
    if(visible)render(performance.now())
  }
  const observer=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;resume()})
  observer.observe(canvas)
  window.addEventListener('pointermove',point,{passive:true})
  document.addEventListener('pointerleave',reset)
  button.addEventListener('click',bounce)
  motion.addEventListener('change',resume)
  resume()
  return ()=>{
    cancelAnimationFrame(raf)
    observer.disconnect()
    document.removeEventListener('pointerleave',reset)
    window.removeEventListener('pointermove',point)
    button.removeEventListener('click',bounce)
    motion.removeEventListener('change',resume)
    const geometry=new Set()
    scene.traverse(obj=>{if(obj.geometry)geometry.add(obj.geometry)})
    geometry.forEach(item=>item.dispose())
    materials.forEach(item=>item.dispose())
    renderer.dispose()
    renderer.forceContextLoss()
  }
}
