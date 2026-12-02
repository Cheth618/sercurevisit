document.addEventListener('DOMContentLoaded',()=>{
 document.querySelectorAll('input[type="password"][autocomplete="current-password"]').forEach(input=>{
  const wrapper=document.createElement('span');wrapper.className='password-field';input.parentNode.insertBefore(wrapper,input);wrapper.append(input);
  const toggle=document.createElement('button');toggle.type='button';toggle.className='password-toggle';toggle.setAttribute('aria-label','Show password');toggle.setAttribute('aria-pressed','false');toggle.title='Show password';
  toggle.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7Z"></path><circle cx="12" cy="12" r="3"></circle><path class="eye-slash" d="m4 4 16 16"></path></svg>';wrapper.append(toggle);
  toggle.addEventListener('click',()=>{const visible=input.type==='password';input.type=visible?'text':'password';toggle.setAttribute('aria-label',visible?'Hide password':'Show password');toggle.setAttribute('aria-pressed',String(visible));toggle.title=visible?'Hide password':'Show password';toggle.classList.toggle('is-visible',visible)});
 });
 if(document.querySelector('form[action$="/logout/"]') && performance.getEntriesByType('navigation')[0]?.type==='reload'){
  const token=document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
  if(token) fetch('/accounts/logout/',{method:'POST',headers:{'X-CSRFToken':token}}).finally(()=>location.replace('/accounts/login/'));
 }
 const menu=document.getElementById('menuToggle'),side=document.getElementById('sidebar');
 if(menu&&side) menu.addEventListener('click',()=>side.classList.toggle('open'));
 const clock=document.getElementById('topbarClock');
 if(clock){const updateClock=()=>{const now=new Date();const timeParts=new Intl.DateTimeFormat('en-US',{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:true}).formatToParts(now);document.getElementById('clockTime').textContent=timeParts.filter(part=>['hour','minute','second'].includes(part.type)).map(part=>part.value).join(':');document.getElementById('clockMeridiem').textContent=timeParts.find(part=>part.type==='dayPeriod')?.value||'';document.getElementById('clockWeekday').textContent=new Intl.DateTimeFormat('en-US',{weekday:'long'}).format(now);document.getElementById('clockMonth').textContent=new Intl.DateTimeFormat('en-US',{month:'short'}).format(now);document.getElementById('clockDay').textContent=new Intl.DateTimeFormat('en-US',{day:'2-digit'}).format(now)};updateClock();setInterval(updateClock,1000)}
 const dropZone=document.getElementById('visitorDropZone'),fileInput=document.getElementById('visitor-file'),fileName=document.getElementById('selectedFileName');
 if(dropZone&&fileInput){
  const importForm=document.getElementById('visitorImportForm'),preview=document.getElementById('importPreview');
  const showFile=file=>{if(fileName)fileName.textContent=file?file.name:'Choose a file to see its name here.'};
  const previewFile=async file=>{
   showFile(file);if(preview)preview.hidden=true;if(!file||!importForm)return;
   if(file.size>5*1024*1024){if(preview){preview.hidden=false;const message=document.getElementById('previewMessage');message.textContent='The maximum file size is 5 MB.'}return}
   if(preview){preview.hidden=false;document.getElementById('previewMessage').textContent='Checking your file…'}
   const formData=new FormData();formData.append('file',file);const token=importForm.querySelector('[name="csrfmiddlewaretoken"]')?.value;
   try{
    const response=await fetch(importForm.dataset.previewUrl,{method:'POST',headers:{'X-CSRFToken':token},body:formData});const result=await response.json();
    const message=document.getElementById('previewMessage'),errorsBox=document.getElementById('previewRowErrors'),body=document.getElementById('previewRows');body.replaceChildren();errorsBox.replaceChildren();errorsBox.hidden=true;
    if(!response.ok){message.textContent=result.error||'Could not preview this file.';return}
    document.getElementById('previewTotal').textContent=result.total_rows;document.getElementById('previewValid').textContent=result.valid_rows;document.getElementById('previewErrorsCount').textContent=result.error_count;
    result.rows.forEach(row=>{const tr=document.createElement('tr');['full_name','email','phone','company','purpose','host','status','check_in_at','check_out_at'].forEach(key=>{const td=document.createElement('td');td.textContent=row[key]||'—';tr.append(td)});body.append(tr)});
    message.textContent=result.total_rows?'Showing up to 10 valid rows from this file.':'No visitor rows found.';
    if(result.errors.length){errorsBox.hidden=false;const title=document.createElement('b');title.textContent='Rows with errors';errorsBox.append(title);const ul=document.createElement('ul');result.errors.forEach(error=>{const li=document.createElement('li');li.textContent=error;ul.append(li)});errorsBox.append(ul)}
   }catch{if(preview)document.getElementById('previewMessage').textContent='Could not preview this file. Check your connection and try again.'}
  };
  fileInput.addEventListener('change',()=>previewFile(fileInput.files[0]));
  ['dragenter','dragover'].forEach(name=>dropZone.addEventListener(name,event=>{event.preventDefault();dropZone.classList.add('drag-over')}));
  ['dragleave','drop'].forEach(name=>dropZone.addEventListener(name,event=>{event.preventDefault();dropZone.classList.remove('drag-over')}));
  dropZone.addEventListener('drop',event=>{const file=event.dataTransfer.files[0];if(file){const transfer=new DataTransfer();transfer.items.add(file);fileInput.files=transfer.files;previewFile(file)}});
 }
 document.querySelectorAll('[data-confirm]').forEach(b=>b.addEventListener('click',e=>{if(!confirm(b.dataset.confirm))e.preventDefault()}));
 const form=document.getElementById('visitorForm');
 if(form) form.addEventListener('submit',e=>{let ok=true;form.querySelectorAll('input[required],select[required]').forEach(x=>{x.classList.remove('invalid');if(!x.value.trim()){x.classList.add('invalid');ok=false}});const p=form.querySelector('[name="phone"]');if(p&&p.value){const n=p.value.replace(/\D/g,'').length;if(n<10||n>15){p.classList.add('invalid');ok=false}}if(!ok){e.preventDefault();alert('Please correct the highlighted fields and enter a valid phone number.')}});
 const search=document.getElementById('visitorSearch');if(search)search.addEventListener('input',()=>document.querySelectorAll('tbody tr').forEach(r=>r.style.display=r.innerText.toLowerCase().includes(search.value.toLowerCase())?'':'none'));
 document.querySelectorAll('[data-count]').forEach(el=>{const target=Number(el.dataset.count),step=Math.max(1,Math.ceil(target/18));let n=0;const timer=setInterval(()=>{n=Math.min(target,n+step);el.textContent=n;if(n>=target)clearInterval(timer)},28)});
 document.querySelectorAll('.message').forEach(m=>setTimeout(()=>{m.classList.add('hide');setTimeout(()=>m.remove(),350)},4000));
});
