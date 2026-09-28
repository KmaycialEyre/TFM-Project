const $=id=>document.getElementById(id);
const state={job:null,page:0,size:6,ready:false,polling:null,selected:null,submitting:false,reelKey:'',reelStart:0,reelFocus:null,resultId:null,transition:null,settling:false};
const svgNS='http://www.w3.org/2000/svg';
const ease='cubic-bezier(.22,1,.36,1)';
const reduced=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const running=()=>['queued','preparing','running'].includes(state.job?.status);
const formatScore=x=>Number.isFinite(x)?`${(x*100).toFixed(1)}%`:'—';
const formatTime=s=>s<60?`${s.toFixed(1)} s`:`${Math.floor(s/60)}m ${Math.round(s%60)}s`;
const elapsed=job=>(job.elapsed||0)+(job.operation==='score'?(job.generation_elapsed||0):0);
function motion(element,frames,options={}){
  if(reduced())return Promise.resolve();
  return element.animate(frames,{duration:700,easing:ease,...options}).finished.catch(()=>{});
}
function error(message=''){
  const changed=$('error').textContent!==message;
  $('error').textContent=message;$('error').hidden=!message;
  if(message&&changed)$('error').scrollIntoView({behavior:reduced()?'instant':'smooth',block:'nearest'});
}
async function request(url,options={}){
  const response=await fetch(url,options),data=await response.json();
  if(!response.ok)throw new Error(data.error||'请求失败，请重试。');
  return data;
}
function svgElement(tag,attrs={},text){
  const el=document.createElementNS(svgNS,tag);Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,String(v)));
  if(text!==undefined)el.textContent=text;return el;
}
function displayLengths(value){const a=String(value).split(';').map(Number);return a.length>2&&a.every((n,i)=>!i||n===a[i-1]+1)?`${a[0]}-${a.at(-1)}`:String(value).replaceAll(';',', ');}
function sizeScoringBackdrop(){
  const layer=$('scoring-backdrop'),columns=Math.ceil(innerWidth/52),size=innerWidth/columns,rows=Math.ceil(innerHeight/size);
  layer.style.gridTemplateColumns=`repeat(${columns},1fr)`;layer.style.gridAutoRows=`${size}px`;
  const key=`${columns}:${rows}`;if(layer.dataset.grid===key)return;layer.dataset.grid=key;
  const fragment=document.createDocumentFragment();
  for(let i=0;i<columns*rows;i++){
    const cell=document.createElement('span');
    cell.style.setProperty('--pulse-duration',`${7+Math.random()*7}s`);
    cell.style.setProperty('--pulse-delay',`${-Math.random()*20}s`);
    cell.style.setProperty('--pulse-opacity',`${.22+Math.random()*.34}`);
    fragment.append(cell);
  }
  layer.replaceChildren(fragment);
}
function scoringBackdrop(active){
  if(active&&!reduced())sizeScoringBackdrop();
  document.body.classList.toggle('is-scoring',active);
}
function phaseLabel(job){
  if(job.status==='complete')return '设计完成';
  if(job.status==='generated')return '候选已生成';
  if(job.status==='cancelled')return '已停止';
  if(job.status==='failed')return '设计未完成';
  if(job.operation==='generate')return '正在生成候选序列';
  return job.phase==='exporting'?'正在整理结果':'正在预测编辑效率';
}
function circleGeometry(){
  const surface=$('morph-surface').getBoundingClientRect(),button=$('generate-button').getBoundingClientRect();
  const x=button.left-surface.left+button.width/2,y=button.top-surface.top+button.height/2;
  const r=button.width/2;
  return {small:`inset(${y-r}px ${surface.width-x-r}px ${surface.height-y-r}px ${x-r}px round ${r}px)`,full:'inset(0px 0px 0px 0px round 28px)'};
}
function showLive(animate=false){
  const before=$('experience').getBoundingClientRect(),g=circleGeometry();
  $('blue-surface').hidden=false;$('blue-surface').removeAttribute('aria-hidden');$('results').hidden=true;$('live-content').hidden=false;
  $('composer-content').inert=true;$('composer-content').setAttribute('aria-hidden','true');
  $('workspace').hidden=true;$('new-task').hidden=true;$('download-results').hidden=true;
  $('main-title').textContent='正在设计';document.body.dataset.view='running';
  $('parameter-panel').open=false;$('result-charts').hidden=true;
  if(animate){
    const after=$('experience').getBoundingClientRect();
    motion($('experience'),[{transform:`translateY(${before.top-after.top}px)`},{transform:'translateY(0)'}],{duration:850});
    state.transition=motion($('blue-surface'),[
      {clipPath:g.small,background:'#222326'},
      {clipPath:g.full,background:'#246ee9'}
    ],{duration:850}).then(()=>{state.transition=null;});
  }
}
async function returnToComposer(){
  scoringBackdrop(false);$('result-charts').hidden=true;
  $('blue-surface').setAttribute('aria-hidden','true');
  const before=$('experience').getBoundingClientRect();
  document.body.dataset.view='compose';$('workspace').hidden=true;$('main-title').textContent='pegRNA 序列设计';
  $('new-task').hidden=true;$('download-results').hidden=true;
  $('composer-content').inert=false;$('composer-content').removeAttribute('aria-hidden');
  const after=$('experience').getBoundingClientRect(),g=circleGeometry();
  motion($('experience'),[{transform:`translateY(${before.top-after.top}px)`},{transform:'translateY(0)'}],{duration:680});
  await motion($('blue-surface'),[{clipPath:g.full,background:'#246ee9'},{clipPath:g.small,background:'#222326'}],{duration:650});
  $('blue-surface').hidden=true;$('results').hidden=true;
}
function update(job,animate=true){
  const previous=state.job;state.job=job;
  if($('blue-surface').hidden)showLive(false);
  const complete=job.status==='complete',busy=running();
  scoringBackdrop(busy&&job.operation==='score');
  $('phase-label').textContent=phaseLabel(job);
  $('cancel-button').hidden=!busy;$('cancel-button').disabled=job.cancel_requested===true;
  $('progress-count').textContent=job.prepared?`${job.done||0} / ${job.total} 已评分`:(busy?'正在查找可用序列':'未生成候选');
  $('elapsed-time').textContent=formatTime(elapsed(job));
  const progress=job.total?Math.min(100,(job.done||0)/job.total*100):0;
  $('progress-bar').style.width=`${progress}%`;$('progress-track').setAttribute('aria-valuenow',String(Math.round(progress)));
  $('progress-track').classList.toggle('busy',busy&&!(job.done>0));
  $('live-content').classList.toggle('is-paused',!busy);
  $('generation-placeholder').hidden=Boolean(job.rows?.length)||!busy;
  $('sequence-reel').hidden=!job.rows?.length;
  renderReel(job);
  $('fallback-actions').hidden=job.status!=='generated';$('score-unavailable').hidden=state.ready;
  $('start-button').disabled=!state.ready;
  $('download-candidates').hidden=!job.prepared;$('download-candidates').href=`/api/jobs/${job.id}/candidates`;
  $('design-summary').textContent=job.design?`PBS ${displayLengths(job.design.pbs_lengths)} · RTT ${displayLengths(job.design.rt_overhang_lengths)}`:'';
  if(job.status==='failed')error(job.error||'本次设计未完成，请重试。');
  if(complete){
    state.page=previous?.status==='complete'?state.page:0;
    const fresh=state.resultId!==job.id;state.resultId=job.id;
    if(animate&&fresh){state.settling=true;settleToResult().catch(()=>revealResults(false)).finally(()=>{state.settling=false;});}else revealResults(false);
  }else if(!busy){
    document.body.dataset.view='stopped';$('main-title').textContent=phaseLabel(job);
    $('new-task').hidden=false;$('workspace').hidden=false;$('result-charts').hidden=true;renderTable();
  }
}
function renderReel(job){
  const all=job.rows||[];if(!all.length)return;
  const completed=all.filter(row=>Number.isFinite(row.score));
  const focus=job.status==='complete'?completed.reduce((best,row)=>row.score>(best?.score??-Infinity)?row:best,null)?.index:completed.at(-1)?.index??job.current?.[0]??all[0].index;
  const position=Math.max(0,all.findIndex(row=>row.index===focus)),start=Math.max(0,position-4);
  const rows=all.slice(start,start+9),key=`${job.id}:${rows.map(r=>r.index).join(',')}`;
  const track=$('reel-track'),reel=$('sequence-reel'),changed=state.reelFocus!==focus||key!==state.reelKey;
  const transform=getComputedStyle(track).transform;
  const current=transform==='none'?0:new DOMMatrixReadOnly(transform).m42,previousStart=state.reelStart,hadRows=track.childElementCount>0&&Boolean(state.reelKey);
  if(key!==state.reelKey){
    const fragment=document.createDocumentFragment();
    rows.forEach(row=>{
      const el=document.createElement('div');el.className='reel-row';el.dataset.index=row.index;
      const name=document.createElement('span');name.className='reel-id';name.textContent=row.name;
      const seq=document.createElement('code');seq.textContent=row.spacer;
      const score=document.createElement('span');score.className='reel-score';el.append(name,seq,score);fragment.append(el);
    });
    track.replaceChildren(fragment);
  }
  const map=new Map(rows.map(r=>[String(r.index),r]));
  track.querySelectorAll('.reel-row').forEach(el=>{
    const row=map.get(el.dataset.index),score=el.querySelector('.reel-score');
    el.classList.toggle('is-current',row.index===focus);
    const text=Number.isFinite(row.score)?formatScore(row.score):'';
    if(text!==score.textContent){score.textContent=text;if(text)motion(score,[{opacity:.3,transform:'scale(.92)'},{opacity:1,transform:'scale(1)'}],{duration:420});}
  });
  if(changed){
    const height=track.firstElementChild.offsetHeight,target=reel.clientHeight/2-(position-start+.5)*height;
    const offset=current+(start-previousStart)*height;
    const from=hadRows?target+Math.max(-height*3,Math.min(height*3,offset-target)):target;
    track.getAnimations().forEach(a=>a.cancel());track.style.transform=`translateY(${job.status==='complete'?from:target}px)`;
    if(hadRows&&job.status!=='complete')motion(track,[{transform:`translateY(${from}px)`},{transform:`translateY(${target}px)`}],{duration:680});
  }
  state.reelKey=key;state.reelStart=start;state.reelFocus=focus;
}
function displayRows(){const rows=state.job?.rows||[];return state.job?.status==='complete'?[...rows].sort((a,b)=>(b.score??-Infinity)-(a.score??-Infinity)||a.index-b.index):rows;}
function renderTable(){
  const all=displayRows(),pageCount=Math.max(1,Math.ceil(all.length/state.size));state.page=Math.max(0,Math.min(state.page,pageCount-1));
  const fragment=document.createDocumentFragment();
  all.slice(state.page*state.size,(state.page+1)*state.size).forEach(row=>{
    const item=document.createElement('div');item.className='sequence-row';item.dataset.rowIndex=row.index;if(row.index===state.selected)item.classList.add('row-selected');
    const name=document.createElement('span');name.className='row-name';name.textContent=row.name;
    const sequence=document.createElement('code');sequence.textContent=row.spacer;sequence.title=`PBS ${row.pbs_length} nt · RTT ${row.rtt_length} nt`;
    const score=document.createElement('span');score.className=`row-score${Number.isFinite(row.score)?'':' empty'}`;score.textContent=formatScore(row.score);
    item.append(name,sequence,score);fragment.append(item);
  });
  $('sequence-stream').replaceChildren(fragment);$('table-bottom').hidden=!all.length;
  $('table-summary').textContent=`${state.page*state.size+1}–${Math.min((state.page+1)*state.size,all.length)} / ${all.length}`;
  $('page-label').textContent=`${state.page+1} / ${pageCount}`;
  $('previous-page').disabled=state.page===0;$('next-page').disabled=state.page>=pageCount-1;
}
async function settleToResult(){
  const best=displayRows().find(r=>Number.isFinite(r.score));
  const track=$('reel-track'),reel=$('sequence-reel');
  if(!best||reel.hidden||reduced()){revealResults(false);return;}
  const center=reel.getBoundingClientRect().top+reel.clientHeight/2;
  const matches=[...track.children].filter(el=>Number(el.dataset.index)===best.index);
  const chosen=matches.find(el=>el.getBoundingClientRect().top+el.clientHeight/2>=center)||matches.at(-1);
  if(!chosen){revealResults(true);return;}
  const transform=getComputedStyle(track).transform;
  const current=transform==='none'?0:new DOMMatrixReadOnly(transform).m42;
  const delta=center-(chosen.getBoundingClientRect().top+chosen.clientHeight/2);
  track.style.animation='none';track.style.transform=`translateY(${current}px)`;
  [...track.children].filter(el=>el!==chosen).forEach(el=>motion(el,[{opacity:1},{opacity:0}],{duration:500,fill:'forwards'}));
  await motion(track,[{transform:`translateY(${current}px)`},{transform:`translateY(${current+delta}px)`}],{duration:720,fill:'forwards'});
  const source={surface:$('morph-surface').getBoundingClientRect(),sequence:chosen.querySelector('code').getBoundingClientRect(),name:chosen.querySelector('.reel-id').getBoundingClientRect()};
  revealResults(true,source);
}
function revealResults(animate,source=null){
  const before=$('experience').getBoundingClientRect(),rows=displayRows().filter(r=>Number.isFinite(r.score));if(!rows.length)return;
  $('metric-best').textContent=formatScore(rows[0].score);$('metric-mean').textContent=formatScore(rows.reduce((sum,r)=>sum+r.score,0)/rows.length);$('metric-count').textContent=rows.length;
  $('best-name').textContent=rows[0].name;$('best-sequence').textContent=rows[0].spacer;
  $('download-results').href=`/api/jobs/${state.job.id}/download`;$('download-results').hidden=false;$('new-task').hidden=false;
  $('main-title').textContent='你的设计结果';document.body.dataset.view='result';
  $('live-content').hidden=true;$('results').hidden=false;$('workspace').hidden=false;$('result-charts').hidden=false;
  scoringBackdrop(false);renderRanking(rows.slice(0,10));renderDistribution(rows);
  renderTable();
  if(animate){
    const after=$('experience').getBoundingClientRect();
    motion($('experience'),[{transform:`translateY(${before.top-after.top}px)`},{transform:'translateY(0)'}],{duration:1050});
    const destination=$('morph-surface').getBoundingClientRect();
    for(const [id,key] of [['best-sequence','sequence'],['best-name','name']]){
      const element=$(id),box=element.getBoundingClientRect();
      const dx=source?(source[key].left-source.surface.left)-(box.left-destination.left):0;
      const dy=source?(source[key].top-source.surface.top)-(box.top-destination.top):-60;
      const scale=source&&box.width?source[key].width/box.width:1;
      motion(element,[{transform:`translate(${dx}px,${dy}px) scale(${scale})`,transformOrigin:'left center'},{transform:'translate(0,0) scale(1)',transformOrigin:'left center'}],{duration:1050});
    }
    motion($('hero-sequence'),[{borderColor:'transparent'},{borderColor:'#ffffff28'}],{duration:850,delay:220,fill:'backwards'});
    motion(document.querySelector('.hero-top'),[{clipPath:'inset(0 0 100% 0)',transform:'translateY(25px)'},{clipPath:'inset(0 0 0% 0)',transform:'translateY(0)'}],{duration:850,delay:220,fill:'backwards'});
    motion($('workspace'),[{clipPath:'inset(0 0 100% 0)',transform:'translateY(-22px)'},{clipPath:'inset(0 0 0% 0)',transform:'translateY(0)'}],{duration:1100,delay:200,fill:'backwards'});
    motion($('result-charts'),[{opacity:0,transform:'translateY(-16px)'},{opacity:1,transform:'translateY(0)'}],{duration:900,delay:250,fill:'backwards'});
    $('sequence-stream').querySelectorAll('.sequence-row').forEach((el,i)=>motion(el,[{transform:`translateY(${-20-i*9}px)`},{transform:'translateY(0)'}],{duration:850,delay:280+i*45,fill:'backwards'}));
  }
}
function niceUpper(value){const v=Math.max(value,.001),unit=10**Math.floor(Math.log10(v));return ([1,1.2,1.5,2,3,4,5,6,8,10].find(n=>n*unit>=v-1e-12)||10)*unit;}
function axisPercent(value){return `${Number((value*100).toFixed(1))}%`;}
function renderRanking(rows){
  const width=600,height=330,left=105,right=58,top=9,bottom=28,span=width-left-right;
  const maximum=niceUpper(Math.max(...rows.map(x=>x.score)));
  const minimum=Math.min(...rows.map(x=>x.score))<0 ? -niceUpper(-Math.min(...rows.map(x=>x.score))) : 0;
  const x=value=>left+(value-minimum)/(maximum-minimum)*span;
  const svg=svgElement('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':'预测编辑效率前十名条形图'});
  const rowHeight=Math.min(42,(height-top-bottom)/rows.length);
  for(let i=0;i<=4;i++){
    const v=minimum+(maximum-minimum)*i/4,px=x(v);
    svg.append(svgElement('line',{x1:px,y1:0,x2:px,y2:height-bottom,class:'axis'}));
    svg.append(svgElement('text',{x:px,y:height-5,'text-anchor':'middle'},axisPercent(v)));
  }
  rows.forEach((row,i)=>{
    const y=top+i*rowHeight,zero=x(0),end=x(row.score);
    const rect=svgElement('rect',{x:Math.min(zero,end),y,width:Math.max(1,Math.abs(end-zero)),height:20,rx:2,class:`bar ${i===0?'top-bar':''}`,tabindex:0,role:'button','aria-label':`${row.name}，预测编辑效率 ${formatScore(row.score)}`});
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
    const rect=svgElement('rect',{x:left+i*bw+4,y:top+h-bh,width:bw-8,height:bh,rx:2,class:'bin'});
    rect.append(svgElement('title',{},`${Math.round((low+i*(high-low)/10)*100)}–${Math.round((low+(i+1)*(high-low)/10)*100)}%：${count} 条 RNA`));
    svg.append(rect);
    if(count)svg.append(svgElement('text',{x:left+(i+.5)*bw,y:top+h-bh-9,'text-anchor':'middle',class:'score-label'},String(count)));
  });
  for(let i=0;i<=4;i++)svg.append(svgElement('text',{x:left+w*i/4,y:height-9,'text-anchor':'middle'},axisPercent(low+(high-low)*i/4)));
  $('distribution-chart').replaceChildren(svg);
}
function updateSequenceCount(){
  const sequence=$('editseq').value.replace(/\s/g,'').toUpperCase();
  const reference=sequence.replace(/\(([^()]*)\)/g,(_,edit)=>edit.includes('/')?edit.split('/')[0].replace(/-/g,''):edit.startsWith('+')?'':edit.replace(/^-/,''));
  const count=(reference.match(/[ACGT]/g)||[]).length;
  $('sequence-count').textContent=`${count} nt`;$('sequence-count').title='编辑前的序列长度';$('sequence-count').hidden=!count;
  $('generate-button').disabled=!sequence||state.submitting;
}
function fillDesign(design){
  $('design-form').reset();$('parameter-panel').open=false;
  document.querySelector('.format-help').open=false;
  if(design)Object.entries(design).forEach(([key,value])=>{const field=$('design-form').elements.namedItem(key);if(field)field.value=['pbs_lengths','rt_overhang_lengths'].includes(key)?displayLengths(value):value;});
  updateSequenceCount();
}
async function generateCandidates(event){
  event.preventDefault();if(running()||state.submitting||state.settling)return;
  const payload={...Object.fromEntries(new FormData($('design-form'))),auto_score:true};
  error();stopPolling();state.submitting=true;state.job=null;state.resultId=null;state.reelKey='';
  $('design-fields').disabled=true;$('phase-label').textContent='正在检查编辑序列';
  $('progress-count').textContent='';$('elapsed-time').textContent='';$('progress-bar').style.width='0%';$('progress-track').setAttribute('aria-valuenow','0');$('progress-track').classList.add('busy');
  $('generation-placeholder').hidden=false;$('sequence-reel').hidden=true;$('cancel-button').hidden=true;
  showLive(true);
  try{
    const job=await request('/api/designs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    state.page=0;state.selected=null;update(job);localStorage.setItem('primetab-design-job',job.id);poll();
  }catch(e){
    if(state.transition)await state.transition;
    await returnToComposer();error(e.message);
  }finally{state.submitting=false;$('design-fields').disabled=false;updateSequenceCount();}
}
async function resetTask(event,design=null){
  event?.preventDefault();if(running()||state.submitting||state.settling)return;
  stopPolling();state.submitting=true;$('design-fields').disabled=true;state.job=null;state.page=0;state.selected=null;state.resultId=null;state.reelKey='';
  localStorage.removeItem('primetab-design-job');fillDesign(design);error();
  try{if(!$('blue-surface').hidden)await returnToComposer();}
  finally{state.submitting=false;$('design-fields').disabled=false;updateSequenceCount();}
}
function stopPolling(){if(state.polling)clearTimeout(state.polling);state.polling=null;}
async function poll(){
  if(!state.job)return;
  try{const job=await request(`/api/jobs/${state.job.id}`);error();update(job);if(running())state.polling=setTimeout(poll,450);}
  catch(e){error('连接暂时中断，正在重新连接…');state.polling=setTimeout(poll,2000);}
}
$('design-form').onsubmit=generateCandidates;$('editseq').oninput=updateSequenceCount;
$('editseq').onkeydown=event=>{if(event.key==='Enter'&&(event.metaKey||event.ctrlKey)){event.preventDefault();$('design-form').requestSubmit();}};
$('design-form').addEventListener('invalid',event=>{const detail=event.target.closest('details');if(detail)detail.open=true;},true);
$('fill-example').onclick=async()=>{error();$('fill-example').disabled=true;try{fillDesign(await request('/api/design-example'));$('editseq').focus();}catch(e){error(e.message);}finally{$('fill-example').disabled=false;}};
document.querySelector('.brand').onclick=resetTask;$('new-task').onclick=resetTask;
$('edit-design').onclick=event=>resetTask(event,state.job?.design);
$('cancel-button').onclick=async()=>{if(!state.job)return;$('cancel-button').disabled=true;try{update(await request(`/api/jobs/${state.job.id}/cancel`,{method:'POST'}));}catch(e){error(e.message);$('cancel-button').disabled=false;}};
$('start-button').onclick=async()=>{if(!state.job||running())return;error();$('start-button').disabled=true;try{const job=await request(`/api/jobs/${state.job.id}/start`,{method:'POST'});showLive(false);update(job);poll();}catch(e){error(e.message);$('start-button').disabled=false;}};
$('previous-page').onclick=()=>{state.page--;renderTable();};$('next-page').onclick=()=>{state.page++;renderTable();};
window.addEventListener('resize',()=>{if(document.body.classList.contains('is-scoring'))sizeScoringBackdrop();if(state.job&&running())renderReel(state.job);});
$('parameter-panel').querySelector('summary').onclick=async event=>{
  event.preventDefault();const panel=$('parameter-panel'),before=panel.getBoundingClientRect().height,opening=!panel.open;
  if(opening)panel.open=true;
  const after=opening?panel.getBoundingClientRect().height:panel.querySelector('summary').getBoundingClientRect().height;
  await motion(panel,[{height:`${before}px`},{height:`${after}px`}],{duration:420});
  if(!opening)panel.open=false;
};
async function init(){
  try{
    const health=await request('/api/health');state.ready=health.ready;
    const status=health.ready?'评分服务就绪':'评分资源未配置';$('service-state').setAttribute('aria-label',status);$('service-state').title=status;$('service-state').classList.toggle('ready',health.ready);
    $('main-content').hidden=false;
    const previous=localStorage.getItem('primetab-design-job');
    if(previous){try{const job=await request(`/api/jobs/${previous}`);if(!job.design)throw new Error();update(job,false);if(running())poll();}catch{localStorage.removeItem('primetab-design-job');}}
  }catch(e){$('service-state').setAttribute('aria-label','未连接');error('无法连接设计服务，请检查服务是否已启动。');}
  finally{$('main-content').hidden=false;}
}
init();
