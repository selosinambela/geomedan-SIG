import assert from 'node:assert/strict';
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';

const expected=JSON.parse(fs.readFileSync('outputs/summary.json','utf8'));
const edge='C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser=await chromium.launch(process.platform==='win32'?{executablePath:process.env.BROWSER_PATH||edge}:{});
const checks=[];
try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  for(const [width,height] of [[1440,900],[320,640],[390,420]]){
    await page.setViewportSize({width,height});
    const entry=process.env.EVALUATION_URL||pathToFileURL(fs.realpathSync('dist/index.html')).href;
    await page.goto(entry+'?qa='+width+'x'+height+'#evaluasi');
    const evaluation=page.locator('#evaluasi');
    await evaluation.waitFor({state:'visible'});
    const summary=await page.evaluate(()=>window.GEOMEDAN_DATA.summary);
    assert.equal(summary.run_id,expected.run_id);
    const {classification,position,sampling}=expected.evaluation;
    const banner=await page.locator('#evaluation-banner').innerText();
    assert.ok(banner.includes(classification.n+'/'+sampling.polygon_count));
    assert.ok(banner.includes(position.n+'/'+sampling.point_count));
    assert.equal(await page.locator('#design-results .category-row').count(),4);
    const classificationDetails=evaluation.locator('details').filter({has:page.locator('#accuracy-metrics')});
    assert.equal(await classificationDetails.evaluate(node=>node.open),false);
    await classificationDetails.locator('summary').click();
    assert.equal(await classificationDetails.evaluate(node=>node.open),true);
    assert.equal(await page.locator('#confusion-matrix table').isVisible(),true);
    if(expected.school_audit){
      assert.match(await page.locator('#school-audit-result').innerText(),/identitas/);
      if(expected.school_audit.agreement_m.n){
        for(const selector of ['.school-chart','.school-map']){
          const figure=page.locator(selector);
          await figure.waitFor({state:'visible'});
          assert.ok(await figure.evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
        }
      }
    }
    const auditResult=page.locator('#school-audit-result');
    assert.match(await auditResult.innerText(),/Sampel acak 100 dari 104/);
    assert.match(await auditResult.innerText(),/Esri\/Vantor/);
    const residual=auditResult.locator('img[src$="/grafik_residual.png"]');
    assert.ok(await residual.evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
    await page.locator('#position-details summary').click();
    if(!position.n){
      assert.match(await page.locator('#position-metrics').innerText(),/belum dapat dihitung/);
      assert.equal(await page.locator('#error-map').isVisible(),false);
    }
    const audit=evaluation.locator('summary').last();
    await audit.click();
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    const header=await page.locator('.site-header').boundingBox();
    const control=await audit.boundingBox();
    assert.ok(control.y>=header.y+header.height-1,'audit control not hidden by header');
    await page.goto(new URL('#kesimpulan',page.url()).href);
    const checklist=page.locator('#checklist-table tbody tr');
    assert.equal(await checklist.count(),10);
    assert.match(await checklist.nth(3).innerText(),/Belum selesai \(absolut\)/);
    checks.push({width,height,pass:true});
  }
  assert.deepEqual(errors,[]);
  const result={run_id:expected.run_id,status:'PASS',checks,page_errors:errors};
  fs.mkdirSync('.qa',{recursive:true});
  fs.writeFileSync('.qa/evaluation-focused.json',JSON.stringify(result,null,2));
  console.log(JSON.stringify(result));
}finally{await browser.close()}
