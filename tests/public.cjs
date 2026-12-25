const {chromium}=require("playwright")
const assert=require("node:assert/strict")
;(async()=>{
 const browser=await chromium.launch({channel:"chrome"})
 try {
  const context=await browser.newContext({viewport:{width:390,height:844}})
  assert.deepEqual(await context.storageState(),{cookies:[],origins:[]})
  const page=await context.newPage()
  const base=process.env.TEST_URL||"https://twiggy-genie-fdwp.onrender.com"
  await page.goto(base,{timeout:120000})
  await page.locator(".suggest button:enabled").first().waitFor()
  await page.getByRole("button",{name:/Explore/}).first().click()
  const image=page.locator(".explore .dish-photo img").first()
  await image.waitFor()
  await image.evaluate(img=>img.decode())
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  assert.equal((await context.request.post(base+"/mcp",{data:{}})).status(),401)
  console.log("Fresh mobile guest, Explore and unauthenticated MCP check passed")
 } finally {await browser.close()}
})()
