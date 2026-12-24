// No Snyk service call. The policy parser handles exceptions, not OS isolation.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const parser = require('snyk-policy');
async function main() {
 const policy=await parser.loadFromText(fs.readFileSync(path.join(__dirname,'.snyk'),'utf8'));
 for(const key of ['ignore','patch']) assert.deepEqual(Object.keys(policy[key]||{}),[],key+' not permitted');
 assert(!process.env.SNYK_TOKEN && !process.env.DISCORD_BOT_TOKEN && !process.env.OPENAI_API_KEY);
 const dir=path.join(__dirname,'../n8n');
 for(const name of ['COSH_Error','COSH_Review']) {
   const f=JSON.parse(fs.readFileSync(path.join(dir,name+'.json'),'utf8'));
   assert.equal(f.active,false);
   for(const n of f.nodes){
     assert(!n.credentials && !n.parameters.webhookUri);
     assert(/^n8n-nodes-base\.(manualTrigger|webhook|errorTrigger|code|if|set|splitInBatches|noOp|httpRequest|wait|discord)$/.test(n.type));
     if(n.type.endsWith('.httpRequest')){
       assert(['https://api.openai.com/v1/chat/completions','http://127.0.0.1:8790/review',
       "={{ 'http://127.0.0.1:5678/api/v1/executions/' + $json.execution.id + '?includeData=true' }}"].includes(n.parameters.url));
     }
   }
 }
 console.log('PASS snyk-policy',require('./package-lock.json').packages['node_modules/snyk-policy'].version,'no exceptions; COSH workflow allowlist');
}
main().catch(e=>{console.error(e.message);process.exitCode=1});
