import {icon as svg} from './icons.mjs'
import {lang,t} from './i18n.mjs'
const $=s=>document.querySelector(s), shell=$('#shell'),modal=$('#modal'),root=document.documentElement
const esc=x=>String(x??'').replace(/[<>"'&]/g,k=>({'<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;','&':'&amp;'}[k]))
const labels={overview:'home',users:'users',reports:'activity',nodes:'nodes',hosts:'globe',groups:'layers',cores:'cpu',templates:'note',admins:'admin',roles:'shield',keys:'key',sessions:'clock',audit:'book',settings:'gear',notifications:'ring',backups:'db',updates:'transfer',account:'person',api:'book'}
const sections={workspace:['overview','users','reports'],network:['nodes','hosts','groups','cores','templates'],access:['admins','roles','keys','sessions','audit'],system:['notifications','backups','settings','updates','api']}
const brand=`<div class="brand"><img width="34" height="34" src="/assets/mark.svg" alt="">Kavian</div>`
const state=['active','disabled','on_hold','limited','expired']
let me,page,version=0,days=7,number=1,filter='',query='',rows=[],timer,toastTimer,selected=new Set(),busy=false,settings={},cache={}
const has=p=>me?.grants.includes(p)
const can=p=>['account','sessions','api'].includes(p)|| (p==='backups'?me?.owner:has(p))
const visible=()=>Object.values(sections).flat().filter(can)
const theme=()=>root.dataset.theme=localStorage.getItem('k2-theme')==='light'?'light':'dark'
theme()
const btn=(a,ic,k='',cl='',id='')=>`<button type="button" class="${cl||(!k?'square':'')}" data-act="${a}" data-id="${esc(id)}" aria-label="${esc(t(k||a))}" title="${esc(t(k||a))}">${ic?svg(ic,17):''}${k?esc(t(k)):''}</button>`
const opts=(list,val)=>list.map(i=>{
 const [key,text]=Array.isArray(i)?i:[i,t(i)]
 return `<option value="${esc(key)}" ${String(key)===String(val)?'selected':''}>${esc(text)}</option>`
}).join('')
const tools=()=>`<div class="flex">${btn('theme',theme()==='dark'?'sun':'moon')}<select id="lang" aria-label="Language">${opts([['en','English'],['fa','فارسی'],['ru','Русский']],lang)}</select></div>`
const time=s=>s?new Date(s*1000).toLocaleString(lang,{dateStyle:'medium',timeStyle:'short'}):'—'
const num=n=>Number(n).toLocaleString(lang,{maximumFractionDigits:2})
const bytes=v=>{let i=0;while(v>=1024&&i<5){v/=1024;i++}return `<bdi>${num(v)} ${['B','KiB','MiB','GiB','TiB','PiB'][i]}</bdi>`}
const pill=k=>`<span class="pill ${esc(k)}">${esc(t(k))}</span>`
const msg=(d)=>{let x=$('#toast');(modal.open?modal:document.body).append(x);x.textContent=t(d);x.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>x.hidden=true,4200)}
const failure=e=>{if(e.message==='login_required'){modal.close();login();return}msg(t(e.message)===e.message?'failed':e.message)}
async function api(path,method='GET',data){
 let r=await fetch('/api/v1/'+path,{method,headers:{'X-Kavian':'1','Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify(data),cache:'no-store'})
 let obj=await r.json()
 if(!r.ok)throw Error(obj.detail||'failed')
 return obj
}
const post=(path,data)=>api(path,'POST',data)
function login(){
 me=null;selected.clear();version++
 shell.innerHTML=`<div class="login"><div class="toolbar">${tools()}</div><form class="card" id="login">
 ${brand}<h1>${t('welcome')}</h1><p>${t('manage')}</p>
 ${field('name','text','','username','autocomplete="username" required')+field('password','password','','password','autocomplete="current-password" required')+field('code','text','','code','autocomplete="one-time-code" inputmode="numeric" pattern="[0-9]{6}"')}
 <button class="primary">${svg('lock')}${t('login')}</button><small>Kavian Panel 2.0.0 · AmirJRH</small></form></div>`
 $('#login').onsubmit=async e=>{e.preventDefault();const button=e.target.querySelector('button');button.disabled=true
 try{await post('login',Object.fromEntries(new FormData(e.target)));await init()}catch(e){failure(e)}finally{button.disabled=false}}
}
async function init(){
 try{me=await api('me')}catch(e){login();if(e.message!=='login_required')failure(e);return}
 shell.innerHTML=`<div id="shade"></div><aside>${brand}<nav>${Object.entries(sections).map(([k,arr])=>arr.some(can)?`<small>${t(k)}</small>`+arr.filter(can).map(p=>`<a href="#${p}" data-page="${p}">${svg(labels[p],17)}${t(p)}</a>`).join(''):'').join('')}</nav>
 <div class="profile"><a href="#account">${svg(me.owner?'admin':'person',22)}<span>${esc(me.name)}<small>${me.owner?t('owner'):t('account')}</small></span></a>${btn('logout','transfer')}</div></aside>
 <div id="stage"><header><div class="flex">${btn('menu','menu')}<button id="search" data-act="search">${svg('search',16)}<span>${t('search')}</span><kbd>Ctrl K</kbd></button></div>${tools()}</header><main></main><footer><span>Kavian Panel 2.0.0</span><a href="https://github.com/amirjrha/Kavian" target="_blank" rel="noopener noreferrer">AmirJRH · AGPLv3</a></footer></div>`
 $('#shade').onclick=()=>root.classList.remove('drawer')
 navigate()
}
function navigate(){
 if(!me)return
 let id=location.hash.slice(1)
 page=visible().includes(id)||id==='account'?id:visible()[0]||'account'
 number=1;query=filter='';cache={};selected.clear()
 root.classList.remove('drawer');modal.close()
 document.querySelectorAll('nav a').forEach(el=>el.classList.toggle('on',el.dataset.page===page))
 document.title=t(page)+' · '+me.title
 $('main').innerHTML=`<div id="heading"><div><h1>${t(page)}</h1><small id="fresh"></small></div><div class="flex">${btn('refresh','loading')}<span id="actions"></span></div></div><div id="view" class="appear"><span class="loader"></span></div>`
 window.scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'})
 render()
}
function chart(points){
 const max=Math.max(1,...points.flatMap(r=>[r.up,r.down]))
 const X=i=>40+i*615/(points.length-1)
 const Y=y=>157-y/max*130
 const line=(k,col)=>{const path=points.map((r,i)=>(i?'L':'M')+X(i)+','+Y(r[k])).join(' ')
 return `<defs><linearGradient id="${k}" x2="0" y2="1"><stop stop-color="${col}" stop-opacity=".24"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient></defs><path d="${path} L655 158 L40 158 Z" fill="url(#${k})"/><path stroke="${col}" stroke-width="2.4" fill="none" stroke-linejoin="round" d="${path}"/>`}
 const sum=k=>points.reduce((a,r)=>a+r[k],0)
 return `<section class="card chart"><div class="between"><h2>${svg('activity')}${t('traffic')}</h2><select id="days">${opts([1,7,30,90].map(d=>[d,d===1?t('today'):num(d)+' '+t('days')]),days)}</select></div>
 <div class="flex legend"><span>${t('download')} <b>${bytes(sum('down'))}</b></span><span>${t('upload')} <b>${bytes(sum('up'))}</b></span></div>
 <svg class="graph" dir="ltr" role="img" aria-label="${t('traffic')}" viewBox="0 0 680 195">
 ${[0,1,2,3].map(i=>`<path d="M40 ${Y(i*max/3)}H655" stroke="var(--line)" stroke-dasharray="3 4"/>`).join('')}
 ${line('up','#8592a7')+line('down','#f8b946')}
 ${points.map((r,i)=>`<g><rect x="${X(i)-300/points.length}" y="10" width="${610/points.length}" height="150" fill="transparent"><title>${time(r.at)} · ↓ ${num(r.down)} B · ↑ ${num(r.up)} B</title></rect>${i%Math.ceil(points.length/6)===0?`<text x="${X(i)}" y="185" text-anchor="middle" fill="var(--muted)" font-size="12">${new Date(r.at*1000).toLocaleString(lang,days===1?{hour:'2-digit',minute:'2-digit'}:{month:'short',day:'numeric'})}</text>`:''}</g>`).join('')}</svg></section>`
}
const bar=p=>`<div class="bar"><i style="width:${Math.max(0,Math.min(100,p))}%"></i></div>`
const traffic=r=>`<div class="usage">${bytes(r.used)} <small>/ ${r.quota?bytes(r.quota):t('unlimited')}</small>${bar(r.quota?r.used*100/r.quota:0)}</div>`
const human=name=>`<div class="human"><i>${svg('person',16)}</i><bdi>${esc(name)}</bdi></div>`
const table=(cols,data)=>data.length?`<div class="scroll"><table><thead><tr>${cols.map(k=>`<th>${k==='select'?'<input id="select" type="checkbox" aria-label="'+t("all")+'">':t(k)}</th>`).join('')}</tr></thead><tbody>${data.map(row=>`<tr>${row.map(v=>`<td>${v??'—'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`:`<div class="empty">${svg('layers',34)}${t('empty')}</div>`
function home(x,recent){
 let metrics=[['total','users',num(x.users)],['online','pulse',num(x.online)],['activeusers','personOk',num(x.counts.active||0)],['usage','transfer',bytes(x.usage)]]
 const portion=x.users?(x.counts.active||0)*100/x.users:0
 return `<div class="metrics">${metrics.map(([k,ic,v])=>`<section class="card"><small>${svg(ic,17)}${t(k)}</small><strong>${v}</strong></section>`).join('')}</div>
 <div class="charts">${chart(x.series)}<section class="card"><h2>${svg('ring')}${t('distribution')}</h2><div class="donut" style="--pct:${portion}%"><b>${num(Math.round(portion))}%</b></div><div class="statuses">${state.map(k=>`<div><span>${pill(k)}</span>${num(x.counts[k]||0)}</div>`).join('')}</div></section></div>
 <section class="card"><div class="between"><h2>${svg('cpu')}${t('health')}</h2><small>${t('nodes')} ${num(x.online_nodes)} / ${num(x.nodes)}</small></div><div class="resources">${['cpu','memory','disk'].map(k=>`<div><span>${t(k)}</span><b>${num(x[k])}%</b>${bar(x[k])}</div>`).join('')}</div></section>
 ${recent?`<section class="card"><div class="between"><h2>${svg('users')}${t('roster')}</h2><a href="#users">${t('viewall')}</a></div>${table(['username','status','used','expires'],recent.items.map(r=>[human(r.name),pill(r.status),traffic(r),time(r.expires)]))}</section>`:''}`
}
const resource=['nodes','groups','hosts','cores','templates']
const editables=[...resource,'users','admins','roles','keys']
const write=p=>['admins','roles','settings'].includes(p)?me.owner:p==='users'?has('users.write'):has(p)
const fields={
 users:['select','username','status','used','expires','actions'],hosts:['name','address','port','tag','status','actions'],nodes:['name','address','status','cpu','memory','seen','actions'],cores:['name','format','actions'],groups:['name','tags','description','actions'],templates:['name','quota','days','actions'],roles:['name','grants','actions'],admins:['username','role_id','status','actions'],sessions:['username','agent','seen','expires','actions'],keys:['name','scopes','expires','actions'],audit:['at','name','action','subject'],notifications:['at','name','status'],backups:['name','at','size','actions']}
function listRows(total){
 let p=page,control=write(p)
 let cols=fields[p].filter(k=>!(k==='select'&&!control))
 let data=rows.map(r=>{
 let x={...r,...r.data}
 let buttons=control?(p==='keys'?btn('revoke','trash','revoke','',r.id):p==='admins'&&r.owner?'':btn('edit','edit','','',r.id)+btn('delete','trash','','',r.id)):''
 if(p==='users'&&control)buttons=btn('subscription','link','','',x.id)+buttons
 if(p==='nodes'&&control)buttons=btn('enroll','key','','',x.id)+buttons
 if(p==='sessions')buttons=x.current?pill('current'):btn('revoke','ban','revoke','',r.id)
 if(p==='backups')buttons=`<a href="/api/v1/backups/${encodeURIComponent(r.name)}" download>${t('download')}</a> ${btn('restore','transfer','restore','',r.name)}`
 let col={
 select:`<input type="checkbox" data-select="${r.id}" aria-label="${esc(r.name)}" ${selected.has(r.id)?'checked':''}>`,username:human(x.name),
 name:p==='notifications'?esc(x.message.replace('quota:',t('quotaalert')+' ')):esc(x.name),
 status:p==='notifications'?(x.seen?svg('ok'):'●'):pill(p==='users'?x.status:p==='nodes'&&x.enabled?(x.online?'online':'offline'):x.enabled?'active':'disabled'),
 role_id:x.owner?t('owner'):esc(x.role_id),used:p==='users'?traffic(x):'',quota:x.quota?bytes(x.quota):t('unlimited'),expires:time(x.expires),seen:time(x.seen),at:time(x.at),size:bytes(x.size),
 cpu:x.metrics?.cpu!=null?num(x.metrics.cpu)+'%':'—',memory:x.metrics?.ram!=null?num(x.metrics.ram)+'%':'—',actions:`<div class="flex">${buttons}</div>`}
 return cols.map(k=>Object.hasOwn(col,k)?col[k]:Array.isArray(x[k])?esc(x[k].map(t).join(', ')):esc(x[k]))
 })
 const filters=(p==='users'||resource.includes(p))?`<form id="filters"><input aria-label="${t('find')}" name="q" value="${esc(query)}" placeholder="${t('find')}">${p==='users'?`<select id="filter">${opts([['',t('all')],...state],filter)}</select>`:''}<button aria-label="${t('search')}">${svg('search',16)}</button></form>`:''
 return `<section class="card list">${p==='backups'?`<p>${t('backupnote')}</p>`:''}<div class="between">${filters}<span id="bulk">${bulkButton()}</span></div>${table(cols,data)}
 ${total>25?`<div class="pager">${number>1?btn('prev','chevron','prev'):''}<span>${num(number)} / ${num(Math.ceil(total/25))}</span>${number*25<total?btn('next','chevron','next'):''}</div>`:''}</section>`
}
function bulkButton(){return selected.size?btn('bulk','bulk',t('bulk')+' · '+num(selected.size)):''}
async function render(quiet=false){
 const v=++version,p=page
 let html='',actions='',path=(resource.includes(p)?'resources/':'')+p
 try{
 if(p==='overview'){let x=await api('overview?days='+days),r=has('users')?await api('users?size=6'):null;html=home(x,r)}
 else if(p==='reports'){let x=await api('reports?days='+days);html=chart(x.series)+`<section class="card"><h2>${t('leaders')}</h2>${table(['username','used'],x.leaders.map(r=>[human(r.name),traffic(r)]))}</section>`}
 else if(p==='settings'){let x=await api('settings');if(v!==version)return;settings=x;html=`<form id="preferences" class="card form">${['title','base','prefix','ttl','alerts'].map(k=>field(k,k==='ttl'?'number':k==='alerts'?'checkbox':'text',x[k])).join('')}${me.owner?submit():''}</form>`}
 else if(p==='account')html=`<section class="card form"><h2>${human(me.name)}</h2>${btn('password','key','change')}${btn(me.two_factor?'disable':'setup','shield',me.two_factor?'disable':'setup')}${btn('logout','transfer','logout')}</section>`
 else if(p==='updates'){let x=await api(p);html=`<section class="card form"><h2>${t('installed')} · ${esc(x.installed)}</h2><p>${t('latest')} · ${esc(x.version||'—')}</p>${btn('check','loading','check')}<p>${t('updatenote')}</p><code dir="ltr">sudo kavian update</code></section>`}
 else if(p==='api'){let x=await api('openapi.json');html=`<section class="card"><a target="_blank" rel="noopener" href="/api/v1/openapi.json">OpenAPI · JSON</a>${table(['action','subject'],Object.entries(x.paths).flatMap(([k,val])=>Object.keys(val).map(method=>[esc(method.toUpperCase()),`<code dir="ltr">${esc(k)}</code>`])))}</section>`}
 else{
 const x=await api(path+'?page='+number+'&q='+encodeURIComponent(query)+'&state='+filter)
 if(v!==version)return
 rows=x.items||x
 if(editables.includes(p)&&write(p)||p==='backups')actions=btn('add',p==='users'?'personAdd':'add',p==='users'?'adduser':'add','primary')
 if(p==='notifications'&&rows.length)actions=btn('read','ok','read')
 html=listRows(x.total||0)
 }
 if(v!==version)return
 $('#view').innerHTML=html;$('#actions').innerHTML=actions
 $('#fresh').textContent=t('live')+' · '+new Date().toLocaleTimeString(lang)
 if($('#filters'))$('#filters').onsubmit=e=>{e.preventDefault();query=e.target.q.value;number=1;render()}
 if($('#preferences'))$('#preferences').onsubmit=async e=>{e.preventDefault();try{await api('settings','PUT',read(e.target));msg('saved');await init()}catch(e){failure(e)}}
 }catch(e){if(v===version){if(!quiet)$('#view').textContent=t('failed');failure(e)}}
}

function field(k,type='text',value='',key=k,attr=''){
 let control='',v=value??''
 if(Array.isArray(type)){
 const multi=Array.isArray(v)
 control=multi?`<div class="checks">${type.map(x=>{let [id,caption]=Array.isArray(x)?x:[x,t(x)];return `<label><input type="checkbox" name="${k}" value="${esc(id)}" ${v.map(String).includes(String(id))?'checked':''} data-list>${esc(caption)}</label>`}).join('')||t('none')}</div>`:`<select name="${k}">${opts(type,v)}</select>`
 }else if(type==='area')control=`<textarea dir="auto" name="${k}" rows="4">${esc(v)}</textarea>`
 else if(type==='checkbox')return `<label class="inline"><input name="${k}" type="checkbox" ${v?'checked':''}>${t(key)}</label>`
 else control=`<input dir="auto" name="${k}" type="${type}" value="${esc(v)}" ${type==='number'?'min="0" step="any"':''} ${attr}>`
 return `<div class="field"><span>${t(key)}</span>${control}</div>`
}
const submit=(key='save')=>`<button class="primary" type="submit">${svg('ok')}${t(key)}</button>`
function read(form){
 let out={},data=new FormData(form)
 for(let x of form.elements){
 const k=x.name
 if(!k)continue
 if(x.dataset.list!=null)out[k]=data.getAll(k).map(v=>k==='groups'?Number(v):v)
 else if(x.type==='checkbox')out[k]=x.checked
 else if(k==='config')out[k]=JSON.parse(x.value)
 else if(k==='tags'||k==='links')out[k]=x.value.split('\n').map(l=>l.trim()).filter(Boolean)
 else if(k==='quota')out[k]=Math.round(+x.value*2**30)
 else if(k==='expires')out[k]=x.value?Math.floor(new Date(x.value).getTime()/1000):0
 else if(['core','role_id','owner_id'].includes(k))out[k]=x.value?Number(x.value):null
 else if(x.type==='number')out[k]=Number(x.value)
 else if(k!=='template')out[k]=x.value
 }
 return out
}
modal.addEventListener('close',()=>{if($('#toast')?.parentElement===modal)document.body.append($('#toast'))})
function popup(title,body,save,label){
 if(modal.open)modal.close()
 document.body.append($('#toast'));$('#toast').hidden=true
 modal.innerHTML=`<form class="form"><div class="between"><h2>${esc(t(title))}</h2>${btn('close','ban')}</div>${body}${save?submit(label):''}</form>`
 for(let el of modal.querySelectorAll('.field>input,.field>textarea,.field>select,.field>.checks'))el.setAttribute('aria-label',el.previousElementSibling.innerText)
 modal.showModal()
 modal.querySelector('form').onsubmit=async e=>{
 e.preventDefault();if(!save||busy)return
 const b=e.target.querySelector('button[type="submit"]')
 busy=true;b.disabled=true
 try{
 let result=await save(read(e.target))
 if(result==='stay')return
 if(result?.secret){secretPopup(result.secret);await render();return}
 modal.close();msg('saved');cache={};await render()
 }catch(err){failure(err)}finally{busy=false;b.disabled=false}
 }
}
function secretPopup(value){popup('key',`<p>${t('secret')}</p><code dir="ltr">${esc(value)}</code>${btn('copy','copy','copy')}`)}
const verify=()=>field('password','password','','password','required autocomplete="current-password"')+field('code','text','','code','pattern="[0-9]{6}" inputmode="numeric"')
async function options(kind){
 if(cache[kind])return cache[kind]
 if(!has(kind))return []
 if(kind==='roles')return cache[kind]=await api('roles')
 let all=[]
 for(let i=1;i<=100;i++){
 const r=await api('resources/'+kind+'?size=200&page='+i)
 all.push(...r.items);if(all.length>=r.total)break
 }
 return cache[kind]=all
}
const optionRows=arr=>arr.map(x=>[x.id,x.name])
async function edit(id){
 const p=page
 let x=rows.find(y=>y.id===id)||{}
 if(p==='users'&&id)x=await api('users/'+id)
 x={...x,...x.data}
 let f=field('name','text',x.name,p==='users'?'username':'name','required maxlength="96"')
 let groupBox=async()=>field('groups',optionRows(await options('groups')),x.groups||[])
 let quota=()=>field('quota','number',(x.quota||0)/2**30)
 const dateText=n=>n?new Date(n*1000-new Date(n*1000).getTimezoneOffset()*60000).toISOString().slice(0,16):''
 if(p==='users'){
 let templates=await options('templates')
 if(templates.length)f+=field('template',[['',t('none')],...optionRows(templates)])
 f+=field('state',state,x.state||'active')+quota()+field('expires','datetime-local',dateText(x.expires))
 if(me.owner)f+=field('owner_id','number',x.owner_id||'')
 f+=await groupBox()+field('links','area',(x.links||[]).join('\n'))+field('note','area',x.note)
 }
 if(p==='nodes')f+=field('address','text',x.address)+field('core',[['',t('none')],...optionRows(await options('cores'))],x.core)+await groupBox()+field('enabled','checkbox',x.enabled??true)
 if(p==='hosts')f+=field('address','text',x.address)+field('port','number',x.port||443)+field('tag','text',x.tag)+field('link','area',x.link)+await groupBox()+field('enabled','checkbox',x.enabled??true)
 if(p==='groups')f+=field('tags','area',(x.tags||[]).join('\n'))+field('description','area',x.description)
 if(p==='cores')f+=field('format',['xray','sing-box','json'],x.format)+field('config','area',JSON.stringify(x.config||{},null,2))
 if(p==='templates')f+=quota()+field('days','number',x.days??30)+await groupBox()
 if(p==='admins')f+=field('role_id',optionRows(await options('roles')),x.role_id)+field('password','password','','new','autocomplete="new-password" '+(id?'':'required'))+field('enabled','checkbox',x.enabled??true)
 if(p==='roles')f+=field('grants',me.permissions,x.grants||[])
 if(p==='keys')f+=field('days','number',30)+field('scopes',['overview','users','users.write',...resource,'reports'].filter(has),[])
 popup(t(id?'edit':'add')+' · '+t(p),f,async data=>{
 let path=(resource.includes(p)?'resources/':'')+p+(id?'/'+id:'')
 if(!has('groups')&&x.groups)data.groups=x.groups
 if(p==='nodes'&&!has('cores')&&x.core)data.core=x.core
 if(resource.includes(p)){let {name,...rest}=data;data={name,data:rest}}
 return api(path,id?'PUT':'POST',data)
 })
 let choose=modal.querySelector('[name=template]')
 if(choose)choose.onchange=()=>{
 const item=cache.templates.find(v=>v.id===+choose.value)
 if(!item)return
 const v=item.data,el=modal.querySelector('form').elements
 el.quota.value=v.quota/2**30;el.expires.value=v.days?dateText(Date.now()/1000+v.days*86400):''
 modal.querySelectorAll('[name=groups]').forEach(x=>x.checked=v.groups.includes(+x.value))
 }
}
function ask(doit){popup('confirm',`<p>${t('danger')}</p>`,doit,'confirm')}
async function backup(restore='',data){
 let {job}=await post(restore?'backups/'+encodeURIComponent(restore)+'/restore':'backups',data)
 for(let n=0;n<600;n++){
 await new Promise(resolve=>setTimeout(resolve,700))
 let x=await api('jobs/'+job)
 if(x.state==='done')return
 if(x.state==='failed')throw Error('failed')
 }
 throw Error('failed')
}
async function actions(a,id){
 let p=page
 if(a==='menu')root.classList.toggle('drawer')
 if(a==='theme'){localStorage.setItem('k2-theme',theme()==='dark'?'light':'dark');theme();document.querySelector('[data-act=theme]').innerHTML=svg(theme()==='dark'?'sun':'moon',17)}
 if(a==='close')modal.close()
 if(a==='refresh'){cache={};await render()}
 if(a==='logout'){await post('logout');login()}
 if(a==='prev'||a==='next'){number+=a==='next'?1:-1;await render()}
 if(a==='check'){await post('updates/check');await render()}
 if(a==='read'){await post('notifications/read');await render()}
 if(a==='copy'){await navigator.clipboard.writeText(modal.querySelector('code').textContent);msg('copied')}
 if(a==='edit'||(a==='add'&&p!=='backups'))await edit(+id)
 if(a==='add'&&p==='backups'){let b=$('#actions button');b.disabled=true;try{await backup();await render();msg('saved')}finally{b.disabled=false}}
 if(a==='restore')popup('restore',`<p>${t('backupnote')}</p>`+verify(),d=>backup(id,d),'restore')
 if(a==='delete'||a==='revoke')ask(async()=>{
 if(p==='users'){selected.delete(+id);return post('bulk',{ids:[+id],action:'delete',confirm:true})}
 return api((resource.includes(p)?'resources/':'')+p+'/'+id,'DELETE')
 })
 if(a==='enroll')ask(()=>post('nodes/'+id+'/enroll'))
 if(a==='subscription'){
 const r=await api('users/'+id)
 popup('subscription',`<code dir="ltr">${esc(new URL(r.subscription,location.origin).href)}</code>${btn('copy','copy','copy')}<p>${t('remaining')} · ${r.quota?bytes(Math.max(0,r.quota-r.used)):t('unlimited')}</p>`)
 }
 if(a==='bulk'){
 let groups=await options('groups')
 popup('bulk',field('action',['active','disabled','extend','quota','reset',...(has('groups')?['groups']:[]),'rotate','delete'])+'<div id="extra"></div><p>'+t('danger')+' ('+selected.size+')</p>',async d=>{
 await post('bulk',{action:d.action,ids:[...selected],value:d.quota??d.days??0,groups:d.groups||[],confirm:true})
 selected.clear()
 },'confirm')
 modal.querySelector('[name=action]').onchange=e=>$('#extra').innerHTML=({extend:field('days','number',30),quota:field('quota','number',1),groups:field('groups',optionRows(groups),[])})[e.target.value]||''
 }
 if(['password','setup','disable'].includes(a))popup(a==='password'?'change':a,verify()+(a==='password'?field('new','password','','new','required autocomplete="new-password"'):''),async d=>{
 if(a==='setup'){
 const {secret}=await post('account/enroll',d)
 popup('twofactor',`<p>${t('authhint')}</p><code dir="ltr">${esc(secret)}</code>`+verify(),async d=>{await post('account/confirm',d);me=await api('me')},'confirm')
 return 'stay'
 }
 await post('account/'+a,d);me=await api('me')
 })
 if(a==='search'){
 popup('search',field('q','search','','search')+'<div class="results"></div>')
 const el=modal.querySelector('input'),container=modal.querySelector('.results')
 el.focus()
 el.oninput=()=>{
 clearTimeout(timer)
 let q=el.value.trim().toLowerCase()
 container.innerHTML=visible().filter(p=>t(p).toLowerCase().includes(q)).map(p=>`<a href="#${p}">${svg(labels[p],17)}${t(p)}</a>`).join('')
 if(q&&has('users'))timer=setTimeout(async()=>{
 try{let x=await api('users?size=8&q='+encodeURIComponent(q))
 if(el.value.trim().toLowerCase()===q)container.insertAdjacentHTML('beforeend',x.items.map(r=>btn('match','person',r.name,'result',r.id)).join(''))}catch(e){failure(e)}
 },260)
 }
 el.oninput()
 }
 if(a==='match'){
 let r=await api('users/'+id);modal.close()
 if(page!=='users'){history.replaceState(null,'','#users');navigate()}
 query=r.name;number=1;filter='';await render()
 }
}
document.addEventListener('click',e=>{
 let button=e.target.closest('[data-act]')
 if(button){actions(button.dataset.act,button.dataset.id).catch(failure)}
 if(e.target.closest('a')){modal.close();root.classList.remove('drawer')}
})
document.addEventListener('change',e=>{
 let x=e.target
 if(x.id==='lang'){localStorage.setItem('k2-language',x.value);location.reload()}
 if(x.id==='days'){days=+x.value;render()}
 if(x.id==='filter'){filter=x.value;number=1;render()}
 if(x.id==='select')document.querySelectorAll('[data-select]').forEach(y=>{y.checked=x.checked;y.dispatchEvent(new Event('change',{bubbles:true}))})
 if(x.dataset.select){if(x.checked)selected.add(+x.dataset.select);else selected.delete(+x.dataset.select);$('#bulk').innerHTML=bulkButton()}
})
window.addEventListener('hashchange',navigate)
window.addEventListener('keydown',e=>{
 if(e.key==='Escape')root.classList.remove('drawer')
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'&&me&&!modal.open){e.preventDefault();actions('search','').catch(failure)}
})
setInterval(()=>{if(me&&!document.hidden&&!modal.open&&['overview','reports','nodes'].includes(page)&&!document.activeElement?.matches('input,textarea,select'))render(true)},20000)
init()
