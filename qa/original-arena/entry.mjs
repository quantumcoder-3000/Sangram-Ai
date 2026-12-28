// Run in frontend/ after npm run build. Requires Node 22+, Chrome and ChromeDriver.
// Uses the original compiled application, not an imitation of its UI.
import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { readFileSync } from 'node:fs'
import { extname, resolve, sep } from 'node:path'
import { spawn } from 'node:child_process'
import { setTimeout as sleep } from 'node:timers/promises'

const manual = process.argv.includes('--preview')
const onboarding = manual || process.argv.includes('--onboarding') ? await import('./onboarding.mjs') : null
let fixture
const dist = resolve('dist')
const types = {'.html':'text/html', '.js':'text/javascript', '.css':'text/css',
  '.png':'image/png', '.svg':'image/svg+xml', '.ico':'image/x-icon', '.woff2':'font/woff2'}
const paused = 'Live debates are paused pending provider approval.'
const profile = {id:'fixture', name:'Example', email:'test@example.org',
  email_verified:true, onboarding_completed:true, tier:'free', preferences:{}}
const catalog = [
  {id:'gemma', name:'Gemma', apiModel:'google/gemma-4-26b-a4b-it:free'},
  {id:'nemotron_lightning', name:'Nemotron', apiModel:'nvidia/nemotron-3.5-lightning:free'}
]
let signedIn = false, hold = true, profileReads = 0
const rejected = []
const preview = manual ? (await import('../../deliverables/Sangram-07-09-Arena/preview/preview.mjs')).createPreview({stress:true}) : null
const app = preview?.server ?? createServer((req,res) => {
  const path = new URL(req.url, 'http://localhost').pathname
  res.setHeader('Cache-Control','no-store')
  res.setHeader('Content-Security-Policy', "default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-src 'none'")
  function reject() {
    rejected.push(req.method+' '+path)
    res.writeHead(405).end()
  }
  if (req.method !== 'GET') {
    if (!fixture) return reject()
    return fixture.reply(req,res,path,reject).catch(reject)
  }
  if (path.startsWith('/api/')) {
    const data = {
      '/api/auth/config': {google_enabled:false, sms_enabled:false, email_delivery:'paused'},
      '/api/users/me/profile': fixture ? fixture.profile : signedIn ? profile : null,
      '/api/models': catalog.map(m=>({...m,provider:'OpenRouter',is_available:!hold,desc:hold?paused:'Test only'})),
      '/api/archetypes': [{id:'one',name:'Fictional A'},{id:'two',name:'Fictional B'}],
      '/api/billing/plans': [], '/api/battles': {items:[],total:0}
    }
    if (!Object.hasOwn(data,path)) return reject()
    if (path==='/api/users/me/profile') profileReads++
    return res.writeHead(200,{'Content-Type':'application/json'}).end(JSON.stringify(data[path]))
  }
  const file = resolve(dist, extname(path) ? '.'+path : 'index.html')
  if (!file.startsWith(dist+sep)) return reject()
  try {
    const body = readFileSync(file)
    res.writeHead(200,{'Content-Type':types[extname(file)] || 'application/octet-stream'}).end(body)
  } catch { res.writeHead(404).end() }
})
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
async function entry() {
  return execute("const visible=s=>document.querySelector(s)?.checkVisibility({visibilityProperty:true,opacityProperty:true}); "+
    "return !!(visible('.studio-entry-intro h1') && visible('form input[type=email]') && "+
    "visible('form input[type=password]') && visible('form button[type=submit]') && "+
    "document.querySelector('.studio-entry-intro h1').innerText.replace(/\\s+/g,' ').trim().toLowerCase()==='different minds. one arena.')")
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
    if (onboarding) {
      hold=false
      if(manual) {
        preview.reset()
        fixture={verify:()=>assert.deepEqual(preview.calls,[
          'POST /api/auth/register','POST /api/auth/verify-email',
          'POST /api/auth/verify-email','PUT /api/users/me/onboarding'
        ])}
      } else fixture=onboarding.makeFixture(profile)
      await onboarding.journey({go,wait,execute,click,command,session,checkLayout,width,height,fixture,manual})
      if (manual) {
        const { exercise } = await import('./workspace.mjs')
        async function capture(label) {
          if (![390,1440].includes(width)) return
          await sleep(380)
          const {data}=await command(session+'/goog/cdp/execute',{cmd:'Page.captureScreenshot',params:{format:'jpeg',quality:74}})
          for (const part of data.match(/.{1,6000}/g)) console.log('FRAME',label+width,part)
        }
        await exercise({go,wait,execute,click,preview,width,checkLayout,capture})
        const {compare,incomplete}=await import('./compare.mjs')
        await incomplete({preview,go,wait,click,execute,checkLayout,width})
        const {report,longReport}=await import('./report.mjs')
        const reportContext={session,command,wait,execute,click,width,checkLayout,capture}
        await longReport({...reportContext,go,preview})
        const {pathToFileURL}=await import('node:url')
        const url=pathToFileURL(resolve('../../deliverables/Sangram-07-09-Arena/preview/Open-Sangram.html')).href
        await command(session+'/url',{url})
        await wait('offline examples',"document.querySelectorAll('.example-list a').length===5 && document.querySelector('.aw-wave img')?.naturalWidth>0")
        await checkLayout(width)
        await capture('portable')
        await click('.example-list a')
        await wait('example result',"document.querySelector('.verdict-text-box')?.textContent.includes('50 teams')")
        await checkLayout(width)
        await capture('decision')
        await report(reportContext)
        if(width===1440) (await import('./report.mjs')).requireVerifiedPDFs()
        await compare({wait,execute,click,width,checkLayout,capture})
        await click('.stage-step-btn:nth-child(4)')
        await wait('final positions',"document.querySelector('#studio-round-title')?.textContent.includes('Round 4')")
        await checkLayout(width)
        await click('.verdict-actions-row button:first-child')
        await wait('open saved link',"document.querySelector('.review-saved')")
        await click('.review-saved')
        await wait('saved list',"document.querySelectorAll('.saved-item-box').length===3")
        await click('.remove-cross-btn')
        await click('dialog[open] button:last-child')
        await wait('deleted in memory',"document.querySelectorAll('.saved-item-box').length===2")
        if(width<=900) await click('#dashboard-menu-toggle')
        await click('nav a[href="#/app/history"]')
        await wait('offline history',"document.querySelectorAll('.history-row-item').length===5")
        await execute("let el=document.querySelector('.review-search input');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,'hosted');el.dispatchEvent(new Event('input',{bubbles:true}))")
        await wait('search narrowed',"document.querySelectorAll('.history-row-item').length===1")
        await click('.history-item-title a')
        await wait('search result',"document.querySelector('.war-room-heading')?.textContent.includes('hosted')")
        await command(session+'/back',{})
        await wait('filter restored',"document.querySelector('.review-search input')?.value==='hosted' && document.querySelectorAll('.history-row-item').length===1")
        await click('.review-search button')
        await wait('search cleared',"document.querySelectorAll('.history-row-item').length===5 && document.activeElement.matches('.review-search input')")
        assert.deepEqual(await execute("return performance.getEntriesByType('resource').filter(e=>/^https?:/.test(e.name)).map(e=>e.name)"),[])
        console.log('PASS portable',width,'file URL, logo, replay, save/remove, search and back, focus, no HTTP assets')
      }
      continue
    }
    signedIn=false
    hold=true
    const reads = profileReads
    await go('/')
    await wait('entry loaded',"document.querySelector('h1') && document.readyState==='complete'")
    assert.equal(await execute('return location.pathname'),'/')
    for (let i=0; i<100 && profileReads===reads; i++) await sleep(25)
    assert.ok(profileReads>reads,'missing fixture profile request')
    assert.ok(await entry(),'original sign-in and Arena headline missing at '+width)
    await checkLayout(width)
    await click('.studio-entry-header a.studio-secondary')
    await wait('home action', "location.pathname==='/home' && document.querySelector('.studio-hero-copy a.studio-primary')?.innerText.trim().toLowerCase()==='start a debate'")
    assert.equal(await entry(),false,'negative control accepted the marketing page as sign-in')
    assert.equal(await execute("return document.querySelector('.studio-hero-copy a.studio-primary').pathname"),'/app/arena/new')
    await click('.studio-hero-copy a.studio-primary')
    await wait('signed-out redirect',"location.pathname==='/auth/login' && document.querySelector('form input[type=email]')")
    assert.ok(await entry())
    signedIn=true
    const draft='/app/arena/new?q=Should+we+plant+trees%3F&context=Test+garden'
    await go(draft)
    await wait('paused notice',"document.querySelector('.aw-status')?.innerText.includes('Live debates are paused')")
    assert.equal(await execute("return document.querySelector('.aw-primary').disabled"),true)
    await checkLayout(width)
    hold=false
    await go(draft)
    await wait('two model choices',"document.querySelectorAll('.aw-model select').length===4 && document.querySelector('.aw-primary')?.disabled===false")
    assert.deepEqual(await execute("return ['#prompt-input','#context-input','#debate-model-a','#debate-model-b'].map(s=>document.querySelector(s).value)"),
      ['Should we plant trees?','Test garden','gemma','nemotron_lightning'])
    await click('.aw-swap')
    assert.deepEqual(await execute("return ['#debate-model-a','#debate-model-b','#debate-lens-a','#debate-lens-b','#prompt-input'].map(s=>document.querySelector(s).value)"),
      ['nemotron_lightning','gemma','two','one','Should we plant trees?'])
    if(width<=900) {
      await click('#dashboard-menu-toggle')
      await wait('drawer focus',"document.activeElement.id==='dashboard-close-menu'")
      await command(session+'/actions',{actions:[{type:'key',id:'keys',actions:[
        {type:'keyDown',value:'\uE00C'},{type:'keyUp',value:'\uE00C'}]}]})
      await wait('focus restored',"document.activeElement.id==='dashboard-menu-toggle' && !document.querySelector('[role=dialog]')")
    }
    await checkLayout(width)
    console.log('PASS',width,height,'entry, home rejected as entry, signed-out redirect, hold, fixture draft and model choices',width<=900?'and drawer focus':'')
  }
  assert.deepEqual(rejected,[])
  console.log(manual ? 'PASS packaged loopback simulation' : onboarding ? 'PASS fixture only, zero battle requests, zero unexpected API calls' : 'PASS no writes or unexpected API requests')
} finally {
  if(session) await command(session,undefined,'DELETE').catch(()=>{})
  driver.kill()
  app.close()
}
