// Usage: node tools/web_recipe.cjs CLEAN.nds RELEASE.nds eu|us1
// Developer only. Neither input is copied into the web directory.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib');
const dir=path.resolve(__dirname,'../docs/patcher');
const {u32,unpack,decode,pack,encode,hash,check,build}=require(dir+'/engine.js');
const [clean,patched,region]=process.argv.slice(2);
const rom=new Uint8Array(fs.readFileSync(clean)),target=new Uint8Array(fs.readFileSync(patched));
const assert=require('node:assert/strict');

function files(b) {
  const fn=u32(b,64),fat=u32(b,72),names=[];
  function walk(id,prefix) {
    const entry=fn+8*id;
    let pos=fn+u32(b,entry),slot=u32(b,entry+4)&65535;
    while(b[pos]) {
      const type=b[pos++],n=type&127;
      const name=prefix+String.fromCharCode(...b.subarray(pos,pos+n));pos+=n;
      if(type&128) {walk(u32(b,pos)&4095,name+'/');pos+=2;}
      else names[slot++]=name;
    }
  }
  walk(0,'');
  const out=new Map();
  for(let i=0;i<u32(b,76)/8;i++)out.set(names[i]||'ov'+i,[u32(b,fat+i*8),u32(b,fat+i*8+4)]);
  for(const [name,j] of [['ARM9',32],['ARM7',48]])out.set(name,[u32(b,j),u32(b,j)+u32(b,j+12)]);
  return out;
}
function kind(name,v){
  if(name==='ARM9'||/^ov\d+$/.test(name))return 1;
  if(v.length>=8 && u32(v,0)===0x37375a4c) return v[4]===247?3:v[4]===16?2:0;
  return 0;
}
function compression(raw,blz) {
  const tokens=new Map(),plain=unpack(raw,blz,tokens);
  const prefix=blz?raw.length-(u32(raw,raw.length-8)&0xffffff):0;
  const plan=[+blz,prefix,[],0,[]];
  const trial=pack(plain,plan,tokens);
  if(blz)plan[2]=Array.from(raw.subarray(raw.length-raw[raw.length-5],raw.length-8));
  else plan[2]=Array.from(raw.subarray(trial.length));
  if(blz) {
    // The final control byte can have unused low bits set by the original encoder.
    for(let i=prefix;i<Math.min(prefix+16,trial.length-8);i++)plan[3]|=trial[i]^raw[i];
  }
  return plan;
}
function packing(v,k) {
  if(k===1)return compression(v,true);
  if(k===2)return [2,compression(v.subarray(4),false)];
  const n=Math.ceil((u32(v,4)>>>8)/4096),base=8+n*2,plan=[3];
  let at=base;
  for(let i=0;i<n;i++){
    const end=base+v[8+i*2]+v[9+i*2]*256;
    check(v[at]===16,'unexpected stored chunk');
    plan.push(compression(v.subarray(at,end),false));at=end;
  }
  return plan;
}
const eq=(a,b)=>a.length===b.length && Buffer.compare(a,b)===0;
const inputs=[],refs=[rom],steps=[],stats=[];
const rawNames=new Map();
function prepare() {
  const old=files(rom), updated=files(target), segments=[];
  let last=0;
  for(const [name,[a,b]] of [...updated].sort((a,b)=>a[1][0]-b[1][0])){
    if(a===b)continue;
    check(a>=last,'overlapping '+name);
    if(a>last)segments.push(['layout',target.subarray(last,a)]);
    last=b;
    const prev=old.get(name),v=target.subarray(a,b);
    if(prev && eq(rom.subarray(...prev),v)) {segments.push([name,v,prev[0]]);continue;}
    const k=kind(name,v);
    if(!k){segments.push([name,v]);continue;}
    const plain=decode(v,k),plan=packing(v,k);
    const rebuilt=encode(plain,plan);
    if(!eq(v,rebuilt))throw Error('repack '+name+' '+v.length+' '+rebuilt.length+' '+v.findIndex((c,j)=>c!==rebuilt[j]));
    segments.push([name,plain,null,plan]);
  }
  if(last<target.length)segments.push(['layout',target.subarray(last)]);
  for(const [name,[x,y]] of old){
    const v=rom.subarray(x,y),k=kind(name,v);
    if(!k)continue;
    if(k===1 && (v.length<8 || v[v.length-5]<8 || v[v.length-5]>11))continue;
    const plain=decode(v,k);
    rawNames.set(name,refs.length);refs.push(plain);inputs.push([x,y,k]);
  }
  return segments;
}

// Audit the literal runs independently of the encoder's bounded match search.
// Search every 16-byte source window, including all decoded input resources.
function auditLiterals(){
  const words=new Map();
  for(const [,ops,plan] of steps){
    const packs=!plan?[]:plan[0]===1?[plan]:plan.slice(1);
    for(const p of packs)check(p[2].length<=3 && p[2].every(x=>x===255||x===0),'unexpected padding');
    for(const op of ops){
      if(typeof op!=='string') continue;
      const v=Buffer.from(op,'base64');
      for(let j=0;j+16<=v.length;j++){
        const key=v.readUInt32LE(j);
        if(!words.has(key))words.set(key,new Set());
        words.get(key).add(v.toString('hex',j,j+16));
      }
    }
  }
  let matches=new Set();
  for(const v of refs){
    const b=Buffer.from(v.buffer,v.byteOffset,v.byteLength);
    for(let i=0;i+16<=b.length;i++){
      const wordsAt=words.get(b.readUInt32LE(i));
      if(wordsAt && wordsAt.has(b.toString('hex',i,i+16)))matches.add(b.toString('hex',i,i+16));
    }
  }
  console.log('Matching 16-byte literal windows:',matches.size);
  assert.equal(matches.size,0,'Unexpected original resource in literal data');
}

// Index six-byte windows across the raw input and decoded resources. Store
// source coordinates for matches, including assets moved to a different file.
function indexSources(){
  const starts=[],head=new Int32Array(1<<24);
  let length=1;
  for(const v of refs){starts.push(length);length+=v.length;}
  const chain=new Int32Array(length);
  function key(v,i) {
    return (Math.imul(v[i]+256*v[i+1]+65536*v[i+2],0x197325)+
      Math.imul(v[i+3]+256*v[i+4]+65536*v[i+5],0x93d1b3))&0xffffff;
  }
  for(let id=0;id<refs.length;id++){
    const v=refs[id],start=starts[id];
    for(let i=0;i+6<=v.length;i++){
      if(i && v[i-1]===v[i] && v[i]===v[i+1] && v[i]===v[i+2] && v[i]===v[i+3] && v[i]===v[i+4] && v[i]===v[i+5])continue;
      const k=key(v,i);chain[start+i]=head[k];head[k]=start+i;
    }
  }
  return function match(v,i){
    let best=5,ref=-1,pos=0;
    for(let at=head[key(v,i)],tries=0;at && tries<256;at=chain[at],tries++){
      let lo=0,hi=starts.length;
      while(lo+1<hi){const mid=(lo+hi)>>1;if(starts[mid]<=at)lo=mid;else hi=mid;}
      const src=refs[lo],p=at-starts[lo];
      if(src[p+best]!==v[i+best])continue;
      let n=0;while(i+n<v.length && src[p+n]===v[i+n])n++;
      if(n>best){best=n;ref=lo;pos=p;if(i+n===v.length || n>=4096)break;}
    }
    return ref<0?null:[ref,pos,best];
  };
}

function generate(segments){
  const match=indexSources(),ids=new Map([[0,0]]),used=[];
  let previous=null;
  for(const [name,v,raw,plan] of segments){
    if(raw!=null && previous && previous[1][1]+previous[0]===raw){
      previous[0]+=v.length;previous[1][2]+=v.length;continue;
    }
    const ops=[],step=[v.length,ops];
    steps.push(step);previous=null;
    if(raw!=null){ops.push(0,raw,v.length);previous=step;continue;}
    if(plan)step.push(plan);
    let at=0,begin=0,sum=0,max=0;
    function flush(){
      if(at>begin){
        ops.push(Buffer.from(v.subarray(begin,at)).toString('base64'));
        max=Math.max(max,at-begin);sum+=at-begin;
      }
    }
    while(at<v.length){
      let end=at+1;
      while(end<v.length && v[end]===v[at])end++;
      let copy=end-at>=32?[-1,v[at],end-at]:at+6<=v.length?match(v,at):null;
      if(!copy){at++;continue;}
      flush();
      const [id,pos,n]=copy;
      if(id>0 && !ids.has(id)){used.push(inputs[id-1]);ids.set(id,used.length);}
      ops.push(id<0?-1:ids.get(id),pos,n);
      at+=n;begin=at;
    }
    flush();
    if(name.includes('/worksday.')||name.includes('/worksnight.')) {
      assert.equal(sum,0,name);assert.deepEqual(ops,[ids.get(rawNames.get(name.replace('worksday','pga').replace('worksnight','pgb'))),0,v.length]);
    }
    stats.push({name,sum,max});
  }
  return used;
}
async function main(){
  const base=await hash(rom);
  assert.equal(base,{eu:'658a6f35f1f6e4cb29faaf9d3c2d2b73664f3ae8a68c0c16435ae20c4d2ab240',
    us1:'b2b7031f1d08dd0544952757a1ab2164501b16fae2a44b64954a03a76e31fb87'}[region]);
  const segments=prepare();
  const recipe={base,target:await hash(target),size:target.length,inputs:generate(segments),steps};
  auditLiterals();
  const json=JSON.stringify(recipe);
  const zipped=zlib.gzipSync(json,{level:9});
  console.log(region,recipe.target,steps.length,'steps',recipe.inputs.length,'resources',zipped.length,'gzip bytes');
  console.log('literals',stats.reduce((n,x)=>n+x.sum,0),stats.sort((a,b)=>b.max-a.max).slice(0,10));
  const result=await build(rom,JSON.parse(zlib.gunzipSync(zipped)));
  assert(eq(result,target),'failed binary verification');
  const obj={base,target:recipe.target,sha:await hash(zipped),data:zipped.toString('base64')};
  fs.writeFileSync(path.join(dir,region+'.js'),'globalThis.WW_'+region+'='+JSON.stringify(obj)+';\n');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
