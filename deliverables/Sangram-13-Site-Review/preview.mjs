import {createServer} from 'node:http'
import {readFileSync} from 'node:fs'
import {resolve,extname,sep} from 'node:path'
import {fileURLToPath,pathToFileURL} from 'node:url'
import {spawn} from 'node:child_process'
const dist=fileURLToPath(new URL('./dist',import.meta.url))
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.png':'image/png','.webp':'image/webp','.mp4':'video/mp4','.webm':'video/webm','.svg':'image/svg+xml','.woff2':'font/woff2','.ico':'image/x-icon'}
const models=[
  ['oss120','GPT-OSS 120B','openai/gpt-oss-120b'],
  ['oss20','GPT-OSS 20B','openai/gpt-oss-20b'],
  ['qwen27','Qwen 27B','qwen/qwen3.8-27b']
].map(([id,name,apiModel])=>({id,name,apiModel,provider:'Groq',modelLabel:name,is_available:true,desc:'Preview model · responses are prewritten.'}))
const fighters=models.slice(0,2).map((m,i)=>({...m,modelId:m.id,speaker:'AB'[i]}))
const lines=['A separate service can scale independently.','A small team will carry extra operational work.','Isolate the most expensive work first.','Measure the bottleneck before splitting the application.','Try a dedicated queue for background work.','Keep a single deployment while testing the queue.','Separate the worker only when the bottleneck is measured.','Set a threshold before adding another service.']
const battle={id:'sample',question:'Example · When should a startup split into microservices?',status:'completed',fighters,
 finalAnswer:'Prewritten example · Keep a modular monolith until one workload needs independent scaling. Measure queue times and deploy frequency before separating a worker.',
 messages:lines.map((text,i)=>({id:'reply-'+i,round:1+(i>>1),speaker:'AB'[i%2],text,modelId:fighters[i%2].id,modelName:fighters[i%2].name,stageLabel:['Opening','Counterarguments','Rebuttals','Final positions'][i>>1]})),roundSummaries:[]}
export function demo() {
  const state={blocked:false,race:false,posts:0,reads:0,missing:false,broken:false,missed:false}
  const app=createServer((req,res)=>{
    const host='127.0.0.1:'+app.address().port
    const origin='http://'+host
    const json=(data,code=200)=>res.writeHead(code,{'Content-Type':'application/json'}).end(JSON.stringify(data))
    res.setHeader('Cache-Control','no-store')
    res.setHeader('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; connect-src 'self'; style-src 'self' 'unsafe-inline'; worker-src 'self' blob:; frame-ancestors 'none'; object-src 'none'")
    if(req.headers.host!==host || (req.headers.origin && req.headers.origin!==origin))return json({},403)
    const path=new URL(req.url,origin).pathname
    const limit={reason:'site',retryAt:new Date(Date.now()+3600000).toISOString()}
    if(req.method==='POST'&&path==='/api/battles'&&req.headers.origin===origin){
      req.resume()
      state.posts++
      if(state.blocked||state.race){state.blocked=true;state.race=false;return json({message:'All four free beta slots are in use.',details:state.legacy?undefined:limit},429)}
      state.reads=0
      return json({battleId:'sample'},201)
    }
    if(req.method!=='GET')return json({},405)
    if(path==='/capacity-demo'||path==='/try'){
      state.blocked=path==='/capacity-demo'
      return res.writeHead(302,{Location:'/app/arena/new'}).end()
    }
    if(path==='/api/battles/sample'){
      state.reads++
      return json(state.missing ? {...battle,finalAnswer:''} : state.missed&&state.reads===1 ? {...battle,status:'running',finalAnswer:'',messages:[]} : battle)
    }
    if(path==='/api/battles/sample/events')return res.writeHead(200,{'Content-Type':'text/event-stream'}).end(state.broken ? ': disconnected\n\n' : 'event: battle.done\ndata: {"battleId":"sample"}\n\n')
    const routes={
      '/api/auth/config':{google_enabled:true,check_session:true,email_delivery:'paused',free_battles:true,sms_enabled:false},
      '/api/users/me/profile':{id:'example',name:'Preview',email:'test@example.org',preferences:{},email_verified:true,onboarding_completed:true},
      '/api/battles/capacity':state.blocked?limit:{reason:null,retryAt:null},
      '/api/models':models,
      '/api/archetypes':[{id:'logician',name:'Analytical Logician'},{id:'visionary',name:'Creative Visionary'}],
      '/api/battles':{items:[{id:'sample',title:battle.question,status:'completed',date:'2026-12-31T09:00:00Z',models:models.slice(0,2).map(m=>m.name),summary:battle.finalAnswer}],page:1,total:1,has_more:false},
      '/api/billing/plans':[]
    }
    if(Object.hasOwn(routes,path))return json(routes[path])
    if(path.startsWith('/api/'))return json({message:'Unavailable in local review.'},404)
    try{
      const file=resolve(dist,extname(path)?'.'+path:'index.html')
      if(!file.startsWith(dist+sep))return json({},403)
      const type=types[extname(file)]||'application/octet-stream'
      let bytes=readFileSync(file)
      if(type.startsWith('text/html'))bytes=Buffer.from(bytes.toString().replace('<body>', '<body><div style="background:#203434;text-align:center;color:#befff3;font:13px/1.6 Arial;padding:6px">Local preview · One prewritten answer · No live AI · <a style="color:inherit;text-decoration:underline" href="/try">Try Arena</a> · <a style="color:inherit;text-decoration:underline" href="/capacity-demo">Test full capacity</a></div>'))
      return res.writeHead(200,{'Content-Type':type}).end(bytes)
    }catch{return res.writeHead(404).end()}
  })
  return {app,state}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  const {app}=demo()
  app.listen(4197,'127.0.0.1',()=>{
    const url='http://127.0.0.1:4197/home'
    console.log('Open '+url+' · Local preview only. Use example text. Press Ctrl+C to stop.')
    if(process.platform==='win32')spawn('explorer.exe',[url],{stdio:'ignore'}).on('error',()=>{})
  })
}
