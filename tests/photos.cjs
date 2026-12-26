// Measure a cold mobile visit in Chrome. No authentication material is logged.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try {
  const page=await browser.newPage({viewport:{width:390,height:844}})
  const base=process.env.TEST_URL||'http://127.0.0.1:8765'
  page.setDefaultTimeout(120000)
  await page.goto(base,{waitUntil:'domcontentloaded'})
  await page.locator('.suggest button:enabled').first().waitFor()
  const remote=base.startsWith('https:')
  if(!remote){
   const session=await page.context().newCDPSession(page)
   await session.send('Network.enable')
   await session.send('Network.emulateNetworkConditions',{offline:false,latency:80,
    downloadThroughput:250000,uploadThroughput:125000})
  }
  const files=new Map()
  page.on('response',r=>{
   if(r.request().resourceType()==='image')files.set(r.url(),Number(r.headers()['content-length']))
  })
  const start=Date.now()
  await page.getByRole('button',{name:'Explore',exact:true}).first().click()
  const first=page.locator('.dish-photo img').first()
  await first.waitFor()
  const cards=Date.now()
  await first.evaluate(img=>img.decode())
  const decoded=Date.now()
  await page.waitForLoadState('networkidle')
  const bytes=[...files.values()].reduce((a,b)=>a+b,0)
  console.log({cardsMs:cards-start,firstDecodedMs:decoded-start,photoMs:decoded-cards,files:files.size,bytes})
  if(!process.env.BASELINE){
   assert.match(await first.getAttribute('src'),/\.webp$/)
   assert(files.size>0 && files.size<16)
   if(!remote)assert(bytes>0&&bytes<300000)
   const card=page.locator('.dish-photo').last()
   await card.scrollIntoViewIfNeeded()
   const last=card.locator('img')
   await last.scrollIntoViewIfNeeded()
   await last.evaluate(img=>img.decode())
  }
 }finally{await browser.close()}
})()
