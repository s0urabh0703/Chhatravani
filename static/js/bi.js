(() => {
  'use strict';
  const data = document.getElementById('bi-data');
  const root = document.getElementById('bi-charts');
  const status = document.getElementById('bi-status');
  if (!data || !root || !status) return;
  if (typeof Chart === 'undefined') { status.textContent = 'Chart library unavailable. Detailed tables remain available.'; return; }
  const tables = JSON.parse(data.textContent);
  const palette = ['#2563eb','#0f766e','#b45309','#7c3aed','#be123c','#475569'];
  let count = 0;
  for (const [name, rows] of Object.entries(tables)) {
    if (name === 'Overview' || name.includes('duration') || !rows.length) continue;
    const time = name.endsWith(' submissions');
    const pie = name === 'Status' || name === 'Category';
    const type = time ? 'line' : pie ? 'doughnut' : 'bar';
    // Limit visual categories only; the full authorized table remains below.
    const shown = time ? rows.slice(-60) : rows.slice(0,15);
    const col = document.createElement('div'); col.className = 'col-lg-6';
    const card = document.createElement('div'); card.className = 'card p-3 h-100';
    const heading = document.createElement('h5'); heading.textContent = name; card.append(heading);
    const note = document.createElement('small'); note.className = 'text-muted';
    note.textContent = (shown.length < rows.length ? `Showing ${shown.length} of ${rows.length} groups. ` : '') + (time ? 'Observed submission periods only.' : 'Complaint counts.'); card.append(note);
    const wrap = document.createElement('div'); wrap.className = 'bi-chart-wrap';
    const canvas = document.createElement('canvas'); canvas.setAttribute('role','img'); canvas.setAttribute('aria-label',name + '; values in detailed table below'); wrap.append(canvas); card.append(wrap); col.append(card); root.append(col);
    const chart = new Chart(canvas,{type,data:{labels:shown.map(r=>r[0]),datasets:[{label:'Complaints',data:shown.map(r=>r[1]),backgroundColor:pie?shown.map((_,i)=>palette[i%palette.length]):palette[0],borderColor:palette[0],tension:0}]},options:{responsive:true,maintainAspectRatio:false,animation:false,indexAxis:type==='bar'?'y':'x',plugins:{legend:{display:pie}},scales:pie?{}:type==='bar'?{x:{beginAtZero:true,ticks:{precision:0}}}:{y:{beginAtZero:true,ticks:{precision:0}}}}});
    const button=document.createElement('button'); button.type='button'; button.className='btn btn-sm btn-outline-secondary mt-2'; button.textContent='Download chart PNG'; button.addEventListener('click',()=>{const a=document.createElement('a');a.href=chart.toBase64Image();a.download=name.replace(/[^a-z0-9]+/gi,'-')+'.png';a.click();});card.append(button); count++;
  }
  status.textContent = count ? 'Charts use the same filtered, authorized data as the tables below.' : 'No chartable observations.';
})();
