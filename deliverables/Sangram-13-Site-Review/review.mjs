// Run in frontend/ after npm run build. Requires Node 22+, Chrome and ChromeDriver.
// Uses the original compiled application, not an imitation of its UI.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { setTimeout as sleep } from 'node:timers/promises'

import {demo} from './preview.mjs'
const {app,state}=demo()
const manual=false
const rejected=[]
await new Promise(done=>app.listen(manual ? 4196 : 0,'127.0.0.1',done))
const origin = 'http://127.0.0.1:'+app.address().port
const port = Number(process.env.CHROMEDRIVER_PORT || 9516)
const driver = spawn('chromedriver',['--port='+port],{stdio:'inherit'})
let session, startupError
driver.on('error',error=>{startupError=error})
async function command(path,body,method=body?'POST':'GET') {
  const response = await fetch('http://127.0.0.1:'+port+path, {
    method, headers:{'Content-Type':'application/json'},body:JSON.stringify(body),
    signal:AbortSignal.timeout(path==='/session' ? 60000 : 15000)
  })
  const {value} = await response.json()
  if (!response.ok) throw Error(value.message)
  return value
}
const execute = (script,...args)=>command(session+'/execute/sync',{script,args})
const go = path=>command(session+'/url',{url:origin+path})
async function wait(label,expression) {
  for (let i=0;i<100;i++) {
    if (await execute('return ('+expression+')')) return
    await sleep(50)
  }
  throw Error(label+' failed at '+await execute('return location.pathname'))
}
async function click(selector) {
  await execute("document.querySelector(arguments[0]).scrollIntoView({block:'center',behavior:'instant'})",selector)
  const el = await command(session+'/element',{using:'css selector',value:selector})
  await command(session+'/element/'+el['element-6066-11e4-a52e-4f735466cecf']+'/click',{})
}

async function attach(field,value){
  await execute(`const transfer=new DataTransfer()
    transfer.items.add(new File([arguments[1]],'example.txt',{type:'text/plain'}))
    const el=document.querySelector('input[aria-label="File for '+arguments[0]+'"]')
    el.files=transfer.files
    el.dispatchEvent(new Event('change',{bubbles:true}))`,field,value)
  await wait(field,'document.querySelector(".sg-excerpt")')
  await click('.sg-file-actions button:last-child')
  await wait('inserted','Array.from(document.querySelectorAll("textarea")).some(el=>el.value.includes('+JSON.stringify(value)+'))')
}
async function frame(label,width){
  if(width!==390 && width!==1440)return
  await sleep(350)
  const {data}=await command(session+'/goog/cdp/execute',{cmd:'Page.captureScreenshot',params:{format:'jpeg',quality:68}})
  for(const part of data.match(/.{1,6000}/g)) console.log('FRAME',label+width,part)
}
async function checkLayout(width) {
  assert.equal(await execute('return innerWidth'),width)
  assert.ok(await execute('return document.documentElement.scrollWidth<=innerWidth+1'),'horizontal page overflow')
  assert.deepEqual(rejected,[])
}
try {
  for (let i=0;i<100;i++) {
    if (startupError) throw startupError
    try { await command('/status'); break } catch { await sleep(50) }
  }
  const chrome = await command('/session',{capabilities:{alwaysMatch:{browserName:'chrome',
    'goog:chromeOptions':{args:['--headless=new','--disable-background-networking',
      '--disable-dev-shm-usage','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']}}}})
  session = '/session/'+chrome.sessionId
  console.log('Chrome',chrome.capabilities.browserVersion)
  for (const [width,height] of [[320,640],[390,844],[768,1024],[1024,768],[1440,900]]) {
    await command(session+'/goog/cdp/execute',{cmd:'Emulation.setDeviceMetricsOverride',
      params:{width,height,deviceScaleFactor:1,mobile:false}})
    console.log('Checking',width,height)

    let pdf
    const start=state.posts
    state.missing=state.missed=false
    await go('/home')
    await wait('home','document.querySelector(".sg-research")')
    await wait('motion','document.querySelector("video.studio-hero-motion-video")?.loop')
    assert.ok(await execute('return !/Pause motion|Resume motion|How It Works/.test(document.body.innerText)'))
    await checkLayout(width)
    assert.ok(await execute('return document.querySelector("#examples").getBoundingClientRect().top>=innerHeight && !document.querySelector(".studio-hero #examples")'))
    assert.equal(await execute('return document.querySelector(".sg-launch .studio-primary").pathname'),'/app/arena/new')
    assert.ok(await execute('return document.querySelector(".sg-launch .studio-primary").getBoundingClientRect().bottom<=innerHeight'))
    await frame('home',width)
    await click('.sg-watch')
    await wait('jump to example','location.hash==="#examples" && document.querySelector("#examples").getBoundingClientRect().top<innerHeight/2')
    await execute('document.querySelector(".sg-lab").scrollIntoView({block:"center",behavior:"instant"})')
    await frame('lab',width)
    const before=await execute('return document.querySelector(".studio-decision-result strong").textContent')
    await click('.studio-case-options button:last-child')
    await wait('example response','document.querySelector(".studio-decision-result strong").textContent!=='+JSON.stringify(before))
    assert.equal(state.posts,start)
    console.log('PASS landing',width,'below-fold lab, CTA, scenario, no battle posted')
    for(const path of ['features','how-it-works','models','about']){
      console.log('Guide',path)
      await go('/'+path)
      await wait(path,'document.querySelector(".sg-guide h1")')
      await checkLayout(width)
      if(path==='models') {
        await wait('models','document.querySelectorAll(".sg-models .sg-card").length===3')
        await click('.sg-models .sg-card:last-child button:last-child')
        assert.ok(await execute('return document.querySelector(".sg-match a").href.includes("m2=qwen27")'))
      }
      if(path==='features'){
        await frame('features',width)
        if(width===1440) pdf=(await command(session+'/goog/cdp/execute',{cmd:'Page.printToPDF',params:{pageRanges:'1'}})).data
        for(const values of [[11,14,17],[9,6,3]]){
          assert.deepEqual(await execute('return Array.from(document.querySelectorAll(".sg-research strong"),el=>parseInt(el.textContent))'),values)
          if(values[0]===11)await click('.sg-metric button:last-child')
        }
      }
    }
    await go('/nikhil-mahale.html')
    await wait('LinkedIn','document.querySelector(\'a[href*="linkedin.com/in/nikhil-chandrakant-mahale-189168307"]\')')
    await go('/home#examples')
    await wait('example anchor','Math.abs(document.querySelector("#examples")?.getBoundingClientRect().top-100)<110')
    await go('/capacity-demo')
    await wait('blocked','document.querySelector(".sg-capacity") && !document.querySelector(".aw-primary")')
    await checkLayout(width)
    if(pdf) {
      await execute(`const transfer=new DataTransfer()
        transfer.items.add(new File([Uint8Array.from(atob(arguments[0]),c=>c.charCodeAt(0))],'page.pdf',{type:'application/pdf'}))
        const el=document.querySelector('input[aria-label="File for question"]')
        el.files=transfer.files
        el.dispatchEvent(new Event('change',{bubbles:true}))`,pdf)
      await wait('PDF text extraction','document.querySelector(".sg-excerpt textarea")?.value.includes("debate")')
      await execute('document.querySelector(".sg-excerpt textarea").dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}))')
      await wait('cancel returns focus','document.activeElement.matches(".sg-attach") && !document.querySelector(".sg-excerpt")')
      console.log('PASS browser PDF extraction and Escape focus')
    }
    await wait('suggestions','document.querySelector(".aw-suggestions button")')
    await attach('question','When should a startup split into microservices?')
    await click('.aw-add')
    await attach('context','We have a small team.')
    await execute("document.querySelector('.sg-capacity').scrollIntoView({block:'start',behavior:'instant'})")
    await frame('capacity',width)
    assert.equal(state.posts,start)
    state.blocked=false
    await click('.sg-capacity-actions button')
    await wait('available','!document.querySelector(".sg-capacity")')
    assert.equal(state.posts,start)
    await click('.aw-consent input')
    state.legacy=width===390
    state.race=true
    await click('.aw-primary')
    await wait('quota race','document.querySelector(".sg-capacity")')
    assert.equal(state.posts,start+1)
    assert.ok(await execute('return document.querySelector("textarea").value.includes("microservices")'))
    state.blocked=false
    state.missed=true
    await click('.sg-capacity-actions button')
    await wait('retry','document.querySelector(".aw-primary")?.disabled === false')
    await click('.aw-primary')
    await wait('recover','document.querySelector(".verdict-text-box")?.innerText.includes("Prewritten example")')
    assert.equal(state.reads,2)
    assert.equal(state.posts,start+2)
    await checkLayout(width)
    await execute("window.scrollTo({top:0,behavior:'instant'})")
    await frame('answer',width)
    state.reads=0
    state.broken=true
    await go('/app/arena/sample')
    await wait('disconnect recovery','document.querySelector(".verdict-text-box")?.innerText.includes("Prewritten example")')
    assert.equal(state.reads,2)
    state.broken=false
    state.missing=true
    await go('/app/arena/sample')
    await wait('empty answer','document.body.innerText.includes("No recommendation") && !document.querySelector(".verdict-text-box")')
    assert.equal(state.posts,start+2)
    console.log('PASS',width,'guides motion chart LinkedIn both imports capacity race draft recovery empty result')
  }
} finally {
  if(session) await command(session,undefined,'DELETE').catch(()=>{})
  driver.kill()
  app.close()
}
