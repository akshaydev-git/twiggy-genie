import React,{useRef,useEffect,useState,useMemo} from 'react'
import {Picker} from './picker'
import {ChevronLeft,ChevronRight,Clock3,Flame,Maximize2,Minus,Plus,Star,Utensils,X} from 'lucide-react'
const tile=(sheet,i)=>require('./tiles/'+sheet+'-'+i+'.webp')
import './dishes.css'

// Each 4 x 4 sheet has a matching second set with different plating.
const groups=[
 ['mains',[
 'Aloo Paratha','Bhel Puri','Butter Chicken','Chettinad Chicken',
 'Chicken Kathi Roll','Chilli Paneer','Chocolate Brownie','Chole Bhature',
 'Crab Masala','Dabeli','Dal Makhani','Egg Biryani',
 'Egg Fried Rice','Fish Fry','Fruit Custard','Grilled Chicken Bowl']],
 ['bowls',[
 'Gulab Jamun','Hyderabadi Chicken Biryani','Idli Sambar','Jeera Rice',
 'Kadai Paneer','Kung Pao Chicken','Lemon Rice','Millet Khichdi',
 'Mutton Biryani','Mysore Masala Dosa','Paneer Biryani','Paneer Butter Masala',
 'Paneer Tikka Salad','Pani Puri','Pav Bhaji','Peanut Chikki']],
 ['plates',[
 'Prawn Curry','Quinoa Salad','Rasmalai','Rava Upma',
 'Rogan Josh','Schezwan Fried Rice','Sprouts Chaat','Vada Pav',
 'Veg Dum Biryani','Veg Hakka Noodles','Veg Manchurian','Veg Thali',
 'Masala Dosa',null,null,'Medu Vada']]
]
const photos=new Map()
groups.forEach(([sheet,names])=>names.forEach((name,i)=>{
 if(name)photos.set(name,[tile(sheet,i),tile(sheet+'-alt',i)])
}))
photos.set('Veg Thali (Coastal)',[tile('plates-alt',13)])
const base=d=>d.name.replace(/ \((Regular|Large|Combo|Special)\)$/,'')
const variant=d=>d.name.slice(base(d).length+2,-1)||'Classic'
// A stable, ID-based photo also works after reloading directly into the cart.
const shot=d=>Number(d.id.slice(1))%2
export function Photo({dish}){
 const image=photos.get(base(dish))
 const holder=useRef(null)
 const [near,setNear]=useState(false)
 useEffect(()=>{
  if(!holder.current||near)return
  const observer=new IntersectionObserver(([entry])=>{
   if(entry.isIntersecting){setNear(true);observer.disconnect()}
  },{rootMargin:'240px'})
  observer.observe(holder.current)
  return ()=>observer.disconnect()
 },[near,image])
 if(!image)return <Utensils/>
 return <span ref={holder} className="dish-crop" aria-hidden="true">{near&&
  <img key={dish.id} alt="" draggable="false" decoding="async" src={image[shot(dish)]||image[0]}/>}</span>
}
function Diet({dish}){
 return <span className={'diet-tag '+dish.veg_type}>{({veg:'Veg',egg:'Egg',nonveg:'Non-veg'})[dish.veg_type]}</span>
}
function Rating({value}){
 return <span className="dish-rating"><Star fill="currentColor"/>{value.toFixed(1)}</span>
}
function Details({dish}){
 return <div className="dish-facts">
  {dish.eta_minutes&&<span><Clock3/>{dish.eta_minutes} min</span>}
  <span><Flame/>Spice {dish.spice_level}/5</span>
 </div>
}
const allergens=d=>d.allergens.map(a=>a.replaceAll('_',' ')).join(', ')

function Controls({dish,cart,change,busy}){
 const qty=cart.items.find(i=>i.id===dish.id)?.quantity
 if(!qty)return <button className="choice add-food" disabled={busy} onClick={e=>change(dish.id,1,'add',e.currentTarget)}><Plus/>Add</button>
 return <div className="step" role="group" aria-label={dish.name}>
  <button aria-label="Decrease quantity" disabled={busy} onClick={()=>change(dish.id,qty-1)}><Minus/></button>
  <span aria-live="polite">{qty}</span>
  <button aria-label="Increase quantity" disabled={busy} onClick={()=>change(dish.id,qty+1)}><Plus/></button>
 </div>
}

export function CartItems({cart,inspect,...props}){
 return cart.items.map((d,index)=><div className="cart-dish" key={d.id}>
  <button className="cart-photo" aria-label={'View '+d.name} disabled={!d.price} onClick={()=>inspect(cart.items,index,cart.restaurant,true)}>
   <Photo dish={d}/>
  </button>
  <div><strong>{d.name}</strong><div className="cart-actions">
   <Controls dish={d} cart={cart} {...props}/><b>₹{d.subtotal??'—'}</b>
  </div></div>
 </div>)
}

// Keep restaurant ranking. Prefer dishes and images not yet featured in this
// result set, leaving all matching variants selectable at their original price.
export function Restaurants({places,...props}){
 const menus=useMemo(()=>{
  const seen=new Map()
  return places.map(r=>{
   const byName=new Map()
   for(const item of r.items){
    const key=base(item)
    if(!byName.has(key))byName.set(key,[])
    byName.get(key).push(item)
   }
   const options=[...byName.entries()].sort(([a],[b])=>
      (seen.get(a)?.count||0)-(seen.get(b)?.count||0))
   const cards=options.map(([name,items],i)=>{
    const last=seen.get(name)
    const first=items.find(d=>shot(d)!==last?.shot)||items[0]
    if(i<3)seen.set(name,{count:(last?.count||0)+1,shot:shot(first)})
    return {name,items,first}
   })
   return {...r,cards}
  })
 },[places])
 return menus.map(r=><Menu key={r.id} restaurant={r} {...props}/>)
}

function Menu({restaurant:r,inspect,...props}){
 const [expanded,expand]=useState(false)
 const [chosen,choose]=useState({})
 const cards=expanded?r.cards:r.cards.slice(0,3)
 const visible=cards.map(({name,items,first})=>
    items.find(d=>d.id===chosen[name])||items.find(d=>props.cart.items.some(i=>i.id===d.id))||first)
 return <div className="restaurant">
  <div className="row restaurant-head"><div><h3>{r.name}</h3><small>{r.cuisine}</small></div>
   <Rating value={r.rating}/>
   {r.cards.length>3&&<button className="link" aria-expanded={expanded} onClick={()=>expand(!expanded)}>{expanded?'Show less':'Full menu'} <ChevronRight/></button>}
  </div>
  <div className="dish-grid">{visible.map((d,index)=>
   <div className="dish-card" key={base(d)}>
    <button className="dish-photo" aria-label={'View '+d.name} onClick={()=>inspect(visible,index,r.name)}>
     <Photo dish={d}/><Diet dish={d}/><Maximize2/>
    </button>
    <div className="dish-body">
     <strong>{cards[index].items.length>1?base(d):d.name}</strong>
     <Details dish={d}/>
     {d.allergens.length>0&&<small>Contains {allergens(d)}</small>}
     {cards[index].items.length>1&&<Picker kind="variant" label={base(d)+' options'} value={d.id}
       disabled={props.busy} onChange={id=>choose({...chosen,[base(d)]:id})}
       options={cards[index].items.map(item=>({
        label:variant(item),value:item.id,price:item.price,
        hint:item.eta_minutes+' min · Spice '+item.spice_level+'/5 · ★ '+item.rating.toFixed(1)
       }))}/>}
     <div className="dish-footer"><b>₹{d.price}</b><Controls dish={d} {...props}/></div>
    </div>
   </div>)}</div>
 </div>
}

export function DishPreview({selection,close,cart,...props}){
 const ref=useRef(null)
 const [index,setIndex]=useState(selection.index)
 const items=selection.fromCart?cart.items:selection.items
 const dish=items[Math.min(index,items.length-1)]
 const advance=n=>setIndex(i=>(Math.min(i,items.length-1)+items.length+n)%items.length)
 useEffect(()=>{
  const dialog=ref.current
  dialog.showModal()
  return ()=>dialog.close()
 },[])
 useEffect(()=>{if(!dish?.price)close()},[dish])
 return <dialog ref={ref} className="food-dialog" aria-label="Dish details" onCancel={close}
   onClick={e=>{if(e.target===ref.current)close()}}
   onKeyDown={e=>{if(e.key==='ArrowLeft')advance(-1);if(e.key==='ArrowRight')advance(1)}}>
  {dish?.price&&<div>
   <div className="food-hero">
    <Photo key={dish.id} dish={dish}/>
    <button className="dismiss" aria-label="Close photo" onClick={close}><X/></button>
    {items.length>1&&<>
     <button aria-label="Previous dish" onClick={()=>advance(-1)}><ChevronLeft/></button>
     <button aria-label="Next dish" onClick={()=>advance(1)}><ChevronRight/></button>
    </>}
    <span>Illustrative image</span>
   </div>
   <div className="food-info" aria-live="polite">
    <div className="row"><Diet dish={dish}/>{selection.restaurant}<Rating value={dish.rating}/></div>
    <h2>{dish.name}</h2>
    <Details dish={dish}/>
    <small>{dish.allergens.length?'Contains '+allergens(dish):'No allergens listed in the menu'}</small>
    <div className="dish-footer"><b>₹{dish.price}</b><Controls dish={dish} cart={cart} {...props}/></div>
    {props.error&&<p role="alert">{props.error}</p>}
   </div>
  </div>}
 </dialog>
}
