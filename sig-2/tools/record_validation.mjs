// Consolidate completed test outputs; never synthesize a passing result.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const summary=read('outputs/summary.json');
const python=read('.qa/python-tests.json');
const data=read('.qa/data-validation.json');
const browser=read('.qa/browser-validation.json');
for(const result of [python,data,browser])assert.equal(result.status,'PASS');
assert.equal(browser.run_id,summary.run_id,'Rerun browser tests against the latest build first');
assert.equal(data.actual_objects,summary.counts.total);
const report={run_id:summary.run_id,dataset_sha256:summary.dataset_sha256,
  recorded_at:new Date().toISOString(),python,data,browser,
  scientific_accuracy_status:summary.evaluation.status};
fs.writeFileSync('docs/validation-results.json',JSON.stringify(report,null,2));
console.log('Recorded actual validation results for '+summary.run_id);
