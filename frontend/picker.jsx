import React,{useEffect,useId,useLayoutEffect,useRef,useState} from 'react'
import {Check,ChevronDown,Leaf,Drumstick,Egg,Sprout} from 'lucide-react'
import landmarks from './landmarks.jpg'
import './picker.css'

const icons={veg:Leaf,nonveg:Drumstick,jain:Sprout,eggetarian:Egg}
const hints={veg:'No meat, fish or eggs',jain:'Vegetarian and marked Jain-friendly',eggetarian:'Vegetarian dishes and eggs',nonveg:'All dietary categories'}
// Explicit positions in the three-column artwork keep the menu order independent.
export const cityChoices=[
 ['Bengaluru','Vidhana Soudha',0],['Mumbai','Gateway of India',1],
 ['Chennai','Kapaleeshwarar Temple',2],['Delhi','India Gate',3],
 ['Pune','Shaniwar Wada',4],['Hyderabad','Charminar',5]
].map(([value,hint,tile])=>({value,label:value,hint,tile}))

export function CityArt({city}){
 const choice=cityChoices.find(o=>o.value===city)
 if(!choice)return null
 const {tile,hint}=choice
 return <span className="city-art" title={hint} aria-hidden="true">
  <img src={landmarks} alt="" draggable="false"
   style={{left:-100*(tile%3)+'%',top:-100*Math.floor(tile/3)+'%',
           '--center':((tile%3+.5)/3*100)+'% '+(tile<3?25:75)+'%'}}/>
 </span>
}
export const diets={veg:'Vegetarian',jain:'Jain',eggetarian:'Eggetarian',nonveg:'Non-vegetarian'}
export const dietChoices=Object.entries(diets).map(([value,label])=>({value,label,hint:hints[value]}))

// A native popover stays above scroll containers without moving keyboard focus
// outside its owning dialog. The trigger retains focus for listbox navigation.
export function Picker({label,options,value,onChange,kind='field',disabled=false}){
 const id=useId(), trigger=useRef(null),menu=useRef(null),prefix=useRef({text:'',time:0})
 const [open,toggle]=useState(false)
 const [active,highlight]=useState(0)
 const current=Math.max(0,options.findIndex(o=>o.value===value))
 const selected=options[current]
 const isCity=options===cityChoices
 const Icon=icons[value]
 const close=()=>toggle(false)
 function start(){
  highlight(current)
  toggle(true)
 }
 function choose(i){
  if(!options[i])return
  close()
  trigger.current.focus({preventScroll:true})
  if(options[i].value!==value)onChange(options[i].value)
 }
 useLayoutEffect(()=>{
  if(!open)return
  const list=menu.current,button=trigger.current
  list.showPopover?.()
  function position(){
   const r=button.getBoundingClientRect()
   const w=Math.min(innerWidth-24,Math.max(r.width,isCity?282:264))
   const height=isCity?438:340
   const above=r.top-18,below=innerHeight-r.bottom-18
   const up=below<Math.min(height,list.scrollHeight)&&above>below
   Object.assign(list.style,{
    width:w+'px',left:Math.max(12,Math.min(r.left,innerWidth-w-12))+'px',
    maxHeight:Math.max(80,Math.min(height,up?above:below))+'px',
    top:up?'auto':r.bottom+6+'px',bottom:up?innerHeight-r.top+6+'px':'auto',
    transformOrigin:up?'bottom':'top'
   })
  }
  function outside(event){
   if(!list.contains(event.target)&&!button.contains(event.target))close()
  }
  position()
  document.addEventListener('pointerdown',outside,true)
  document.addEventListener('focusin',outside,true)
  window.addEventListener('resize',position)
  document.addEventListener('scroll',position,true)
  return ()=>{
   list.hidePopover?.()
   document.removeEventListener('pointerdown',outside,true)
   document.removeEventListener('focusin',outside,true)
   window.removeEventListener('resize',position)
   document.removeEventListener('scroll',position,true)
  }
 },[open])
 useLayoutEffect(()=>{
  if(open)menu.current.querySelectorAll('[role=option]')[active]?.scrollIntoView({block:'nearest'})
 },[open,active])
 function keys(e){
  const key=e.key
  if(key==='Tab'){close();return}
  if(key==='Escape'&&open){e.preventDefault();e.stopPropagation();close();return}
  if(key==='Enter'||key===' '){
   e.preventDefault()
   open?choose(active):start()
   return
  }
  if(['ArrowDown','ArrowUp','Home','End'].includes(key)){
   e.preventDefault()
   if(!open)start()
   const i=open?active:current
   highlight(key==='Home'?0:key==='End'?options.length-1:
     (i+(key==='ArrowDown'?1:-1)+options.length)%options.length)
  }else if(key.length===1&&!e.ctrlKey&&!e.altKey&&!e.metaKey){
   const now=performance.now()
   const text=(now-prefix.current.time<650?prefix.current.text:'')+key.toLowerCase()
   prefix.current={text,time:now}
   const i=options.findIndex(o=>o.label.toLowerCase().startsWith(text))
   if(i>=0){toggle(true);highlight(i)}
  }
 }
 return <div className={'picker '+kind}>
  {kind==='field'&&<span>{label}</span>}
  <button type="button" className="pick-trigger" ref={trigger} role="combobox" disabled={disabled}
   aria-label={label+', '+selected.label} aria-expanded={open} aria-controls={id}
   aria-activedescendant={open?id+'-'+active:undefined} aria-haspopup="listbox"
   onClick={()=>open?close():start()} onKeyDown={keys}>
    {isCity?<CityArt city={value}/>:Icon&&<Icon/>}<span>{selected.label}</span>
    {kind==='variant'&&<b>{options.length} options</b>}<ChevronDown/>
  </button>
  {open&&<div id={id} ref={menu} popover="manual" role="listbox" aria-label={label} className="pick-list">
   <div className="pick-caption">{label}</div>
   {options.map((o,i)=>{
    const Glyph=icons[o.value]
    return <div role="option" id={id+'-'+i} aria-selected={i===current} data-active={i===active}
      key={o.value} onPointerMove={e=>{if(e.pointerType==='mouse')highlight(i)}}
      onMouseDown={e=>e.preventDefault()} onClick={()=>choose(i)}>
      {isCity?<CityArt city={o.value}/>:Glyph&&<span className={'pick-icon '+o.value}><Glyph/></span>}
      <div>{o.label}{o.hint&&<small>{o.hint}</small>}</div>
      {o.price&&<b>₹{o.price}</b>}
      {i===current&&<Check/>}
    </div>
   })}
  </div>}
 </div>
}
