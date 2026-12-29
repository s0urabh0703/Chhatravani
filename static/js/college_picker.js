(() => {
 const root=document.getElementById('college-picker'); if(!root)return;
 const el=id=>root.querySelector('#'+id);
 const state=el('state'), district=el('district'), city=el('city'), search=el('college-search'), select=el('college-id'), other=el('other-college'), msg=el('college-message'), details=el('college-details');
 let timer, seq=0, locSeq=0, rows=[];
 const trigger=el('college-open'), results=el('college-results');
 function openList(open){results.hidden=!open;trigger.setAttribute('aria-expanded',String(open));}
 function choose(value){select.value=value;select.dispatchEvent(new Event('change'));openList(false);trigger.focus();}
 function item(value,name,meta,status){const b=document.createElement('button');b.type='button';b.className='list-group-item list-group-item-action text-start';const title=document.createElement('div');title.className='fw-semibold';title.textContent=name;b.append(title);if(meta){const line=document.createElement('div');line.className='small text-muted';line.textContent=meta;b.append(line);}if(status){const line=document.createElement('div');line.className='small text-muted';line.textContent=status;b.append(line);}b.addEventListener('click',()=>choose(value));results.append(b);}
 trigger.addEventListener('click',()=>openList(results.hidden));
 root.addEventListener('keydown',e=>{if(e.key==='Escape'&&!results.hidden){e.preventDefault();openList(false);trigger.focus();}if(e.key==='ArrowDown'&&e.target===trigger){e.preventDefault();openList(true);results.querySelector('button')?.focus();}});
 document.addEventListener('click',e=>{if(!results.contains(e.target)&&e.target!==trigger&&e.target!==search)openList(false);});
 select.addEventListener('invalid',e=>{e.preventDefault();trigger.focus();openList(true);msg.textContent='Please select an institution or Others.';});
 function toggle(){const yes=select.value==='others';other.hidden=!yes;state.required=yes;district.required=yes;other.querySelectorAll('input,textarea').forEach(e=>{e.disabled=!yes;e.required=yes;});}
 function options(){select.replaceChildren(new Option('Select your college',''));results.replaceChildren();trigger.textContent='Select your college';for(const c of rows){select.add(new Option(c.name,String(c.id)));item(String(c.id),c.name,[c.city,c.district,c.state].filter(Boolean).join(' · '),[c.aishe_code,c.status==='Pending'?'Pending verification':''].filter(Boolean).join(' · '));}select.add(new Option('Others — My college is not listed','others'));item('others','Others — My college is not listed','Enter institution details manually','');}
 async function locations(){const n=++locSeq;try{const r=await fetch(root.dataset.locations+'?'+new URLSearchParams({state:state.value,district:district.value}));if(!r.ok)throw Error();const data=await r.json();if(n!==locSeq)return;for(const [id,values] of [['college-districts',data.districts],['college-cities',data.cities]])el(id).replaceChildren(...values.map(v=>new Option(v,v)));}catch(e){if(n===locSeq){el('college-districts').replaceChildren();el('college-cities').replaceChildren();}}}
 async function load(n){try{const r=await fetch(root.dataset.url+'?'+new URLSearchParams({q:search.value,state:state.value,district:district.value,city:city.value}));if(!r.ok)throw Error();const data=await r.json();if(n!==seq)return;rows=data;options();msg.textContent=rows.length===100?'Showing first 100 matches. Refine your search.':rows.length+' institutions found.';toggle();}catch(e){if(n===seq)msg.textContent='Unable to load colleges. Change search to retry, or choose Others.';}}
 function schedule(){clearTimeout(timer);const n=++seq;details.hidden=true;rows=[];options();toggle();msg.textContent='Searching…';timer=setTimeout(()=>load(n),250);}
 function changed(){if(select.value==='others'){locations();return;}schedule();locations();}
 state.addEventListener('change',()=>{district.value='';city.value='';changed();});
 district.addEventListener('input',()=>{city.value='';changed();});city.addEventListener('input',changed);
 search.addEventListener('input',()=>{schedule();openList(true);});
 select.addEventListener('change',()=>{clearTimeout(timer);++seq;toggle();details.hidden=true;const c=rows.find(x=>String(x.id)===select.value);trigger.textContent=c?c.name:select.value==='others'?'Others — My college is not listed':'Select your college';if(!c)return;state.value=c.state||'';district.value=c.district||'';city.value=c.city||'';search.value=c.name;details.replaceChildren();for(const [label,value] of [['Institution',c.name],['State',c.state],['District',c.district],['City',c.city],['Address',c.address],['PIN',c.pin],['AISHE code',c.aishe_code],['Type',c.institution_type],['University',c.affiliated_university]]){const line=document.createElement('div');line.textContent=label+': '+(value||'Not available');details.append(line);}details.hidden=false;msg.textContent='Institution selected.';locations();});
 el('college-reset').addEventListener('click',()=>{state.value=district.value=city.value=search.value='';schedule();locations();});
 toggle();schedule();locations();
})();
