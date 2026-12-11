let token='', state=null, operations=[], stage='brief', pending=null;
const $=id=>document.getElementById(id);
const stageNotes={brief:'从指定本地导出或快照取得意见，保留原话、作者与时间。候选要求需要人确认。',research:'沿用核真录问题、来源、口径和编码方法；真实资料始终在这个私人项目内。',manuscript:'正文、来源、限定语和双语对应分别核对。结构检查不证明事实正确。',charts:'使用核真录标准和成熟样图。Illustrator MCP 需现场发现；现有脚本桥接可用但不冒充 MCP 已连接。',cover:'先定构图与标题，再用 Photoshop 保留原生文字和图层；分别检查横版、方版和手机缩略图。',layout:'本地秀米编辑器可直接打开；原生在线模板由 AI 或人在已登录的秀米界面编辑并重开核验。',sync:'这一阶段是已登录平台上的操作与复核，不伪造一键同步 API。',delivery:'确认当前版本与全部证据。群发属于另一项明确操作，本工作台没有群发按钮。'};
async function api(path,body){const response=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Token':token},body:JSON.stringify(body)}:{});const data=await response.json();if(!response.ok)throw Error(data.error||response.status);return data;}
function show(value,message='结果已更新'){ $('result').textContent=JSON.stringify(value,null,2);$('message').textContent=message;}
function fail(error){$('message').textContent=error.message;$('run').hidden=true;}
async function refresh(){const data=await api('/api/state');token=data.token;state=data.state;operations=data.operations;$('title').textContent=state.project.title;render();}
function render(){
 $('stages').replaceChildren();for(const s of state.stages){const b=document.createElement('button');b.className=s.id===stage?'selected':'';b.textContent=s.label+' · '+({pending:'待处理',stale:'需复核',recorded:'已记录'}[s.status]);b.onclick=()=>{stage=s.id;pending=null;$('run').hidden=true;render();};$('stages').append(b);}
 $('stageTitle').textContent=state.stages.find(s=>s.id===stage).label;$('stageNote').textContent=stageNotes[stage];$('platform').hidden=stage!=='sync';$('actions').replaceChildren();
 for(const op of operations.filter(o=>o.stage===stage)){const box=document.createElement('form');box.className='action';const h=document.createElement('h3');h.textContent=op.label;box.append(h);for(const f of op.fields){const label=document.createElement('label');label.textContent=f.label;const input=document.createElement('input');input.name=f.id;label.append(input);box.append(label);}const button=document.createElement('button');button.textContent='查看执行计划';box.append(button);box.onsubmit=async e=>{e.preventDefault();try{pending=await api('/api/plan',{operation:op.id,fields:Object.fromEntries(new FormData(box))});show(pending,'请核对输入、输出和命令。确认后才会执行。');$('run').hidden=false;}catch(err){fail(err);}};$('actions').append(box);}
 $('files').replaceChildren();for(const f of state.files){const b=document.createElement('button');b.textContent=f.path+' · '+f.bytes+' B';b.onclick=async()=>{try{const v=await api('/api/file?path='+encodeURIComponent(f.path));$('preview').textContent=v.text;}catch(err){fail(err);}};$('files').append(b);}
}
$('refresh').onclick=()=>refresh().catch(fail);$('doctor').onclick=()=>api('/api/doctor').then(d=>show(d,'组件文件校验；未连接 Adobe 或平台账号。')).catch(fail);
$('run').onclick=async()=>{if(!pending)return;$('run').disabled=true;try{const result=await api('/api/run',{id:pending.id,plan_digest:pending.plan_digest,confirmed:true});show(result,'请根据日志检查输出；进程成功不等于最终验收。');pending=null;$('run').hidden=true;await refresh();}catch(err){fail(err);}finally{$('run').disabled=false;}};
$('importForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{show(await api('/api/import',{source:f.get('source'),destination:'inputs/'+f.get('filename')}));await refresh();}catch(err){fail(err);}};
$('reviewForm').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{show(await api('/api/review',{stage,note:f.get('note'),evidence:f.get('evidence').split(',').map(s=>s.trim()).filter(Boolean),content_digest:state.content_digest,url:f.get('url')}),'已记录人工复核，未自动认证平台状态。');await refresh();}catch(err){fail(err);}};
$('editor').onclick=async()=>{const tab=window.open('about:blank','_blank');try{const result=await api('/api/editor',{});if(tab)tab.location=result.url;show(result);}catch(err){if(tab)tab.close();fail(err);}};
async function loadIntegrations(){
 const data=await api('/api/integrations');const modes={parent:'总项目',bundled:'随包可调用',external:'需配置本地工具',reference:'资料与作品入口',duplicate:'已由子项目收录'};
 for(const row of data.repositories){const p=document.createElement('p');const a=document.createElement('a');a.href=row.url;a.target='_blank';a.rel='noreferrer';a.textContent=row.name;p.append(a,document.createTextNode(' · '+modes[row.mode]+' · '+row.role));$('integrations').append(p);}
}
refresh().then(loadIntegrations).catch(fail);
