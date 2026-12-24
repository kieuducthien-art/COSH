// Offline: execute the actual Code node bodies, not reimplementations of their validators.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const read=name=>JSON.parse(readFileSync(new URL(name+'.json',import.meta.url),'utf8'));
const main=read('COSH_Review'), errors=read('COSH_Error');
const nodes=new Map([...main.nodes,...errors.nodes].map(n=>[n.name,n]));
const state={};
function code(name,items){
  const input={all:()=>items,first:()=>items[0]};
  const result=Function('$input','$','console',nodes.get(name).parameters.jsCode)(
    input,key=>({item:state[key],first:()=>state[key]}),{error:()=>{}});
  state[name]=result[0];
  return result;
}
for(const flow of [main,errors]){
  for(const [source,edges] of Object.entries(flow.connections)){
    assert(nodes.has(source));
    for(const edge of edges.main.flat()) assert(nodes.has(edge.node));
  }
  for(const n of flow.nodes){
    assert(/^[a-zA-Z_]+$/.test(n.name));
    assert(!n.credentials);
    for(const m of flow.nodes.filter(m=>m!==n)){
      assert(Math.abs(m.position[0]-n.position[0])>=260||Math.abs(m.position[1]-n.position[1])>=180);
    }
    if(n.type.endsWith('.httpRequest')||n.type.endsWith('.wait')){
      assert(n.retryOnFail && n.maxTries===3 && n.waitBetweenTries===3000);
    }
  }
}
assert.equal(main.settings.errorWorkflow,errors.id);
assert.equal(nodes.get('Loop').parameters.options.reset,false);
assert.equal(main.connections.Loop.main[0][0].node,'JS_Fan_In');
assert.equal(main.connections.Wait_Batch.main[0][0].node,'Loop');
const init=Object.fromEntries(nodes.get('Init_State').parameters.assignments.assignments.map(a=>[a.name,a.value]));
const rows=code('JS_Normalize',code('JS_Mock',[]));
const out=[];
for(const row of rows){
 let item={json:{...row.json,...init}};
 for(let i=0;i<4;i++){
  const gen=code('JS_Mock_Gen',code('JS_Request',[item]));
  const judge=code('JS_Mock_Judge',code('JS_Validate',gen));
  const [v]=code('JS_Judge',judge);
  assert.deepEqual(v.json.original_input,row.json.original_input);
  if(v.json.pass||v.json.retry_count===3){out.push(...code('JS_Result',[v]));break}
  item=code('JS_Increment',[v])[0];
 }
}
const result=code('JS_Fan_In',out)[0].json;
assert.deepEqual(result.rows.map(x=>[x.status,x.retry_count]),[['PASS',0],['PASS',1],['ALERT',3],['PASS',2]]);
assert(result.rows[2].feedback_log.includes('Attempt 4'));
assert(result.rows[1].feedback_log.includes('Generator JSON'));
assert(result.rows[3].feedback_log.includes('Evaluator JSON'));
assert.throws(()=>code('JS_Normalize',[{json:{body:[{},{}]}}]));
const forged=code('JS_Normalize',[{json:{body:{...rows[0].json.original_input,dry:true}}}]);
assert.equal(forged[0].json.dry,false);
const response=payload=>[{json:{choices:[{message:{content:JSON.stringify(payload)}}]}}];
for(const bad of [null,[],{pass:'true',score:99,errors:[]},{pass:true,score:84,errors:[]},{pass:true,score:100,errors:[],fake:true}]){
 assert(!code('JS_Judge',response(bad))[0].json.pass);
}
const fake=structuredClone(result.rows[0].draft);
fake.evidence[0].value=10000;
assert(code('JS_Validate',response(fake))[0].json.hard.length);
state.Error_Trigger={json:{execution:{id:'1',lastNodeExecuted:'LLM_Generator'}}};
const record=code('JS_Log_Error',[{json:{data:{resultData:{runData:{Webhook:[{data:{main:[[{json:{body:{id:'safe',token:'secret'}}}]]}}]}}}}}])[0].json;
assert.equal(record.node,'LLM_Generator');
assert.deepEqual(record.payload,[{id:'safe'}]);
console.log('PASS',result.rows.map(r=>r.status+'/'+r.retry_count), 'schema, state, routes, error redaction');
