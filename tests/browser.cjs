const {chromium}=require('playwright')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
 for(const [width,height] of [[1320,810],[390,844]]){
  const page=await browser.newPage({viewport:{width,height}})
  page.setDefaultTimeout(8500)
  page.on('pageerror',e=>console.log('pageerror',e.message))
  page.on('response',r=>{if(!r.ok())console.log(r.status(),r.url())})
  await page.goto(process.env.TEST_URL || 'http://127.0.0.1:8000')
  const button=name=>page.getByRole('button',{name})
  await page.locator('.suggest button:enabled').first().waitFor()
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('page overflow')
  await page.getByLabel('Message Genie').fill('order a dosa')
  await button('Send message').click()
  await page.locator('.messages .primary').click()
  await page.locator('article .link').last().click()
  await button('Cancel order').click()
  await page.getByText('cancelled',{exact:true}).waitFor()
  await page.reload()
  await page.getByText(/Order .*placed/).first().waitFor()
  await button('Explore').first().click()
  await button('Add').first().click()
  if(width<800)await button('Open cart').click()
  await button('Review order').waitFor()
  console.log(width, 'checkout, cancellation, history and explore passed')
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
