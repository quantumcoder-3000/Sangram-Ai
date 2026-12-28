// Standalone demo. Only serves the sibling production build on IPv4 loopback.
import {example,cases,row} from './examples.mjs'
import {fixture, wire} from './sample.mjs'
import { createServer } from 'node:http'
import { readFileSync } from 'node:fs'
import { extname, resolve, sep } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { spawn } from 'node:child_process'

const dist = fileURLToPath(new URL('./dist/',import.meta.url))
const mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css',
  '.png':'image/png','.svg':'image/svg+xml','.ico':'image/x-icon','.woff2':'font/woff2',
  '.mp4':'video/mp4','.webm':'video/webm','.webp':'image/webp','.jpg':'image/jpeg'}
const models = [
  {id:'gemma', name:'Gemma', apiModel:'google/gemma-4-26b-a4b-it:free'},
  {id:'nemotron_lightning', name:'Nemotron', apiModel:'nvidia/nemotron-3.5-lightning:free'}
].map(m=>({...m,provider:'OpenRouter',is_available:true,desc:'Local example only'}))

export function createPreview({retryOnce=false, stress=false}={}) {
  let user=null, retry=retryOnce
  const saved=new Map()
  let counter=0
  const calls=[], pageRequests=[], faults=new Set()
  const ids=new Map(), battles=new Map(), failures=[], attempts=[]
  function sample(id) {
    const record=fixture(id)
    for(const part of [record.initial,record.completed]) {
      part.question='Simulated debate · Should Luma open a library?'
      part.fighters.forEach((f,i)=>{f.name='Example '+(i?'B':'A');f.provider='Local fixture'})
    }
    record.completed.messages.forEach(m=>{m.modelName='Example '+m.speaker})
    return record
  }
  function reset() { user=null; retry=retryOnce; saved.clear(); counter=0; calls.length=0; pageRequests.length=0; faults.clear(); ids.clear(); battles.clear(); failures.length=0; attempts.length=0 }
  const server = createServer(async (req,res)=>{
    const host='127.0.0.1:'+server.address().port
    const origin='http://'+host
    const json=(data,status=200)=>res.writeHead(status,{'Content-Type':'application/json'}).end(JSON.stringify(data))
    const deny=()=>json({message:'Unavailable in this local test.'},403)
    res.setHeader('Cache-Control','no-store')
    res.setHeader('X-Content-Type-Options','nosniff')
    res.setHeader('Content-Security-Policy',"default-src 'self'; connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; form-action 'self'")
    if(req.headers.host!==host || (req.headers.origin && req.headers.origin!==origin)) return deny()
    try {
      const {pathname:path,searchParams}=new URL(req.url,origin)
      if(req.method==='GET'){
        if(path==='/task-6'){
          reset()
          return res.writeHead(302,{Location:'/app/arena/new?q=Should+we+plant+trees%3F&context=School+garden&m1=nemotron_lightning&m2=gemma'}).end()
        }
        if(path==='/task-7'){
          reset()
          user={id:'demo',name:'Example',email_verified:true,onboarding_completed:true,tier:'free',preferences:{}}
          return res.writeHead(302,{Location:'/app/arena/new?q=Should+Luma+open+a+library%3F&context=Local+simulation+only'}).end()
        }
        if(path==='/task-8'||path==='/task-9'){
          reset()
          user={id:'demo',name:'Example',email_verified:true,onboarding_completed:true,tier:'free',preferences:{}}
          // Add extra pages only in the pagination regression suite.
          const count=stress?53:cases.length
          for(let n=1;n<=count;n++){
            const id='sample-'+(1000+n)
            const index=n===1?cases.length-1:(count-n)%(cases.length-1)
            const completed=example(index)
            if(n>1 && n<=count-cases.length) completed.question+=' · revision '+n
            completed.id=id
            battles.set(id,{completed,finished:true})
            if(path==='/task-9'){
              const key='answer-'+(++counter)
              saved.set(key,{id:key,battleId:id,question:completed.question,
                finalAnswer:completed.finalAnswer,fighters:completed.fighters.map(f=>f.name)})
            }
          }
          return res.writeHead(302,{Location:path==='/task-9'?'/app/saved':'/app/history'}).end()
        }
        function pageOf(rows) {
          const page=Number(searchParams.get('page')||1), size=Number(searchParams.get('page_size')||20)
          const key=path+':'+page
          if(size!==5) pageRequests.push(key)
          if(faults.delete(key)) return json({message:'Page interrupted'},503)
          return json({items:rows.slice((page-1)*size,page*size),page,page_size:size,total:rows.length,has_more:page*size<rows.length})
        }
        if(path==='/api/saved' && user?.onboarding_completed) return pageOf([...saved.values()].reverse())
        if(path==='/api/battles' && user?.onboarding_completed){
          return pageOf([...battles.entries()].reverse().map(([id,b])=>b.completed.date?row(b.completed):({
            id,title:b.completed.question,models:['Example A','Example B'],date:'2026-12-28',
            status:b.finished?'completed':'running',summary:b.finished?b.completed.finalAnswer:''
          })))
        }
        const match=path.match(/^\/api\/battles\/(sample-\d+)(\/events)?$/)
        if(user?.onboarding_completed && match && battles.has(match[1])){
          const battle=battles.get(match[1])
          if (!match[2]) return json(battle.finished?battle.completed:battle.initial)
          battle.finished=true
          return res.writeHead(200,{'Content-Type':'text/event-stream'}).end(wire(battle.events))
        }
        const routes={
          '/api/auth/config':{google_enabled:false,sms_enabled:false,email_delivery:'paused'},
          '/api/users/me/profile':user,
          '/api/models':models,
          '/api/archetypes':[{id:'one',name:'Analyst'},{id:'two',name:'Skeptic'}],
          '/api/battles':{items:[],total:0}, '/api/saved':{items:[]}, '/api/billing/plans':[]
        }
        if(Object.hasOwn(routes,path)) return json(routes[path])
        if(path.startsWith('/api/')) return deny()
        const file=resolve(dist,extname(path)?'.'+path:'index.html')
        if(!file.startsWith(resolve(dist)+sep)) return deny()
        const data=readFileSync(file)
        return res.writeHead(200,{'Content-Type':mime[extname(file)]||'application/octet-stream'}).end(data)
      }
      if(req.method==='DELETE' && user?.onboarding_completed && req.headers.origin===origin && /^\/api\/saved\/answer-\d+$/.test(path)){
        calls.push('DELETE '+path)
        if(faults.delete('remove')) return json({message:'Fixture interruption'},503)
        const id=path.split('/').pop()
        if(!saved.delete(id)) return deny()
        return json({success:true,id})
      }
      if(req.headers.origin!==origin || !req.headers['content-type']?.startsWith('application/json')) return deny()
      const action=req.method+' '+path
      calls.push(action)
      let raw=''
      for await (const chunk of req) {
        raw+=chunk
        if(raw.length>8192) return deny()
      }
      const body=JSON.parse(raw)
      switch(action){
        case 'POST /api/saved': {
          const b=battles.get(body.battleId)
          if(!user?.onboarding_completed || !b?.finished) return deny()
          const id='answer-'+(++counter)
          const answer={id,battleId:body.battleId,question:b.completed.question,finalAnswer:b.completed.finalAnswer,
            fighters:b.completed.fighters.map(f=>f.name)}
          saved.set(id,answer)
          return json(answer,201)
        }
        case 'POST /api/battles': {
          if(!user?.onboarding_completed || !body.clientBattleId) return deny()
          attempts.push(body.clientBattleId)
          const failure=failures.shift()
          if(failure && failure!==503) return json({message:failure===403?'Live debates are paused pending provider approval.':'Fixture rejection'},failure)
          if(!ids.has(body.clientBattleId)){
            const id='sample-'+(ids.size+1)
            ids.set(body.clientBattleId,id)
            battles.set(id,sample(id))
          }
          if(failure) return json({message:'Simulated response interruption'},503)
          return json({battleId:ids.get(body.clientBattleId)},201)
        }
        case 'POST /api/auth/register':
          if(body.email!=='test@example.org'||body.password!=='FixtureOnly!2026')
            return json({message:'Use only test@example.org and FixtureOnly!2026 in this offline demo.'},400)
          user={id:'demo',name:'Example',email:'test@example.org',email_verified:false,onboarding_completed:false,tier:'free',preferences:{}}
          return json(user)
        case 'POST /api/auth/verify-email':
          if(!user) return deny()
          user.email_verified=body.code==='222222'
          return json({verified:user.email_verified})
        case 'PUT /api/users/me/onboarding':
          if(!user?.email_verified) return deny()
          if(retry){retry=false;return json({message:'Temporary test failure'},503)}
          user={...user,onboarding_completed:true,preferences:{default_models:body.models,default_archetype:body.archetype}}
          return json(user)
        case 'POST /api/auth/logout':
          reset()
          return json({})
        default: return deny()
      }
    } catch { return res.writeHead(404).end() }
  })
  return {server,reset,calls,failures,attempts,battles,pageRequests,faults,saved}
}

if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url){
  const {server}=createPreview()
  const port=4196
  server.once('error',e=>{
    console.error(e.code==='EADDRINUSE'?'Port 4196 is busy. Close the other preview first.':e.message)
    process.exitCode=1
  })
  server.listen(port,'127.0.0.1',()=>{
    const url='http://127.0.0.1:'+port
    console.log('Local simulation. Debates always use the fictional library example. No live services. Only use fictional details.')
    console.log('Original UI: '+url+'/    Start or reset test: '+url+'/task-6')
    console.log('Create free account > Example / test@example.org / FixtureOnly!2026')
    console.log('Verification code 222222. Complete setup. Press Ctrl+C here to stop.')
    console.log('Open a fictional debate: '+url+'/task-7')
    console.log('Sample history: '+url+'/task-8    Saved answers: '+url+'/task-9')
    if(process.platform==='win32') spawn('explorer.exe',[url+'/task-7'],{stdio:'ignore'}).on('error',()=>console.log('Open the link above.'))
  })
}
