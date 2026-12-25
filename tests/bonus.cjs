const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const base=process.env.TEST_URL||'http://127.0.0.1:18679'
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const host=await browser.newPage({viewport:{width:1280,height:840}})
  const friend=await browser.newPage({viewport:{width:375,height:810}})
  for(const p of [host,friend])p.setDefaultTimeout(base.startsWith('https')?60000:12000)
  const auth=await host.request.post(base+'/api/eval/token',{data:{city:'Bengaluru',diet:'veg',budget:1200},timeout:120000})
  const {token}=await auth.json()
  const headers={Authorization:'Bearer '+token}
  assert((await host.request.post(base+'/api/cart/items',{headers,data:{dish_id:'D0001'}})).ok())
  await host.addInitScript(key=>{
   localStorage.twiggy=key
   window.SpeechRecognition=class{start(){this.onresult({results:[[{transcript:'cart dikhao'}]]});this.onend()}}
   window.speechSynthesis.speak=u=>{window.spoken=u.text;u.onend()}
  },token)
  await host.clock.setFixedTime(new Date('2026-12-25T08:30:00'))
  await host.goto(base)
  await host.getByText('Breakfast').waitFor()
  const button=(p,name)=>p.getByRole('button',{name,exact:true})
  await button(host,'Dictate message').click()
  assert.equal(await host.getByLabel('Message Genie').inputValue(),'cart dikhao')
  assert.equal(await host.locator('article').count(),0)
  await button(host,'Send message').click()
  await button(host,'Read aloud').click()
  assert(await host.evaluate(()=>Boolean(window.spoken)))
  await button(host,'Start group order').click()
  const url=await host.getByLabel('Group link').inputValue()
  await friend.goto(url)
  await friend.locator('.contribution button').first().click()
  await friend.getByText('Added to the shared cart.').waitFor()
  assert(await friend.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await host.locator('.bagtitle .pill').filter({hasText:'2'}).waitFor()
  await button(host,'Review order').click()
  await host.locator('aside .primary').filter({hasText:'Confirm'}).waitFor()
  await button(friend,'Refresh basket').click()
  await friend.getByText('This invitation has closed.').waitFor()
  assert.deepEqual(await (await host.request.get(base+'/api/orders',{headers})).json(),[])
  console.log('Breakfast, simulated speech, Hinglish, shared add, host sync and preview closure passed')
 }finally{await browser.close()}
})()
