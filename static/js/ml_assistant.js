(() => {
 const el = id => document.getElementById(id);
 const panel = el('ml-assistant'), button = el('ml-analyze'), apply = el('ml-apply'), output = el('ml-result');
 let result = null;
 const clear = () => {result = null; apply.hidden = true; output.textContent = '';};
 for (const id of ['title','description']) el(id).addEventListener('input',clear);
 button.addEventListener('click', async () => {
   clear(); button.disabled = true;
   const title = el('title').value, description = el('description').value;
   try {
     const response = await fetch(panel.dataset.url,{method:'POST',body:new URLSearchParams({title,description,csrf_token:panel.dataset.token}),credentials:'same-origin'});
     if (!response.ok) throw Error('Request failed');
     const data = await response.json();
     if (title !== el('title').value || description !== el('description').value) return;
     result = data;
     output.textContent = `Category: ${data.category || 'Choose manually'}\nDepartment: ${data.department || 'Choose manually'}\n${data.urgent ? 'Potential urgent safety concern: seek immediate appropriate help if needed; review priority.' : 'Review priority manually; absence of a warning does not establish safety.'}\nSimilar public complaint IDs: ${data.similar.join(', ') || 'None found in searched records'}`;
     apply.hidden = !data.category;
   } catch (_) { output.textContent = 'Assistant unavailable. You can still submit manually.'; }
   finally {button.disabled = false;}
 });
 apply.addEventListener('click', () => {
   if (!result) return;
   for (const id of ['category','department']) if ([...el(id).options].some(o=>o.value===result[id])) el(id).value=result[id];
 });
})();
