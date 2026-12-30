'use strict';
const text={
 en:{
  rom:'Game',save:'Save file',reset:'Choose another file',local:'Files stay on this device',
  romTitle:'Patch ROM',romIntro:'Use an unmodified Animal Crossing: Wild World ROM. The region is detected automatically.',
  romDrop:'Drop your .nds file here',romDetail:'Europe or USA Rev 1',romChoose:'Choose ROM',
  romHint:'Updating from an older version? Start from the original ROM and back up your save before playing.',
  saveTitle:'Update save',saveIntro:'Make a 512 KiB copy of your Wild World save. Your town stays in its original region.',
  saveDrop:'Drop your save here',saveDetail:'Raw .sav or DeSmuME .dsv · 256 or 512 KiB',saveChoose:'Choose save',
  saveHint:'Keep a backup. Match the filename to the patched ROM and set your loader to 512 KiB. Expansion cannot restore lost data.',
  busy:'Checking file…',building:'Building Wilder World…',verify:'Verifying output…',ready:'Patched ROM ready',converted:'Save expanded',unchanged:'Already 512 KiB',
  selected:'ROM detected',patch:'Patch ROM',romGet:'Download patched ROM',saveGet:'Download save copy',resetError:'Check your file',saveInfo:'Keep your original file as a backup.',
  warning:'Neither town copy passed the checksum check. Use a known good backup before playing.',
  error:{rom:'Use a clean European (C677970C) or USA Rev 1 (7E62F586) .nds file. Patched or trimmed copies won’t work.',
    rev:'This is the original USA release. Only USA Rev 1 is supported.',
    save:'Select a 256 or 512 KiB .sav or a standard DeSmuME .dsv. Try exporting raw backup memory.',
    browser:'Open this page locally or over HTTPS in a current browser.',
    recipe:'The patch data is missing or damaged. Download a fresh copy of the patcher.',
    output:'Verification failed. No ROM was exported.',other:'Could not process this file. Check available memory and try again.',single:'Choose one file at a time.'}
 },
 es:{
  rom:'Juego',save:'Partida',reset:'Elegir otro archivo',local:'Todo se procesa en tu dispositivo.',
  romTitle:'Parchear ROM',romIntro:'Usa una copia sin modificar de Animal Crossing: Wild World. La región se detecta automáticamente.',
  romDrop:'Arrastra aquí tu archivo .nds',romDetail:'Europa o USA Rev 1',romChoose:'Elegir ROM',
  romHint:'Si ya jugabas a Wilder World, haz una copia de tu partida antes de actualizar.',
  saveTitle:'Ampliar partida',saveIntro:'Crea una copia de 512 KiB de tu partida de Wild World. Tu pueblo conservará su región original.',
  saveDrop:'Arrastra aquí tu partida',saveDetail:'.sav sin cabecera o .dsv de DeSmuME · 256 o 512 KiB',saveChoose:'Elegir partida',
  saveHint:'Guarda el original. Usa el mismo nombre que la ROM y configura el guardado a 512 KiB. Ampliar no recupera datos perdidos.',
  busy:'Comprobando archivo…',building:'Generando Wilder World…',verify:'Verificando el resultado…',ready:'ROM parcheada y verificada',converted:'Partida ampliada',unchanged:'Ya tiene 512 KiB',
  selected:'ROM detectada',patch:'Parchear ROM',romGet:'Descargar ROM parcheada',saveGet:'Descargar copia',resetError:'Revisa el archivo',saveInfo:'Conserva el archivo original como copia de seguridad.',
  warning:'Ninguna de las dos copias del pueblo superó la comprobación. Usa una copia de seguridad válida antes de jugar.',
  error:{rom:'Usa una ROM .nds limpia de Europa (C677970C) o USA Rev 1 (7E62F586), sin recortar ni parchear.',
    rev:'Es la primera edición de USA. Solo se admite USA Rev 1.',
    save:'Elige un .sav de 256 o 512 KiB o un .dsv estándar de DeSmuME. Prueba a exportar la partida en formato .sav.',
    browser:'Abre esta página como archivo local o por HTTPS en un navegador actualizado.',
    recipe:'Faltan datos del parche o están dañados. Descarga de nuevo el parcheador.',
    output:'La verificación falló. No se ha generado la descarga.',other:'No se pudo procesar el archivo. Comprueba la memoria disponible y vuelve a intentarlo.',single:'Elige un solo archivo.'}
 }
};
const el=id=>document.getElementById(id);
let lang='en',mode='rom',state='Drop',detail='',url='',busy=false;
let pending=null;
const zone=el('zone'),file=el('file'),link=el('download'),bar=document.querySelector('progress');
function render(){
  const t=text[lang];
  document.documentElement.lang=lang;
  document.title='Wilder World · '+t[mode];
  for(const node of document.querySelectorAll('[data-i]'))node.textContent=t[node.dataset.i];
  for(const id of ['en','es','save','rom']){
    el(id).setAttribute('aria-pressed',String(id===mode||id===lang));el(id).disabled=busy;
  }
  file.accept=mode==='rom'?'.nds':'.sav,.dsv';
  el('title').textContent=t[mode+'Title'];el('intro').textContent=t[mode+'Intro'];
  el('hint').textContent=t[mode+'Hint'];el('choose').textContent=t[mode+'Choose'];
  el('status').textContent=state==='Drop'?t[mode+'Drop']:t[state];
  el('detail').textContent=state==='Drop'?t[mode+'Detail']:state==='resetError'?t.error[detail]||t.error.other:t[detail]||detail;
  zone.classList.toggle('error',state==='resetError');
  zone.dataset.state=state;
  bar.hidden=!busy;
  el('choose').hidden=busy||!!url||!!pending;
  el('patch').hidden=busy||!pending;
  el('reset').hidden=busy||(!url&&!pending);link.hidden=!url;link.textContent=t[mode+'Get'];
}
function clear(){
  pending=null;
  if(url)URL.revokeObjectURL(url);
  link.removeAttribute('href');url='';file.value='';state='Drop';detail='';bar.removeAttribute('value');
}
function reset(next){if(!busy){clear();mode=next;render();}}
function validTown(data){
  for(const base of [0,0x15fe0]){
    let sum=0;
    for(let i=base;i<base+0x15fe0;i+=2)sum+=data[i]+256*data[i+1];
    if(!(sum&65535)&&sum>0)return true;
  }
  return false;
}
async function identify(data){
  Wilder.check(crypto.subtle && globalThis.DecompressionStream,'browser');
  const digest=await Wilder.hash(data);
  const pkg=[globalThis.WW_eu,globalThis.WW_us1].find(p=>p?.base===digest);
  if(!pkg){
    if(String.fromCharCode(...data.slice(12,16))==='ADME' && data[30]===0)throw Error('rev');
    throw Error(!globalThis.WW_eu||!globalThis.WW_us1?'recipe':'rom');
  }
  const region=pkg===globalThis.WW_eu?'EUR':'USA Rev 1';
  return {data,digest,pkg,region};
}
async function patch({data,digest,pkg,region}){
  const start=performance.now();
  state='building';detail=region;bar.value=0;render();
  await new Promise(resolve=>setTimeout(resolve,30));
  const packed=Wilder.base64(pkg.data);
  Wilder.check(await Wilder.hash(packed)===pkg.sha);
  const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const recipe=await new Response(stream).json();
  Wilder.check(recipe.base===digest && recipe.target===pkg.target);
  let time=0;
  const result=await Wilder.build(data,recipe,async ratio=>{
    bar.value=ratio*0.95;
    if(performance.now()-time>36){
      await new Promise(resolve=>setTimeout(resolve,1));time=performance.now();
    }
  });
  bar.value=1;
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches)
    await new Promise(resolve=>setTimeout(resolve,Math.max(0,800-(performance.now()-start))));
  state='ready';detail=region+' · 64 MiB · SHA-256 ✓';
  return [result,'Wilder World ('+region+').nds'];
}
function downloadCopy(bytes,name){
  url=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
  link.download=name;link.href=url;
}
el('patch').onclick=async()=>{
  if(busy||!pending)return;
  busy=true;
  const selected=pending;pending=null;
  try{downloadCopy(...await patch(selected));}
  catch(err){state='resetError';detail=err.message;}
  finally{busy=false;render();if(url)link.focus({preventScroll:true});}
};
async function processFiles(files){
  if(busy||!files.length)return;
  const f=files[0],count=files.length;
  clear();busy=true;state='busy';render();
  try{
    Wilder.check(count===1,'single');
    const ext=f.name.split('.').pop().toLowerCase();
    Wilder.check(mode==='rom'?ext==='nds' && [33554432,67108864].includes(f.size):
      ['sav','dsv'].includes(ext)&&f.size<=1048576,mode);
    const data=new Uint8Array(await f.arrayBuffer());
    if(mode==='rom'){
      pending=await identify(data);
      state='selected';detail=pending.region+' · '+f.name;
    }
    else{
      const {result,expanded}=Wilder.expand(data,ext);
      downloadCopy(result,f.name.replace(/\.(sav|dsv)$/i,'')+' - Wilder World.'+ext);
      state=expanded?'converted':'unchanged';detail=validTown(data)?'saveInfo':'warning';
    }

  }catch(err){state='resetError';detail=err.message;}
  finally{busy=false;render();if(url||pending)(pending?el('patch'):link).focus({preventScroll:true});}
}
for(const id of ['es','en'])el(id).onclick=()=>{lang=id;render();};
for(const id of ['rom','save'])el(id).onclick=()=>reset(id);
el('reset').onclick=()=>{reset(mode);el('choose').focus();};
el('choose').onclick=()=>file.click();
file.onchange=()=>processFiles(file.files);
for(const event of ['dragover','drop'])window.addEventListener(event,e=>e.preventDefault());
zone.ondragover=()=>zone.classList.add('drag');
zone.ondragleave=()=>zone.classList.remove('drag');
zone.ondrop=e=>{zone.classList.remove('drag');processFiles(e.dataTransfer.files);};
render();
