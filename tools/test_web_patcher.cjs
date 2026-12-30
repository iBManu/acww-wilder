// node tools/test_web_patcher.cjs [eu.nds us1.nds]
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {gunzipSync}=require('node:zlib');
const w=require('../docs/patcher/engine.js');
require('../docs/patcher/eu.js');
require('../docs/patcher/us1.js');

function testSaves() {
  for(const size of [262144,524288]) {
    const town=Buffer.alloc(size,0x3c);
    const raw=w.expand(town,'sav');
    assert.equal(raw.expanded,size===262144);
    assert.deepEqual(Buffer.from(raw.result),Buffer.concat([town,Buffer.alloc(524288-size,255)]));
    const footer=Buffer.alloc(24);
    [size,size,5,3,size,0].forEach((value,i)=>footer.writeUInt32LE(value,4*i));
    const cookie=Buffer.from('|-DESMUME SAVE-|');
    const custom=Buffer.from('metadata');
    const data=Buffer.concat([town,custom,footer,cookie]);
    const original=Buffer.from(data);
    const out=w.expand(data,'dsv');
    [524288,524288,6,3,524288,0].forEach((value,i)=>footer.writeUInt32LE(value,4*i));
    assert.deepEqual(Buffer.from(out.result),Buffer.concat([raw.result,custom,footer,cookie]));
    assert.deepEqual(data,original);
    data.writeUInt32LE(1,size+custom.length+12);
    assert.throws(()=>w.expand(data,'dsv'),/save/);
    assert.throws(()=>w.expand(town,'dsv'),/save/);
  }
  for(const n of [0,262143,262145,524289])assert.throws(()=>w.expand(new Uint8Array(n),'sav'),/save/);
}
async function testRecipes(){
  const files=process.argv.slice(2);
  assert([0,2].includes(files.length));
  for(const [i,pkg] of [WW_eu,WW_us1].entries()){
    const data=w.base64(pkg.data);
    assert.equal(await w.hash(data),pkg.sha);
    const r=JSON.parse(gunzipSync(data));
    assert.equal(r.target,pkg.target);
    assert.equal(r.base,pkg.base);
    await assert.rejects(w.build(new Uint8Array(1),r),/rom/);
    if(files.length){
      const src=new Uint8Array(fs.readFileSync(files[i]));
      const result=await w.build(src,r);
      assert.equal(await w.hash(result),pkg.target);
      assert.equal(await w.hash(src),pkg.base);
      console.log(i?'USA Rev 1':'EUR',pkg.target);
    }
  }
}
testSaves();
testRecipes().then(()=>console.log('Save and recipe checks passed.')).catch(e=>{console.error(e);process.exitCode=1;});
