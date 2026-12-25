import React,{useEffect,useState,useRef} from 'react'
import {Mic,Square,Volume2,Users,Copy,X,Plus} from 'lucide-react'
import {Photo} from './dishes'
import './bonus.css'

export function meal(hour){
 if(hour<5||hour>=22)return ['🌙','Late bite','Light & quick','Find light food within 30 minutes']
 if(hour<11)return ['☀️','Breakfast','Dosa nearby','Find a dosa within 30 minutes']
 if(hour<15)return ['🍛','Lunch break','Biryani nearby','Find biryani within 30 minutes']
 if(hour<18)return ['🫖','Tea break','Snack ideas','Find a samosa']
 return ['🍲','Dinner time','Biryani nearby','Find biryani within 30 minutes']
}

export function Dictate({type,busy,warn}){
 const current=useRef(null),[active,set]=useState(false)
 const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition
 useEffect(()=>()=>{current.current?.abort();current.current=null},[])
 function record(){
  if(current.current){current.current.stop();return}
  if(!Recognition)return warn('Speech input is unavailable here. Try Chrome or type your message.')
  warn('')
  try{
   const r=current.current=new Recognition()
   r.lang='en-IN'
   r.onresult=e=>{if(current.current===r)type(e.results[0][0].transcript.slice(0,1200))}
   r.onerror=e=>{if(current.current===r&&e.error!=='aborted')warn('Could not hear you. Check microphone permission or type your message.')}
   r.onend=()=>{current.current=null;set(false)}
   window.speechSynthesis?.cancel()
   r.start();set(true)
  }catch{current.current=null;warn('Microphone unavailable. Type instead.')}
 }
 const label=active?'Stop listening':'Dictate message'
 return <button type="button" aria-label={label} title={label} className={'voice '+(active?'listening':'')} disabled={busy&&!active} onClick={record}>{active?<Square/>:<Mic/>}</button>
}

export function ReadAloud({text}){
 const [reading,set]=useState(false)
 const active=useRef()
 useEffect(()=>()=>{if(active.current)window.speechSynthesis?.cancel()},[])
 if(!window.speechSynthesis||!window.SpeechSynthesisUtterance)return null
 function read(){
  speechSynthesis.cancel()
  if(reading){set(false);return}
  const speech=active.current=new SpeechSynthesisUtterance(text)
  speech.lang='en-IN'
  speech.onend=speech.onerror=()=>{active.current=null;set(false)}
  set(true);speechSynthesis.speak(speech)
 }
 return <button className="link aloud" onClick={read}>{reading?<Square/>:<Volume2/>}{reading?'Stop reading':'Read aloud'}</button>
}

export function Share({api,busy,run,preview,setCart,cart}){
 const [link,setLink]=useState(sessionStorage.invite||''),[copied,copy]=useState(false)
 function save(code){sessionStorage.invite=code;setLink(code);copy(false)}
 useEffect(()=>{
  if(!link||busy)return
  let live=true,timer
  async function sync(){
   try{
    await api('group/visit',{code:link})
    const next=await api('cart')
    if(live&&next.cart_version>cart.cart_version)setCart(next)
   }catch(e){if(live&&e.message==='invite closed')save('')}
   if(live)timer=setTimeout(sync,5000)
  }
  sync()
  return()=>{live=false;clearTimeout(timer)}
 },[busy,link,cart.cart_version])
 const url=location.origin+'/#group='+link
 if(!link)return <button className="link invite" disabled={busy} onClick={()=>run(async()=>{
  const invite=await api('group',{});preview(null);save(invite.code)
 })}><Users/>Start group order</button>
 return <div className="sharing"><b>Group order open</b>
 <small>Anyone with this link can add for 30 min. Editing or reviewing closes it.</small>
 <input readOnly aria-label="Group link" value={url} onFocus={e=>e.target.select()}/>
 <button className="link" onClick={()=>run(async()=>{await navigator.clipboard.writeText(url);copy(true)})}><Copy/>{copied?'Copied':'Copy link'}</button>
 <button disabled={busy} onClick={()=>run(async()=>{await api('group',null,'DELETE');save('');setCart(await api('cart'))})}>End sharing</button></div>
}

export function Join({api}){
 const [code,setCode]=useState(()=>location.hash.match(/^#group=([\w-]{43})$/)?.[1])
 const [data,show]=useState(),[message,say]=useState(''),[waiting,wait]=useState(false)
 function close(){setCode(null);history.replaceState(null,'',location.pathname)}
 async function visit(dish_id){
  wait(true);say('')
  try{show(await api('group/visit',{code,dish_id}));if(dish_id)say('Added to the shared cart.')}
   catch(e){
    if(e.message==='invite closed')show(null)
    say(e.message==='invite closed'?'This invitation has closed.':e.message==='check group limits'?'That addition exceeds the group’s limits.':e.message)
   }
  finally{wait(false)}
 }
 useEffect(()=>{if(code)visit()},[code])
 if(!code)return null
 return <div className="overlay party"><div role="dialog" aria-modal="true" aria-label="Group order" className="settings">
 <div className="row"><Users/><h2>Group order</h2><button aria-label="Leave group" onClick={close}><X/></button></div>
 {data&&<><strong>{data.restaurant} · ₹{data.total}</strong>
 <p>{data.items.map(i=>i.quantity+' × '+i.name).join(', ')}</p>
 <small>Only the host can check out. Your own cart stays separate. Check allergens before adding.</small>
 <button className="link" disabled={waiting} onClick={()=>visit()}>Refresh basket</button></>}
 <div role="status">{message}</div>
 {data?.menu.map(d=><div key={d.id} className="row contribution"><span className="cart-photo"><Photo dish={d}/></span>
 <div>{d.name}<small>₹{d.price} · {d.veg_type} {d.allergens.join(', ')}</small></div>
 <button disabled={waiting} aria-label={'Add '+d.name} onClick={()=>visit(d.id)}><Plus/></button></div>)}
 </div></div>
}
