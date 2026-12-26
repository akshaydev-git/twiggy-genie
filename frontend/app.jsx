import React,{useState as state,useEffect as effect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Sparkles,Compass,ReceiptText,MapPin,ChevronDown,ShoppingBag,ArrowUp,ArrowUpRight,
 UserRound,SlidersHorizontal,Leaf,Clock3,Plus,Minus,X,Search,Check,ChevronRight,LoaderCircle,IndianRupee,ShieldCheck,RotateCcw} from 'lucide-react'
import {Genie,Bag} from './art'
import {Mascot,Prompt,flyToCart} from './interactive'
import {Dictate,ReadAloud,Share,Join} from './bonus'
import './style.css'
import './motion.css'
import {Restaurants,CartItems,DishPreview} from './dishes'

import {Picker,cityChoices,dietChoices,diets,CityArt} from './picker'
const fresh={city:cityChoices[0].value,address:'City centre',diet:'veg',budget:500,allergens:[]}
const moveCity=(p,city)=>({...p,city,address:'City centre',lat:null,lng:null})
function Ideas({send,busy,cart,hour,show}){
 const [ideas,set]=state(null),[retry,attempt]=state(0)
 effect(()=>{
  let current=true
  set(null)
  api('ideas?hour='+hour).then(rows=>{if(current)set(rows)}).catch(()=>{if(current)set(false)})
  return()=>{current=false}
 },[hour,cart.cart_version,retry])
 if(ideas===null)return <p role="status">Checking nearby menus…</p>
 if(!ideas)return <button className="link" onClick={()=>attempt(retry+1)}>Retry meal ideas</button>
 if(!ideas.length)return <p>{cart.items.length?'No extra servings fit this cart. Review your items or ':'No available dishes fit right now. '}<button className="link" onClick={()=>show('Preferences')}>Check preferences</button></p>
 return <div className="suggest">{ideas.map(d=><Prompt key={d.id}
  example={[d.icon,d.title,d.name+' · ₹'+d.price,'How much is '+d.name+' and when can it arrive?']}
  busy={busy} send={text=>send(text,d.id)}/>)}</div>
}
const stages=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']
const pretty=s=>s?.replaceAll('_',' ').toLowerCase()
let token=localStorage.twiggy
async function api(path,data,method,stream=false){
 const r=await fetch('/api/'+path,{method:method||(data?'POST':'GET'),headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:data?JSON.stringify(data):undefined})
 if(!r.ok){
  if(r.status===401&&path!=='auth/login'){delete sessionStorage.invite;delete localStorage.twiggy;location.reload()}
  const info=await r.json().catch(()=>({}))
  throw Error(pretty(info.detail)||'Please try again')
 }
 return stream?r:r.json()
}
const guest=async()=>{token=localStorage.twiggy=(await api('eval/token',fresh)).token;localStorage.guest='1'}
function App(){
 const [page,go]=state('Genie'),[profile,setProfile]=state(fresh),[cart,setCart]=state({items:[]}),[orders,setOrders]=state([]),
 [modal,show]=state(''),[error,warn]=state(''),[busy,wait]=state(true),[log,update]=state([]),[input,type]=state(''),
 [quote,preview]=state(null),[places,list]=state([]),[q,query]=state(''),[mode,setMode]=state('local'),[now,tick]=state(Date.now())
 const feed=useRef(),box=useRef()
 const [home,setHome]=state(false)
 const [selection,select]=state(null)
 const [destination,setDestination]=state(null)
 const inspect=(items,index,restaurant,fromCart=false)=>{warn('');select({items,index,restaurant,fromCart})}
 const refresh=async()=>{const [c,o]=await Promise.all([api('cart'),api('orders')]);setCart(c);setOrders(o)}
 async function run(fn){
  warn('');wait(true)
  try{await fn()}catch(e){warn(e.message)}finally{wait(false)}
 }
 effect(()=>{run(async()=>{
  if(!token)await guest()
  setProfile(await api('profile'));await refresh()
  const chat=await api('chat');setMode(chat.mode);preview(chat.pending)
  update(chat.history.map((m,i)=>i===chat.history.length-1?{...m,picks:chat.choices}:m))
 })},[])
 effect(()=>{if(feed.current)feed.current.scrollTop=home||!log.length?0:feed.current.scrollHeight},[log,page,home])
 effect(()=>{
  const close=e=>{if(e.key==='Escape'&&!document.querySelector('dialog[open]'))show('')}
  window.addEventListener('keydown',close)
  return()=>window.removeEventListener('keydown',close)
 },[])
 effect(()=>{const id=setInterval(()=>tick(Date.now()),1000);return()=>clearInterval(id)},[])
 const active=orders.filter(o=>o.seconds_remaining).map(o=>o.order_id).join(',')
 effect(()=>{
  if(!active)return
  const controller=new AbortController()
  async function listen(id){
   const response=await fetch('/api/orders/'+id+'/events',{headers:{Authorization:'Bearer '+token},signal:controller.signal})
   if(!response.ok)throw Error('Tracking unavailable')
   const reader=response.body.pipeThrough(new TextDecoderStream()).getReader()
   let buffer=''
   while(true){
    const {value,done}=await reader.read()
    if(done)break
    buffer+=value
    const packets=buffer.split('\n\n');buffer=packets.pop()
    for(const packet of packets){
     if(!packet.startsWith('event: status\n'))continue
     const update=JSON.parse(packet.split('\ndata: ')[1])
     setOrders(rows=>rows.map(o=>o.order_id===id&&o.seconds_remaining?{...o,...update}:o))
    }
   }
  }
  let fallback
  const poll=()=>{
   if(controller.signal.aborted||fallback)return
   fallback=setInterval(()=>api('orders').then(setOrders).catch(()=>warn('Could not refresh orders')),5000)
  }
  active.split(',').forEach(id=>listen(id).then(poll,poll))
  return()=>{controller.abort();clearInterval(fallback)}
 },[active])
 const count=cart.items.reduce((n,i)=>n+i.quantity,0)
 async function send(text,idea_id){
  if(!text.trim()||busy)return
  go('Genie');setHome(false);show('');type('');preview(null)
  const prior=[...log,{role:'user',text}], answer={role:'assistant',text:'',trace:[]}
  const paint=()=>update([...prior,{...answer}]);paint()
  await run(async()=>{
   const response=await api('chat',{text,idea_id,preview_id:quote?.confirmation_id},'POST',true)
   const reader=response.body.pipeThrough(new TextDecoderStream()).getReader()
   let buffer=''
   while(true){
    const {done,value}=await reader.read();if(done)break
    buffer+=value
    const packets=buffer.split('\n\n');buffer=packets.pop()
    for(const packet of packets){
     const [tag,line]=packet.split('\n'),data=JSON.parse(line.slice(6))
     if(tag==='event: text')answer.text+=data
     if(tag==='event: tool')answer.working=data.name
     if(tag==='event: result'){
      answer.working=null;answer.trace.push({name:data.name,error:data.data.error})
      if(data.name==='add_to_cart'&&!data.data.error)setCart(data.data)
      if(data.data.order_id)answer.order=data.data.order_id
      if(data.name==='add_to_cart')answer.picks=null
     }
     if(tag==='event: done'){preview(data.pending);setMode(data.mode);answer.picks=data.choices}
     paint()
    }
   }
   await refresh()
  })
 }
 const change=(id,quantity,operation='set',source)=>run(async()=>{
   const c=await api('cart/items',{dish_id:id,quantity,operation,cart_version:cart.cart_version})
   setCart(c);preview(null)
   if(selection?.fromCart&&quantity===0)select(null)
   if(source&&!selection)flyToCart(source)
 })
 const explore=(s='')=>run(async()=>{query(s);list(await api('explore?limit=20&query='+encodeURIComponent(s)))})
 function navigate(p){go(p);show('');if(p==='Explore')explore()}
 const valid=quote&&quote.cart_version===cart.cart_version&&quote.expires_at*1000>now
 const checkout=valid?'Confirm '+(quote.stage===2?'again · ':'')+'₹'+quote.total:'Review order'
 const sidebar=<aside className={modal==='bag'?'show':''}>
  <div className="bagtitle row"><ShoppingBag/><h2>Your cart</h2><span className="pill" key={count} aria-live="polite">{count}</span><button className="mobile" onClick={()=>show('')} aria-label="Close cart"><X/></button></div>
  {!count?<div className="empty"><Bag/><h3>Your cart is empty</h3><p>Ask Genie for ideas or explore<br/> nearby restaurants.</p><button className="link" onClick={()=>navigate('Explore')}>Explore restaurants <ChevronRight size={16}/></button></div>:
  <div className="lines"><strong>{cart.restaurant}</strong><CartItems {...{cart,busy,change,inspect}}/>
   {cart.error?<p>{pretty(cart.error)}. Remove an item to continue.</p>:<><div className="row total">Total <b>₹{cart.total}</b></div>
   <small>{cart.eta_minutes} min · {cart.address}, {cart.city}</small>
   <Share {...{api,busy,run,preview,setCart,cart}}/>
   {valid&&<p>{quote.high_value?'Above ₹2,000 · Approval '+quote.stage+' of 2. ':''}Preview expires in {Math.ceil(quote.expires_at-now/1000)}s</p>}
   <button className="primary" disabled={busy} onClick={()=>send(valid?'Confirm':'Checkout')}>{checkout}</button></>}</div>}
  <div className="prefs"><div className="row"><h3>Food preferences</h3><button className="link" onClick={()=>show('Preferences')}>Edit</button></div>
   <div className="row"><Leaf color="#368057"/>{diets[profile.diet]}</div>
   <div className="row"><IndianRupee/>₹{profile.budget} budget</div>
   <div className="row"><ShieldCheck/>{profile.allergens.length?'Avoid '+profile.allergens.map(pretty).join(', '):'No allergies listed'}</div></div>
 </aside>
 return <><header>
 <button className="brand" onClick={()=>{setHome(true);navigate('Genie')}}><Genie mini/>twiggy<span>Genie</span></button>
 <nav>{[['Genie',Sparkles],['Explore',Compass],['Orders',ReceiptText]].map(([name,Icon])=><button key={name} aria-pressed={page===name} onClick={()=>navigate(name)}><Icon/>{name==='Genie'?'Ask Genie':name}</button>)}</nav>
 <div className="row account"><Picker label="Delivery city" kind="location" options={cityChoices} value={profile.city}
 disabled={busy} onChange={city=>{setDestination(city);show('Preferences')}}/>
 <button className="avatar" aria-label="Account" onClick={()=>show('Account')}><UserRound/></button>
 <button className="mobile" onClick={()=>show('bag')} aria-label="Open cart"><ShoppingBag/>{count}</button></div></header>
 <main><section className={'workspace '+(page==='Genie'&&(home||!log.length)?'intro':'')} key={page}>
 {page==='Genie'?<>
 <div className="feed" ref={feed}>
 {!log.length||home?<div className="welcome">
 <Mascot/><h1>What are you <em>craving?</em></h1>
 <p>Tell me your mood, budget or diet. I’ll find your next meal.</p>
 {token&&<Ideas {...{send,busy,cart,show}} hour={new Date(now).getHours()}/>}
 {log.length>0&&<button className="link resume" onClick={()=>setHome(false)}>Return to conversation <ChevronRight/></button>}
 </div>:
 <div className="messages">{log.map((m,i)=><article key={i} className={m.role}>
 {m.role==='assistant'&&<Genie mini/>}<div>{m.trace?.length>0&&<details><summary>{m.trace.length} tool call{m.trace.length>1?'s':''}</summary>
 {m.trace.map((t,j)=><small key={j}>{t.error?'×':'✓'} {pretty(t.name)} {pretty(t.error)}</small>)}</details>}
 {m.working&&<small>Running {pretty(m.working)}…</small>}
 <div className="bubble">{m.text||'Thinking…'}</div>
 {m.role==='assistant'&&m.text&&!busy&&<ReadAloud text={m.text}/>}
 {i===log.length-1&&m.picks&&m.picks.map((d,j)=><button key={d.id} className="choice" disabled={busy} onClick={()=>send(['First','Second','Third'][j])}><Plus/>{d.name} · ₹{d.price}</button>)}
 {m.order&&<button className="link" onClick={()=>navigate('Orders')}>View orders <ChevronRight/></button>}
 {i===log.length-1&&valid&&<div className="row"><button className="primary" disabled={busy} onClick={()=>send('Confirm')}>{checkout}</button><button onClick={()=>send('No')}>Not now</button></div>}
 {i===log.length-1&&quote&&!valid&&count>0&&<button className="link" onClick={()=>send('Preview')}>Refresh preview</button>}
 </div></article>)}</div>}
 </div>
 <div className="compose">
 {orders.some(o=>o.seconds_remaining)&&<button className="link" aria-live="polite" onClick={()=>navigate('Orders')}><Clock3/>{orders.find(o=>o.seconds_remaining).restaurant} · {pretty(orders.find(o=>o.seconds_remaining).status)}<ChevronRight/></button>}
 {!!log.length&&!home&&<button className="link ideas" onClick={()=>setHome(true)}><Sparkles/>Meal ideas</button>}<form onSubmit={e=>{e.preventDefault();send(input)}}><Sparkles/><input ref={box} aria-label="Message Genie" value={input} onChange={e=>type(e.target.value)} placeholder="Ask Genie for meal ideas…" maxLength={1200}/>
 <Dictate {...{type,busy,warn}}/><button className="send" aria-label="Send message" disabled={busy||!input.trim()}>{busy?<LoaderCircle className="spin"/>:<ArrowUp/>}</button></form>
 <small>{mode==='local'?'Local mode':'AI tool calling'} · Simulated orders only</small></div></>:
 page==='Explore'?<div className="scroll explore"><h2 className="row"><CityArt city={profile.city}/>Explore {profile.city}</h2><form onSubmit={e=>{e.preventDefault();explore(q)}}><Search/><input value={q} aria-label="Find dishes" placeholder="Find a dish, cuisine or restaurant" onChange={e=>query(e.target.value)}/><button className="link">Search</button></form>
 {!places.length&&!busy&&<p>No matches for your preferences.</p>}
 <Restaurants {...{places,cart,busy,change,inspect}}/>
 </div>:
 <div className="scroll"><h2>Orders</h2>{!orders.length&&<p>No orders yet. Confirm a cart to start tracking.</p>}
 {orders.some(o=>o.status!=='CANCELLED'&&o.city===profile.city)&&<button className="link" disabled={busy} onClick={()=>send('My usual')}><RotateCcw/>Show my usual</button>}
 {orders.map(o=><div className="place" key={o.order_id}><div className="row"><h3>{o.restaurant}</h3>₹{o.total}</div><small>#{o.order_id} · {new Date(o.placed_at*1000).toLocaleString()}</small>
 <p>{o.items.map(d=>d.quantity+' × '+d.name).join(', ')}</p><strong>{pretty(o.status)}</strong>
 {o.status!=='CANCELLED'&&<progress value={stages.indexOf(o.status)+1} max={5}/>}
 {o.can_cancel&&<button className="link" disabled={busy} onClick={()=>run(async()=>{await api('orders/'+o.order_id+'/cancel',{});await refresh()})}>Cancel order</button>}</div>)}</div>}
 </section>{sidebar}</main>
 {token&&<Join api={api}/>}
 {modal&&modal!=='bag'&&<Settings {...{profile,modal,show,run,busy}} destination={destination} clearDestination={()=>setDestination(null)}/>}
 {selection&&<DishPreview {...{selection,cart,busy,change,error}} close={()=>{select(null);warn('')}}/>}
 {error&&!selection&&<button role="alert" className="toast" onClick={()=>warn('')}>{error} <X/></button>}</>
}
function Settings({profile,modal,show,run,busy,destination,clearDestination}){
 const [p,edit]=state(()=>destination?moveCity(profile,destination):profile),[email,mail]=state(''),[password,pass]=state('')
 effect(()=>{clearDestination()},[])
 const set=(key,v)=>edit({...p,[key]:v})
 const account=modal==='Account',prefs=modal==='Preferences',signup=modal==='Sign up'
 const submit=e=>{e.preventDefault();run(async()=>{
  if(prefs)await api('profile',p,'PATCH')
  else if(account){await api('auth/logout',{});delete sessionStorage.invite;delete localStorage.twiggy}
  else {token=localStorage.twiggy=(await api(signup?'auth/signup':'auth/login',signup?{email,password,profile:p}:{email,password})).token;delete sessionStorage.invite;delete localStorage.guest}
  location.reload()
 })}
 return <div className="overlay" onMouseDown={e=>{if(e.target===e.currentTarget)show('')}}><form className="settings" role="dialog" aria-label={modal} onSubmit={submit}>
 <div className="row"><h2>{modal}</h2><button type="button" aria-label="Close" onClick={()=>show('')}><X/></button></div>
 {account&&<><p>{localStorage.guest?'You’re using a guest session. Signing in starts a separate cart.':'You’re signed in.'}</p><button type="button" onClick={()=>show('Preferences')}>Edit preferences <ChevronRight/></button></>}
 {account&&localStorage.guest?<><button type="button" className="primary" onClick={()=>show('Sign up')}>Sign up</button><button type="button" onClick={()=>show('Log in')}>Log in</button></>:<>
 {!account&&!prefs&&<><label>Email<input type="email" value={email} required onChange={e=>mail(e.target.value)}/></label><label>Password<input value={password} type="password" required minLength={8} maxLength={128} onChange={e=>pass(e.target.value)}/></label></>}
 {(prefs||signup)&&<><Picker label="Delivery city" value={p.city} options={cityChoices} onChange={city=>edit(city===profile.city?{...p,city,address:profile.address,lat:profile.lat,lng:profile.lng}:moveCity(p,city))}/>
 <label>Address<input value={p.address} onChange={e=>set('address',e.target.value)} required/></label>
 <Picker label="Diet" value={p.diet} options={dietChoices} onChange={v=>set('diet',v)}/>
 <label>Budget (₹)<input type="number" required min="1" max="100000" value={p.budget||''} onChange={e=>set('budget',+e.target.value)}/></label>
 <div>Allergies</div><div className="allergies">{['peanut','dairy','tree_nut','soy','egg','shellfish','gluten'].map(a=><button type="button" aria-pressed={p.allergens.includes(a)} key={a} onClick={()=>set('allergens',p.allergens.includes(a)?p.allergens.filter(v=>v!==a):[...p.allergens,a])}>{pretty(a)}</button>)}</div></>}
 <button className="primary" disabled={busy}>{prefs?'Save changes':account?'Log out':modal}</button></>}</form></div>
}
createRoot(document.getElementById('root')).render(<App/>)
