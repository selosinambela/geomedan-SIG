import { chromium } from '@playwright/test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser=await chromium.launch({headless:true,...(process.platform==='win32'?{executablePath:process.env.BROWSER_PATH||edge}:{})});
const context=await browser.newContext({viewport:{width:1440,height:1000}});
const page=await context.newPage();
const errors=[],results=[];
page.on('pageerror',e=>errors.push(String(e)));
page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
const base=process.env.TEST_URL||'http://127.0.0.1:8000';
await fs.mkdir('.qa',{recursive:true});
try{
 await page.goto(base,{waitUntil:'networkidle'});
 const runId=await page.evaluate(()=>window.GEOMEDAN_DATA.summary.run_id);
 assert.equal(runId,JSON.parse(await fs.readFile('outputs/summary.json','utf8')).run_id,'browser serves current research run');
 for(const [width,height] of [[1440,1000],[768,1000],[390,1000],[320,640],[390,420],[1440,450]]){
  await page.setViewportSize({width,height});
  assert.equal(await page.evaluate(()=>innerWidth),width,'actual browser viewport');
  for(const route of ['beranda','peta','metodologi','evaluasi','kesimpulan','dokumentasi']){
   if(width<=940)await page.locator('#menu-toggle').click();
   await page.locator('#navigation a[href="#'+route+'"]').click();
   await page.waitForFunction(id=>!document.getElementById(id).hidden,route);
   assert.equal(await page.locator('main > section:visible').count(),1);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,route+' overflow '+width);
   assert.equal(await page.locator('#menu-toggle').getAttribute('aria-expanded'),'false');
   results.push({width,height,route,pass:true});
  }
  await page.goto(new URL('#beranda',page.url()).href);
  await page.locator('.hero-actions a[href="#peta"]').click();
  assert.equal(await page.locator('#peta').isVisible(),true,'hero button accessible below header');
  await page.goBack();
  assert.equal(await page.locator('#beranda').isVisible(),true,'back navigation');
  if(width<=940){
   await page.locator('#menu-toggle').click();
   await page.keyboard.press('Escape');
   assert.equal(await page.locator('#menu-toggle').getAttribute('aria-expanded'),'false');
  }
  await page.screenshot({path:'.qa/home-'+width+'.png',fullPage:true});
 }
 await page.setViewportSize({width:1440,height:1000});
 await page.locator('#navigation a[href="#peta"]').click();
 await page.locator('#overlap-toggle').check();
 await page.locator('#boundary-toggle').check();
 assert.equal(await page.locator('#overlap-toggle').isChecked(),true);
 assert.equal(await page.locator('#boundary-toggle').isChecked(),true);
 await page.locator('#overlap-toggle').uncheck();
 await page.locator('#boundary-toggle').uncheck();
 await page.locator('#sample-filter').selectOption('position');
 assert.equal(await page.locator('#result-count').innerText(),'50 objek');
 await page.locator('#sample-filter').selectOption('classification');
 assert.equal(await page.locator('#result-count').innerText(),'100 objek');
 await page.locator('#reset-filters').click();
 await page.locator('#map-search').fill('way/275295457');
 assert.equal(await page.locator('#result-count').innerText(),'1 objek');
 await page.locator('.facility-item').click();
 await page.locator('.leaflet-popup-content').waitFor();
 assert.ok((await page.locator('.leaflet-popup-content').innerText()).includes('way/275295457'));
 await page.locator('#reset-filters').click();
 await page.locator('#fit-map').click();
 await page.screenshot({path:'.qa/map-desktop.png',fullPage:true});
 for(const checkbox of await page.locator('#category-filters input').all())await checkbox.uncheck();
 assert.equal(await page.locator('#result-count').innerText(),'0 objek');
 await page.locator('#navigation a[href="#evaluasi"]').click();
 await page.screenshot({path:'.qa/evaluation-desktop.png',fullPage:true});
 await page.locator('#navigation a[href="#dokumentasi"]').click();
 const urls=await page.locator('.download').evaluateAll(a=>a.map(x=>x.href));
 for(const url of urls){const response=await context.request.get(url);assert.equal(response.status(),200,url);}
 assert.deepEqual(errors,[]);
 const result={status:'PASS',run_id:runId,base_url:base,checked_at:new Date().toISOString(),routes:results,downloads:urls.length,console_errors:errors,checks:['current research run','actual viewport dimensions','one visible page','no horizontal overflow','hero button below header','back navigation','Escape closes mobile menu','overlap and BIG layer toggles','sample filters 50/100','ID search and source popup','zero-result filter','all downloads HTTP 200']};
 await fs.writeFile('.qa/browser-validation.json',JSON.stringify(result,null,2));
 console.log(JSON.stringify(result,null,2));
}finally{await browser.close();}
