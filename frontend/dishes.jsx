import React,{useRef,useEffect,useState} from 'react'
import {ChevronLeft,ChevronRight,Clock3,Flame,Maximize2,Minus,Plus,Star,Utensils,X} from 'lucide-react'
import mains from './food/mains.jpg'
import bowls from './food/bowls.jpg'
import plates from './food/plates.jpg'
import './dishes.css'

// Row-major cells in each local 4 x 4 photo sheet. Variants retain their own
// price, availability and dietary data, sharing only the base dish artwork.
const groups=[
 [mains,[
 'Aloo Paratha','Bhel Puri','Butter Chicken','Chettinad Chicken',
 'Chicken Kathi Roll','Chilli Paneer','Chocolate Brownie','Chole Bhature',
 'Crab Masala','Dabeli','Dal Makhani','Egg Biryani',
 'Egg Fried Rice','Fish Fry','Fruit Custard','Grilled Chicken Bowl']],
 [bowls,[
 'Gulab Jamun','Hyderabadi Chicken Biryani','Idli Sambar','Jeera Rice',
 'Kadai Paneer','Kung Pao Chicken','Lemon Rice','Millet Khichdi',
 'Mutton Biryani','Mysore Masala Dosa','Paneer Biryani','Paneer Butter Masala',
 'Paneer Tikka Salad','Pani Puri','Pav Bhaji','Peanut Chikki']],
 [plates,[
 'Prawn Curry','Quinoa Salad','Rasmalai','Rava Upma',
 'Rogan Josh','Schezwan Fried Rice','Sprouts Chaat','Vada Pav',
 'Veg Dum Biryani','Veg Hakka Noodles','Veg Manchurian','Veg Thali',
 'Masala Dosa',null,null,'Medu Vada']]
]
const photos=new Map()
for(const [url,names] of groups)names.forEach((name,i)=>{
 if(name)photos.set(name,{url,x:i%4,y:Math.floor(i/4)})
})
function Photo({dish}){
 const image=photos.get(dish.name.split(' (')[0])
 if(!image)return <Utensils/>
 return <span className="dish-crop" aria-hidden="true"><img alt="" draggable="false" src={image.url}
  style={{left:-100*image.x+'%',top:-100*image.y+'%'}}/></span>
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

export function Menu({restaurant:r,inspect,expand,...props}){
 return <div className="restaurant">
  <div className="row restaurant-head"><div><h3>{r.name}</h3><small>{r.cuisine}</small></div>
   <Rating value={r.rating}/>
   {r.items.length===3&&!r.expanded&&<button className="link" onClick={expand}>Full menu <ChevronRight/></button>}
  </div>
  <div className="dish-grid">{r.items.map((d,index)=>
   <div className="dish-card" key={d.id}>
    <button className="dish-photo" aria-label={'View '+d.name} onClick={()=>inspect(r.items,index,r.name)}>
     <Photo dish={d}/><Diet dish={d}/><Maximize2/>
    </button>
    <div className="dish-body">
     <strong>{d.name}</strong>
     <Details dish={d}/>
     {d.allergens.length>0&&<small>Contains {allergens(d)}</small>}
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
