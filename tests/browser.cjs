const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
const host=process.env.TEST_SITE,pw=process.env.TEST_PASSWORD,out=process.env.QA_DIR
assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(host))
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME||undefined,headless:true})
 const p=await b.newPage({viewport:{width:1440,height:1080}})
 p.setDefaultTimeout(11000)
 let errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)})
 const act=(a)=>p.locator('[data-act="'+a+'"]').first().click()
 const submit=()=>p.locator('dialog[open] [type=submit]').click()
 const input=(k,v)=>p.locator('dialog[open] [name="'+k+'"]').fill(v)
 const load=()=>p.locator('main #fresh:not(:empty)').waitFor()
 const open=async k=>{await p.locator('nav [data-page="'+k+'"]').click();await load();await p.locator('#view>.card,#view>.metrics').first().waitFor()}
 const shot=async n=>{if(out){await p.locator('#toast').waitFor({state:'hidden'});await p.screenshot({path:path.join(out,n+'.png'),animations:'disabled'})}}
 try{
 await p.goto(host+'/dashboard/')
 await p.locator('#login [name=name]').fill('TestOwner')
 await p.locator('#login [name=password]').fill(pw)
 await p.locator('#login button').click()
 await load()
 console.log('PASS sign-in')
 const api=async(method,route,data,bearer)=>{
 let x=await p.request.fetch(host+'/api/v1/'+route,{method,data,headers:{'X-Kavian':'1',...(bearer?{Authorization:'Bearer '+bearer}:{})}})
 assert(x.ok(),route+" "+x.status());return x.json()
 }
 await open('users')
 await act('add');await input('name','Lina');await input('quota','100');await submit()
 await p.getByText('Lina',{exact:true}).first().waitFor()
 await act('edit');await input('note','UI test');await submit();await p.locator('dialog').waitFor({state:'hidden'})
 const u=await api('GET','users/1');assert.equal(u.note,'UI test')
 const ids=[]
 for(const [i,name] of ['Leila','Nikita','Arman','Arvid','Carina','Rayan','Nina','Ali'].entries()){
  let user=await api('POST','users',{name,quota:((i+1)*20)*2**30,expires:Math.floor(Date.now()/1000)+(i+1)*86400*12,state:i===1?'disabled':i===2?'on_hold':'active'})
  ids.push(user.id)
 }
 const node=await api('POST','resources/nodes',{name:'Test node',data:{address:'test.invalid'}})
 const key=(await api('POST','nodes/'+node.id+'/enroll')).secret
 await api('POST','agent/pulse',{seq:1,cpu:15,ram:30,disk:50,usage:[1,4,6,9].map((id,i)=>({id,up:15000000*(i+3),down:11390800711*(i+1)}))},key)
 await api('POST','resources/hosts',{name:'Test primary',data:{address:'test.invalid',enabled:false,port:443}})
 await open('overview');await p.locator('#view .graph').waitFor();await shot('overview')
 await open('users');await p.getByText('Carina',{exact:true}).first().waitFor();await shot('accounts')
 await p.locator('[data-select]').first().check();await act('bulk');await submit()
 await p.locator('dialog').waitFor({state:'hidden'})
 await p.keyboard.press('Control+k');await input('q','Carin');await p.locator('[data-act=match]').first().click()
 await p.locator('tbody tr:only-child').first().waitFor()
 console.log("PASS create, edit, bulk action and global search")
 for(const k of ['nodes','hosts','groups','cores','templates','admins','roles','keys','sessions','audit','notifications','settings','backups','updates','api','reports']){
  await open(k);assert.equal(await p.locator('#view').getByText('Request failed.',{exact:false}).count(),0)
  if(k==='hosts')await shot('hosts')
  if(['cores','templates','nodes','hosts','admins','roles','keys','groups'].includes(k)){
   await act('add');await p.locator('dialog input[name=name]').waitFor();await p.keyboard.press('Escape')
  }
  console.log('PASS',k)
 }
 await act('theme');assert.equal(await p.locator('html').getAttribute('data-theme'),'light')
 for(const lang of ['fa','ru','en']){
  await p.setViewportSize({width:1400,height:970})
  await open('overview')
  await p.locator('#lang').selectOption(lang)
  await p.waitForFunction(l=>document.documentElement.lang===l&&document.querySelector('#view .metrics'),lang)
  assert.equal(await p.locator('html').getAttribute('dir'),lang==='fa'?'rtl':'ltr')
  if(lang==='fa')await shot('persian')
  for(const width of [320,390,768,1024,1440]){
   await p.setViewportSize({width,height:930})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),lang+width)
   if(lang==='ru'&&width===390)await shot('mobile')
  }
  console.log('PASS layouts',lang)
 }
 await act('logout');await p.locator('#login').waitFor()
 assert.deepEqual(errors,[]);console.log('PASS sign-out and no runtime errors')
 }catch(e){if(out)await shot('error');throw e}
 finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
