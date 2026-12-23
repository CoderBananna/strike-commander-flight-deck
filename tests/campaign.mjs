import assert from 'node:assert/strict';
import fs from 'node:fs';
import {campaign,southwind,validateCampaign,routing,advance,replay,removeFlight} from '../studio/campaign.js';
const relay=JSON.parse(fs.readFileSync(new URL('../studio/Silent Relay II.json',import.meta.url)));
const example=southwind(relay);
assert.deepEqual(routing(example),{unreachable:[],trapped:[]});
const copy=x=>JSON.parse(JSON.stringify(x));
for(const [opening,second] of [['success',1],['failure',2]]){
  for(const outcome of ['success','failure']){
    const c=copy(example);
    for(const stage of ['cancelled','incomplete'])assert.equal(advance(c,0,0,stage),0);
    assert.deepEqual(c.history,[]);
    assert.equal(advance(c,0,0,opening),second);
    assert.throws(()=>advance(c,0,0,opening));
    const resumed=copy(c);
    assert.equal(validateCampaign(resumed).current,second);
    assert.equal(advance(resumed,second,1,outcome),outcome==='success'?3:null);
    if(outcome==='success')assert.equal(advance(resumed,3,2,'success'),null);
    assert.equal(validateCampaign(copy(resumed)).current,null);
    assert.throws(()=>advance(resumed,null,resumed.history.length,'failure'));
    assert.throws(()=>removeFlight(resumed,0));
  }
}
const retry=campaign('Practice',[relay]);
retry.flights[0].failure=0;
assert.equal(advance(retry,0,0,'failure'),0);
assert.throws(()=>advance(retry,0,0,'failure'));
assert.equal(advance(retry,0,1,'success'),null);
assert.deepEqual(replay(retry).path.map(x=>x.from),[0,0]);
const modified=copy(example);
removeFlight(modified,1);
assert.equal(modified.flights[0].success,null);
assert.equal(modified.flights[0].failure,1);
assert.equal(modified.flights[1].success,2);
validateCampaign(modified);
modified.flights[0].success=modified.flights[0].failure=0;
assert.deepEqual(routing(modified),{unreachable:[1,2],trapped:[0]});
for(const bad of [null,{}, {...example,start:-1},{...example,history:['aborted']},{...example,version:0},
 {...example,history:['success','failure','success']},{...example,flights:[]},{...example,flights:[{mission:relay,success:5,failure:0}]}]){
  assert.throws(()=>validateCampaign(bad));
}
console.log('Campaign checks passed. Both branches, both endings, retries, duplicate results, resume, removal, loops and invalid imports.');

const demoFS=await import('node:fs');
const sampleProject=n=>JSON.parse(demoFS.readFileSync(new URL('../studio/'+n,import.meta.url),'utf8'));
const examples=await import('../studio/campaign.js');
const twoFlights=sampleProject('Lights Out.campaign.json');
examples.validateCampaign(twoFlights);
if(twoFlights.flights[0].success!==1||twoFlights.flights[0].failure!==0)throw Error('Manual routes changed');
(await import('../studio/compiler.js')).validateDesign(sampleProject('Intercept.json'));
console.log('Validated the handbook campaign and the trailer intercept.');
