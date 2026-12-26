const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const page=await browser.newPage({viewport:{width:375,height:812}})
  page.setDefaultTimeout(90000)
  await page.goto(process.env.TEST_URL||'http://127.0.0.1:8765',{waitUntil:'domcontentloaded'})
  const cards=page.locator('.suggest button:enabled')
  for(let i=0;i<4;i++){
   const card=cards.nth(i)
   const label=await card.locator('small').innerText()
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   await card.click()
   const answer=page.locator('article.assistant').last()
   await answer.locator('button.choice:enabled').waitFor()
   const reply=await answer.locator('.bubble').innerText()
   for(const fact of label.split(' · '))assert(reply.includes(fact),reply)
   assert(reply.includes('minutes'))
   console.log('Answered',label)
   await page.getByRole('button',{name:'Meal ideas',exact:true}).click()
  }
 }finally{await browser.close()}
})()
