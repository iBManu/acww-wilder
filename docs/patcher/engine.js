// Shared by the browser and the offline release builder. No dependencies.
const Wilder = (() => {
  const u32 = (b, i) => new DataView(b.buffer, b.byteOffset, b.length).getUint32(i, true);
  const bytes = n => [n & 255, n >>> 8 & 255, n >>> 16 & 255, n >>> 24];
  const check = (v, msg = 'recipe') => { if (!v) throw Error(msg); };
  const B = Uint8Array;

  // BLZ is read backwards, LZ10 forwards. The optional token map is build-only.
  function unpack(b, blz, tokens) {
    const end = b.length;
    const prefix = blz ? end - (u32(b,end-8) & 0xffffff) : 0;
    const size = blz ? end + u32(b,end-4) : u32(b,0) >>> 8;
    check(size <= 0x1000000 && prefix >= 0);
    const out = new B(size);
    const step = blz ? -1 : 1;
    let i = blz ? end - b[end-5] - 1 : 4;
    let p = blz ? size-1 : 0;
    const next = () => { check(i>=0 && i<end); const v=b[i]; i+=step; return v; };
    if (blz) out.set(b.subarray(0,prefix));
    let flags, bit=0;
    while (blz ? p>=prefix : p<size) {
      if (!bit) { flags=next(); bit=128; }
      if (flags & bit) {
        const word=next()*256+next();
        let count=(word>>>12)+3;
        const dist=(word&4095)+(blz?3:1);
        if (tokens) tokens.set(blz ? size-1-p : p,word);
        check(p-step*dist>=0 && p-step*dist<size);
        while (count--) { out[p]=out[p-step*dist]; p+=step; }
      } else { out[p]=next(); p+=step; }
      bit>>=1;
    }
    return out;
  }

  function decode(b, kind) {
    if (kind===1) return unpack(b,true);
    if (kind===2) return unpack(b.subarray(4),false);
    if (kind===3) {
      const out=new B(u32(b,4)>>>8);
      const base=8+2*Math.ceil(out.length/4096);
      let start=base;
      for(let j=0;j*4096<out.length;j++) {
        const end=base+b[8+2*j]+256*b[9+2*j];
        const part=b.subarray(start,end);
        out.set((part[0] ? unpack(part,false) : part.subarray(4)).subarray(0,Math.min(4096,out.length-j*4096)),j*4096);
        start=end;
      }
      return out;
    }
    return b;
  }

  // Recreate the compressor's decisions from the player's data. Store only
  // deviations in match length/distance, never the original literal stream.
  function pack(input, plan, actual) {
    const [blz,prefix,padding,finalBits,exceptions]=plan;
    const b=blz ? input.slice(prefix).reverse() : input;
    const out=[], head=new Int32Array(65536), prev=new Int32Array(b.length);
    let at=0, ex=0, last=0;
    const min=blz ? 3 : 1;
    function advance() {
      const key=b[at]*256+(b[at+1]||0);
      prev[at]=head[key]; head[key]=++at;
    }
    while(at<b.length) {
      const flag=out.length;out.push(0);
      for(let bit=128;bit && at<b.length;bit>>=1) {
        let best=2, word=-1;
        const limit=Math.min(b.length-at,18);
        for(let j=head[b[at]*256+b[at+1]]-1;j>=0 && at-j<4096+min && best<limit;j=prev[j]-1) {
          if(at-j<(blz?3:2) || b[j+best]!==b[at+best])continue;
          let n=2;
          while(n<limit && b[j+n]===b[at+n])n++;
          if(n>best) {best=n;word=(n-3)*4096+at-j-min;}
        }
        if(actual) {
          const want=actual.get(at)??-1;
          if(want!==word){ exceptions.push(at-last,want);last=at;word=want; }
        } else if(ex<exceptions.length && at===last+exceptions[ex]) {
          last=at;word=exceptions[ex+1];ex+=2;
        }
        if(word<0) {out.push(b[at]);advance();}
        else {
          out[flag]|=bit;out.push(word>>>8,word&255);
          let n=(word>>>12)+3;while(n--)advance();
        }
      }
      if(at===b.length)out[flag]|=finalBits;
    }
    if(!blz)return B.from([16,...bytes(b.length).slice(0,3),...out,...padding]);
    const len=prefix+out.length+padding.length+8;
    const dst=new B(len);
    dst.set(input.subarray(0,prefix));dst.set(out.reverse(),prefix);
    dst.set(padding,len-8-padding.length);
    dst.set([...bytes(len-prefix).slice(0,3),8+padding.length,...bytes(input.length-len)],len-8);
    return dst;
  }

  function encode(b,plan) {
    if(!plan)return b;
    if(plan[0]===1)return pack(b,plan);
    const chunks=plan.slice(1).map((part,i)=>pack(b.subarray(i*4096,plan[0]===2?b.length:(i+1)*4096),part));
    const header=[76,90,55,55];
    let length=0;
    if(plan[0]===3)header.push(247,...bytes(b.length).slice(0,3));
    for(const c of chunks) {
      length+=c.length;
      if(plan[0]===3)header.push(length&255,length>>>8);
    }
    const result=new B(header.length+length); result.set(header);
    let off=header.length;
    for(const c of chunks){result.set(c,off);off+=c.length;}
    return result;
  }

  const hash=async b=>Array.from(new B(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
  const base64=s=>B.from(atob(s),x=>x.charCodeAt(0));
  async function build(source,recipe,progress=()=>{}) {
    const {inputs,steps,target,size,base}=recipe;
    check(size===67108864 && await hash(source)===base,'rom');
    const refs=[source,...inputs.map(([x,y,k])=>decode(source.subarray(x,y),k))];
    const out=new B(size);
    let offset=0;
    for(let i=0;i<steps.length;i++) {
      const [n,ops,plan]=steps[i];
      const b=plan?new B(n):out.subarray(offset,offset+n);
      let p=0;
      for(let j=0;j<ops.length;) {
        const key=ops[j++];
        if(typeof key==='string') {
          const v=base64(key);b.set(v,p);p+=v.length;
        } else {
          const x=ops[j++],len=ops[j++];
          if(key===-1)b.fill(x,p,p+len);
          else b.set(refs[key].subarray(x,x+len),p);
          p+=len;
        }
      }
      check(p===n);
      if(plan) {
        const data=encode(b,plan);
        out.set(data,offset);offset+=data.length;
      } else offset+=n;
      if(!(i%24))await progress(offset/size);
    }
    check(offset===size && await hash(out)===target,'output');
    return out;
  }
  function expand(data,format) {
    const old=262144, size=524288, cookie='|-DESMUME SAVE-|';
    let n=data.length;
    const dsv=format==='dsv';
    if(dsv){
      const p=n-cookie.length-24;
      check(p>=old && String.fromCharCode(...data.slice(-cookie.length))===cookie,'save');
      n=u32(data,p);
      check(p>=n && u32(data,p+4)===n && u32(data,p+12)===3 && u32(data,p+16)===n && !u32(data,p+20),'save');
    }
    check((dsv||format==='sav') && (n===old||n===size),'save');
    const result=new B(size+data.length-n);
    result.set(data.subarray(0,n));result.fill(255,n,size);
    if(dsv) {
      result.set(data.subarray(n),size);
      result.set([size,size,6,3,size,0].flatMap(bytes),result.length-cookie.length-24);
    }
    return {result,expanded:n===old};
  }
  return {decode,encode,unpack,pack,build,expand,hash,base64,u32,check};
})();
if(typeof module!=='undefined')module.exports=Wilder;
