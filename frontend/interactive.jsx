import React,{useEffect,useRef} from 'react'
import {ArrowUpRight} from 'lucide-react'
import {Genie} from './art'

export function Mascot(){
 const button=useRef(null)
 const canvas=useRef(null)
 useEffect(()=>{
   let disposed=false,cleanup
   const motion=matchMedia('(prefers-reduced-motion: reduce)')
   const stopEffects=()=>{
     if(motion.matches)button.current.getAnimations({subtree:true}).forEach(a=>a.cancel())
   }
   motion.addEventListener('change',stopEffects)
   import('./scene').then(({mount})=>{
     if(!disposed)cleanup=mount(canvas.current,button.current)
   }).catch(()=>{/* The inline illustration works without WebGL or the optional chunk. */})
   return ()=>{disposed=true;motion.removeEventListener('change',stopEffects);cleanup?.()}
 },[])
 function greet(e){
   if(matchMedia('(prefers-reduced-motion: reduce)').matches)return
   const svg=e.currentTarget.querySelector('svg')
   if(!canvas.current.dataset.ready)svg.animate(
     [{transform:'translateY(0)'},{transform:'translateY(-14px) rotate(-7deg)'},{transform:'translateY(0)'}],
     {duration:620,easing:'ease-out'})
   for(const [i,dot] of Array.from(e.currentTarget.querySelectorAll('i')).entries()){
     const a=i*Math.PI/4
     dot.animate([{opacity:0,transform:'scale(0)'},{offset:.25,opacity:1},
       {opacity:0,transform:'translate('+Math.cos(a)*110+'px,'+Math.sin(a)*88+'px) scale(1.4) rotate(100deg)'}],
       {duration:650,easing:'ease-out'})
   }
 }
 return <button className="mascot" ref={button} onClick={greet} aria-label="Say hi to Genie">
   <canvas ref={canvas} aria-hidden="true"/><Genie/>
   {Array.from({length:8},(_,i)=><i key={i}/>)}
 </button>
}

function tilt({currentTarget:el,clientX,clientY,pointerType}){
 if(pointerType==='touch'||matchMedia('(prefers-reduced-motion: reduce)').matches)return
 const rect=el.getBoundingClientRect()
 const x=(clientX-rect.left)/rect.width, y=(clientY-rect.top)/rect.height
 el.style.setProperty('--ry',(x-.5)*13+'deg')
 el.style.setProperty('--rx',(.5-y)*14+'deg')
 el.style.setProperty('--shine',100*x+'%')
}
function reset({currentTarget:el}){
 for(const prop of ['--rx','--ry','--shine'])el.style.removeProperty(prop)
}

export function Prompt({example:[icon,name,sub,text],busy,send}){
 return <button disabled={busy} onClick={()=>send(text)} onPointerMove={tilt}
   onPointerLeave={reset} onPointerCancel={reset}>
   <span aria-hidden="true">{icon}</span><div>{name}<small>{sub}</small></div><ArrowUpRight/>
 </button>
}

export function flyToCart(el){
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return
 const target=document.querySelector(matchMedia('(max-width:800px)').matches?'.account .mobile':'.bagtitle .pill')
 if(!target||!el?.isConnected)return
 const from=el.getBoundingClientRect(),to=target.getBoundingClientRect()
 const x=to.left+to.width/2-from.left-from.width/2,y=to.top+to.height/2-from.top-from.height/2
 const badge=document.createElement('span')
 badge.className='flying'
 badge.ariaHidden='true'
 badge.textContent='+1'
 badge.style.left=from.left+from.width/2-16+'px'
 badge.style.top=from.top+from.height/2-16+'px'
 document.body.appendChild(badge)
 const motion=matchMedia('(prefers-reduced-motion: reduce)')
 const animation=badge.animate([{transform:'scale(.65)'},{transform:'translate('+x*.44+'px,'+(y*.5-60)+'px) scale(1.12)'},
   {transform:'translate('+x+'px,'+y+'px) scale(.4)'}],{duration:540,easing:'ease-in-out'})
 const cancel=()=>animation.cancel()
 const clear=()=>{badge.remove();motion.removeEventListener('change',cancel)}
 motion.addEventListener('change',cancel)
 animation.onfinish=()=>{clear();if(!motion.matches)target.animate([{transform:'scale(1.28)'},{transform:'scale(1)'}],240)}
 animation.oncancel=clear
}
