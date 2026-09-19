const $ = id => document.getElementById(id);
const state = {job:null, page:0, size:6, ready:false, polling:null, follow:true, selected:null};
const svgNS='http://www.w3.org/2000/svg';
const formatScore = x => Number.isFinite(x) ? `${(x*100).toFixed(1)}%` : '—';
const formatTime = s => s < 60 ? `${s.toFixed(1)} s` : `${Math.floor(s/60)}m ${Math.round(s%60)}s`;
const running = () => ['queued','preparing','running'].includes(state.job?.status);
function error(message=''){ $('error').textContent=message; $('error').hidden=!message; }
async function request(url, options={}) {
  const response=await fetch(url,options);
  const data=await response.json();
  if(!response.ok) throw new Error(data.error || '请求失败，请重试。');
  return data;
}
function svgElement(tag, attrs={}, text) {
  const el=document.createElementNS(svgNS,tag);
  Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,String(v)));
  if(text!==undefined)el.textContent=text;
  return el;
}
function phaseLabel(job){
  if(job.status==='complete')return '评分完成';
  if(job.status==='cancelled')return '已停止';
  if(job.status==='failed')return '评分未完成';
  return {queued:'等待处理',validating:'校验 CSV',generating:'生成候选',features:'计算特征',retrieval:'检索参考样本',model:'准备模型',scoring:'正在评分',exporting:'整理结果'}[job.phase] || '准备评分';
}
function update(job){
  const previous=state.job;
  state.job=job;
  if(state.follow && running() && job.current?.length)state.page=Math.floor(job.current[0]/state.size);
  if(previous?.status!=='complete' && job.status==='complete'){state.page=0;state.follow=false;}
  $('upload-area').hidden=true;$('workspace').hidden=false;
  $('file-name').textContent=job.filename;
  $('file-count').textContent=job.mode==='tasks' && !job.prepared ? `${job.input_count} 项任务` : `${job.total} 条 RNA`;
  $('start-button').hidden=job.status!=='ready';
  $('start-button').disabled=!state.ready;
  $('cancel-button').hidden=!running();
  $('cancel-button').disabled=job.cancel_requested===true;
  $('replace-file').disabled=running();
  $('progress-region').hidden=job.status==='ready';
  $('phase-label').textContent=phaseLabel(job);
  $('progress-count').textContent=`${job.done || 0} / ${job.total || 0}`;
  $('elapsed-time').textContent=formatTime(job.elapsed || 0);
  const progress=job.total ? Math.min(100,(job.done || 0)/job.total*100) : 0;
  $('progress-bar').style.width=`${progress}%`;
  $('progress-track').setAttribute('aria-valuenow',String(Math.round(progress)));
  $('progress-track').classList.toggle('busy',running() && job.phase!=='scoring' && job.phase!=='exporting');
  $('live-line').hidden=!running();
  const current=(job.current || []).map(i=>job.rows[i]?.name).filter(Boolean);
  $('live-label').textContent=current.length ? `正在处理 ${current.slice(0,3).join('、')}${current.length>3 ? ` 等 ${current.length} 条` : ''}` : phaseLabel(job);
  if(job.status==='failed') error(job.error || '本次评分未完成。');
  renderTable();
  const complete=job.status==='complete';
  $('results').hidden=!complete;
  $('main-title').textContent=complete?'评分结果':'RNA 评分';
  $('example-link').hidden=complete;$('new-task').hidden=!complete;$('download-results').hidden=!complete;
  $('workspace').classList.toggle('complete-details',complete);
  if(complete){renderResults();if(previous?.id!==job.id || previous?.status!=='complete')revealResults();}
  $('footer-count').textContent=job.status==='complete' ? `${job.total} 条 RNA · HeLa · prism` : 'CSV → prism → 结果';
}
function displayRows(){
  const rows=state.job?.rows || [];
  return state.job?.status==='complete' ? [...rows].sort((a,b)=>(b.score??-Infinity)-(a.score??-Infinity) || a.index-b.index) : rows;
}
function renderTable(){
  const all=displayRows(), pageCount=Math.max(1,Math.ceil(all.length/state.size));
  state.page=Math.max(0,Math.min(state.page,pageCount-1));
  const rows=all.slice(state.page*state.size,(state.page+1)*state.size);
  const fragment=document.createDocumentFragment();
  rows.forEach(row=>{
    const tr=document.createElement('tr');tr.dataset.rowIndex=String(row.index);
    const active=state.job.current?.includes(row.index) && running();
    const done=Number.isFinite(row.score);
    tr.className=active?'row-active':done?'row-done':'';
    if(row.index===state.selected)tr.classList.add('row-selected');
    const values=[row.name,row.spacer || row.editseq || '—',row.pbs_length || '—',row.rtt_length || '—'];
    values.forEach((value,i)=>{const td=document.createElement('td');td.textContent=String(value);if(i===1){td.className='sequence';td.title=String(value);}tr.append(td);});
    const status=document.createElement('td'), pill=document.createElement('span');
    pill.className=`status-pill ${done?'done':active?'active':'pending'}`;
    if(done){const icon=svgElement('svg',{viewBox:'0 0 24 24','aria-hidden':'true'});icon.append(svgElement('path',{d:'m5 12 4 4L19 6'}));pill.append(icon);}
    pill.append(document.createTextNode(done?'已完成':active?'处理中':state.job.status==='cancelled'?'已停止':'待处理'));
    status.append(pill);tr.append(status);
    const score=document.createElement('td');score.className='number score';score.textContent=formatScore(row.score);tr.append(score);
    fragment.append(tr);
  });
  $('rows').replaceChildren(fragment);
  $('table-summary').textContent=all.length ? `显示 ${state.page*state.size+1}–${Math.min((state.page+1)*state.size,all.length)} / ${all.length}` : '等待候选生成';
  $('page-label').textContent=`${state.page+1} / ${pageCount}`;
  $('previous-page').disabled=state.page===0;$('next-page').disabled=state.page>=pageCount-1;
}
function renderResults(){
  const job=state.job, rows=displayRows().filter(x=>Number.isFinite(x.score));
  if(!rows.length)return;
  $('metric-count').textContent=String(rows.length);
  $('metric-mean').textContent=formatScore(rows.reduce((s,x)=>s+x.score,0)/rows.length);
  $('metric-best').textContent=formatScore(rows[0].score);
  $('metric-time').textContent=formatTime(job.elapsed||0);
  $('download-results').href=`/api/jobs/${job.id}/download`;
  renderRanking(rows.slice(0,10));renderDistribution(rows);
}
function niceUpper(value){const v=Math.max(value,.001),unit=10**Math.floor(Math.log10(v));return ([1,1.2,1.5,2,3,4,5,6,8,10].find(n=>n*unit>=v-1e-12)||10)*unit;}
function axisPercent(value){return `${Number((value*100).toFixed(1))}%`;}
function renderRanking(rows){
  const width=600,height=330,left=105,right=58,top=9,bottom=28,span=width-left-right;
  const maximum=niceUpper(Math.max(...rows.map(x=>x.score)));
  const minimum=Math.min(...rows.map(x=>x.score))<0 ? -niceUpper(-Math.min(...rows.map(x=>x.score))) : 0;
  const x=value=>left+(value-minimum)/(maximum-minimum)*span;
  const svg=svgElement('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'预测编辑效率前十名条形图'});
  const rowHeight=(height-top-bottom)/Math.max(10,rows.length);
  for(let i=0;i<=4;i++){
    const v=minimum+(maximum-minimum)*i/4,px=x(v);
    svg.append(svgElement('line',{x1:px,y1:0,x2:px,y2:height-bottom,class:'axis'}));
    svg.append(svgElement('text',{x:px,y:height-5,'text-anchor':'middle'},axisPercent(v)));
  }
  rows.forEach((row,i)=>{
    const y=top+i*rowHeight,zero=x(0),end=x(row.score);
    const rect=svgElement('rect',{x:Math.min(zero,end),y,width:Math.max(1,Math.abs(end-zero)),height:17,rx:4,class:`bar ${i===0?'top-bar':''}`,tabindex:0,role:'button','aria-label':`${row.name}，预测编辑效率 ${formatScore(row.score)}`});
    rect.append(svgElement('title',{},`${row.name} · ${formatScore(row.score)}`));
    const select=()=>{state.selected=row.index;state.page=Math.floor(displayRows().findIndex(r=>r.index===row.index)/state.size);renderTable();$('workspace').scrollIntoView({behavior:'smooth',block:'start'});};
    rect.addEventListener('click',select);rect.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}});
    svg.append(svgElement('text',{x:left-13,y:y+13,'text-anchor':'end'},row.name.length>12?`${row.name.slice(0,11)}…`:row.name));
    svg.append(rect);
    svg.append(svgElement('text',{x:Math.max(zero,end)+9,y:y+13,class:'score-label'},formatScore(row.score)));
  });
  $('ranking-chart').replaceChildren(svg);
}
function renderDistribution(rows){
  const width=580,height=330,left=39,right=17,top=20,bottom=37,w=width-left-right,h=height-top-bottom;
  const low=Math.min(...rows.map(x=>x.score))<0 ? -niceUpper(-Math.min(...rows.map(x=>x.score))) : 0;
  const high=niceUpper(Math.max(...rows.map(x=>x.score)));
  const bins=Array.from({length:10},()=>0);
  rows.forEach(row=>{bins[Math.min(9,Math.max(0,Math.floor((row.score-low)/(high-low)*10)))]++;});
  const max=Math.max(1,...bins),scale=Math.max(2,Math.ceil(max/4)*4);
  const svg=svgElement('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'预测编辑效率分布直方图'});
  for(let i=0;i<=4;i++){
    const count=scale*i/4,y=top+h-h*i/4;
    svg.append(svgElement('line',{x1:left,y1:y,x2:width-right,y2:y,class:'axis'}));
    svg.append(svgElement('text',{x:left-12,y:y+5,'text-anchor':'end'},String(count)));
  }
  bins.forEach((count,i)=>{
    const bw=w/10,bh=count/scale*h;
    const rect=svgElement('rect',{x:left+i*bw+4,y:top+h-bh,width:bw-8,height:bh,rx:4,class:'bin'});
    rect.append(svgElement('title',{},`${Math.round((low+i*(high-low)/10)*100)}–${Math.round((low+(i+1)*(high-low)/10)*100)}%：${count} 条 RNA`));
    svg.append(rect);
    if(count)svg.append(svgElement('text',{x:left+(i+.5)*bw,y:top+h-bh-9,'text-anchor':'middle',class:'score-label'},String(count)));
  });
  for(let i=0;i<=4;i++)svg.append(svgElement('text',{x:left+w*i/4,y:height-9,'text-anchor':'middle'},axisPercent(low+(high-low)*i/4)));
  $('distribution-chart').replaceChildren(svg);
}
async function upload(file){
  if(running())return;
  error();
  if(!file || !file.name.toLowerCase().endsWith('.csv'))return error('请选择 CSV 文件。');
  if(file.size>10*1024*1024)return error('CSV 文件需小于 10 MB。');
  $('choose-file').disabled=true;$('replace-file').disabled=true;
  try{
    const job=await request(`/api/uploads?filename=${encodeURIComponent(file.name)}`,{method:'POST',headers:{'Content-Type':'text/csv'},body:file});
    stopPolling();state.page=0;state.follow=true;state.selected=null;update(job);
    localStorage.setItem('primetab-job',job.id);
  }catch(e){error(e.message);}finally{$('choose-file').disabled=false;$('replace-file').disabled=running();$('file-input').value='';}
}
function resetTask(e){
  e?.preventDefault();if(running())return;stopPolling();state.job=null;state.page=0;state.follow=true;
  localStorage.removeItem('primetab-job');$('workspace').hidden=true;$('results').hidden=true;$('upload-area').hidden=false;
  $('main-title').textContent='RNA 评分';$('example-link').hidden=false;$('new-task').hidden=true;$('download-results').hidden=true;
  $('footer-count').textContent='CSV → prism → 结果';error();window.scrollTo({top:0,behavior:'smooth'});
}
document.querySelector('.brand').onclick=resetTask;$('new-task').onclick=resetTask;
function revealResults(){
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.scrollTo({top:0,behavior:reduced?'instant':'smooth'});
  if(reduced)return;
  const ease='cubic-bezier(.16,1,.3,1)';
  $('results').animate([{opacity:0,transform:'translateY(24px) scale(.985)'},{opacity:1,transform:'translateY(0) scale(1)'}],{duration:850,easing:ease,fill:'both'});
  document.querySelectorAll('.metrics>div').forEach((el,i)=>el.animate([{opacity:0,transform:'translateY(14px)'},{opacity:1,transform:'translateY(0)'}],{duration:650,delay:100+i*65,easing:ease,fill:'both'}));
  document.querySelectorAll('#ranking-chart .bar').forEach((el,i)=>el.animate([{transform:'scaleX(0)'},{transform:'scaleX(1)'}],{duration:900,delay:260+i*38,easing:ease,fill:'both'}));
  document.querySelectorAll('#distribution-chart .bin').forEach((el,i)=>el.animate([{transform:'scaleY(0)'},{transform:'scaleY(1)'}],{duration:950,delay:330+i*42,easing:ease,fill:'both'}));
  document.querySelectorAll('.chart .score-label').forEach((el,i)=>el.animate([{opacity:0},{opacity:1}],{duration:450,delay:600+i*18,easing:ease,fill:'both'}));
}

function stopPolling(){if(state.polling)clearTimeout(state.polling);state.polling=null;}
async function poll(){
  if(!state.job)return;
  try{const job=await request(`/api/jobs/${state.job.id}`);error();update(job);if(running())state.polling=setTimeout(poll,600);}
  catch(e){error('连接暂时中断，正在重新连接…');state.polling=setTimeout(poll,2000);}
}
$('choose-file').onclick=()=>{$('file-input').click();};
$('replace-file').onclick=()=>{$('file-input').click();};
$('file-input').onchange=e=>upload(e.target.files[0]);
['dragenter','dragover'].forEach(event=>$('dropzone').addEventListener(event,e=>{e.preventDefault();$('dropzone').classList.add('drag-over');}));
['dragleave','drop'].forEach(event=>$('dropzone').addEventListener(event,e=>{e.preventDefault();$('dropzone').classList.remove('drag-over');}));
$('dropzone').addEventListener('drop',e=>upload(e.dataTransfer.files[0]));
$('start-button').onclick=async()=>{
  if(!state.job||running())return;error();$('start-button').disabled=true;
  try{update(await request(`/api/jobs/${state.job.id}/start`,{method:'POST'}));poll();}
  catch(e){error(e.message);$('start-button').disabled=false;}
};
$('cancel-button').onclick=async()=>{if(!state.job)return;try{update(await request(`/api/jobs/${state.job.id}/cancel`,{method:'POST'}));}catch(e){error(e.message);}};
$('previous-page').onclick=()=>{state.page--;state.follow=false;renderTable();};
$('next-page').onclick=()=>{state.page++;state.follow=false;renderTable();};
async function init(){
  try{
    const health=await request('/api/health');state.ready=health.ready;
    $('service-state').textContent=health.ready?'就绪':'资源未配置';$('service-state').classList.toggle('ready',health.ready);
    if(!health.ready)error('评分资源尚未配置。可先上传 CSV 查看输入。');
    const previous=localStorage.getItem('primetab-job');
    if(previous){try{update(await request(`/api/jobs/${previous}`));if(running())poll();}catch{localStorage.removeItem('primetab-job');}}
  }catch(e){$('service-state').textContent='未连接';error('无法连接评分服务，请检查服务是否已启动。');}
}
init();
