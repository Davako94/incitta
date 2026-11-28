const form=document.getElementById('form-ricerca');
const q=document.getElementById('q');
const comune=document.getElementById('comune');
const out=document.getElementById('risultati-ricerca');
const status=document.getElementById('esito-ricerca');
const params=new URLSearchParams(typeof window!=='undefined'?window.location.search:'');
if(params.has('q'))q.value=params.get('q')||'';
if(params.has('comune'))comune.value=params.get('comune')||'';
const SLUG_RE=/^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const cleanText=(value,limit)=>typeof value==='string'
  ? value.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g,'').trim().slice(0,limit)
  : '';
function safeUrl(value){
  if(typeof value!=='string'||value.length>2048||/[\u0000-\u0020\u007f\\]/.test(value))return '';
  try{
    const url=new URL(value);
    if(!['http:','https:'].includes(url.protocol)||!url.hostname||url.username||url.password)return '';
    return url.href;
  }catch{return '';}
}
function normalizeRow(value){
  if(!value||typeof value!=='object'||Array.isArray(value))return null;
  const row={
    comune:cleanText(value.comune,120),
    comuneSlug:cleanText(value.comuneSlug,80),
    tipo:cleanText(value.tipo,100),
    titolo:cleanText(value.titolo,500),
    testo:cleanText(value.testo,5000),
    url:safeUrl(value.url)
  };
  if(!row.comune||!SLUG_RE.test(row.comuneSlug)||!row.tipo||!row.titolo)return null;
  return row;
}
function resultCard(row){
  const article=document.createElement('article');
  article.className='avviso news';
  const body=document.createElement('div');
  const heading=document.createElement('h3');
  if(row.url){
    const link=document.createElement('a');
    link.href=row.url;
    link.rel='noopener noreferrer';
    link.textContent=row.titolo;
    heading.appendChild(link);
  }else{
    heading.textContent=row.titolo;
  }
  const meta=document.createElement('div');
  meta.className='meta';
  for(const value of [row.comune,row.tipo]){
    const item=document.createElement('span');
    item.textContent=value;
    meta.appendChild(item);
  }
  body.append(heading,meta);
  article.appendChild(body);
  return article;
}
function render(matches){
  const fragment=document.createDocumentFragment();
  if(matches.length){
    matches.forEach(row=>fragment.appendChild(resultCard(row)));
  }else{
    const message=document.createElement('p');
    message.textContent='Nessun risultato. Prova un altro termine o comune.';
    fragment.appendChild(message);
  }
  out.replaceChildren(fragment);
}
let rows=[];
let loaded=false;
const dataReady=fetch('ricerca.json')
  .then(response=>{if(!response.ok)throw new Error('Ricerca non disponibile');return response.json();})
  .then(data=>{if(!Array.isArray(data))throw new Error('Indice di ricerca non valido');rows=data.map(normalizeRow).filter(Boolean);loaded=true;})
  .catch(()=>{rows=[];loaded=false;});
async function search(){
  await dataReady;
  if(!loaded){status.textContent='Ricerca momentaneamente non disponibile.';out.replaceChildren();return;}
  const term=q.value.trim().toLocaleLowerCase('it');
  const town=comune.value;
  const matches=rows.filter(row=>(!town||row.comuneSlug===town)&&
    (!term||row.titolo.toLocaleLowerCase('it').includes(term)||row.testo.toLocaleLowerCase('it').includes(term)));
  status.textContent=matches.length+' risultati';
  render(matches);
}
form.addEventListener('submit',async event=>{event.preventDefault();await search();});
if(params.has('q')||params.has('comune'))search();