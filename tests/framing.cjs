const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome'})
 try{
  const page=await browser.newPage({viewport:{width:1320,height:810},reducedMotion:'reduce'})
  page.setDefaultTimeout(90000)
  await page.goto(process.env.TEST_URL||'http://127.0.0.1:8765',{waitUntil:'domcontentloaded'})
  await page.locator('.suggest button:enabled').first().waitFor()
  await page.getByRole('button',{name:'Explore',exact:true}).first().click()
  const reports=[]
  async function inspect(selector,label){
   const box=page.locator(selector).first()
   const img=box.locator('img')
   await img.evaluate(el=>el.decode())
   const result=await img.evaluate(el=>{
    const a=el.getBoundingClientRect(),b=el.parentElement.parentElement.getBoundingClientRect()
    return [a.x-b.x,a.y-b.y,a.width-b.width,a.height-b.height].map(Math.round)
   })
   reports.push(result)
   console.log(label,result)
   if(process.env.CAPTURE)await box.screenshot({path:'.tools/'+process.env.CAPTURE+label+'.png'})
  }
  for(const width of [1320,390]){
   await page.setViewportSize({width,height:810})
   await inspect('.dish-photo','card'+width)
   await page.locator('.dish-photo').first().click()
   await inspect('.food-hero','preview'+width)
   await page.keyboard.press('Escape')
  }
  assert(reports.flat().every(x=>Math.abs(x)<=1),'Photo extends outside its frame')
 }finally{await browser.close()}
})()
