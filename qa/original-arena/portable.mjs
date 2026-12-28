// Isolated offline bundle. No backend, live generation or account state.
import {readFileSync,writeFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createRequire} from 'node:module'
import {cases,example,row} from '../../deliverables/Sangram-07-09-Arena/preview/examples.mjs'
const {build}=createRequire(resolve('package.json'))('esbuild')
const read=p=>readFileSync(p,'utf8')
const items=cases.map((_,i)=>example(i))
const arena=read('src/pages/app/ArenaNewPage.jsx')
const header=arena.slice(arena.indexOf('<div className="aw-wave"'),arena.indexOf('<h1 id="aw-title"'))
if(!header.includes('sangram-logo')) throw Error('Arena header changed')
const source=`
import React from 'react'
import {createRoot} from 'react-dom/client'
import {HashRouter,Routes,Route,Link,Navigate,useLocation} from 'react-router-dom'
import {AuthProvider} from './src/context/AuthContext'
import {ToastProvider} from './src/context/ToastContext'
import {DashboardLayout} from './src/layouts/DashboardLayout'
import {ArenaViewPage} from './src/pages/app/ArenaViewPage'
import {HistoryPage} from './src/pages/app/HistoryPage'
import {SavedAnswersPage} from './src/pages/app/SavedAnswersPage'
import {StudioIcon} from './src/components/ArenaStudio'
import './src/styles/arenaWorkspace.css'
import './src/styles/global.css'
import './src/App.css'
import './src/styles/auth.css'
import './src/styles/dashboard.css'
import './src/styles/studio.css'
import './src/styles/review.css'

const examples=${JSON.stringify(items)}
const rows=${JSON.stringify(items.map(row))}
const saved=new Map()
function keep(b){
  const answer={id:b.id,battleId:b.id,question:b.question,finalAnswer:b.finalAnswer,fighters:b.fighters.map(f=>f.name)}
  saved.set(b.id,answer)
  return answer
}
keep(examples[2])
keep(examples[1])
window.fetch=async (url,options={})=>{
  const path=url.split('?')[0], id=path.split('/').at(-1)
  const method=options.method||'GET'
  const json=x=>Response.json(x)
  const page=items=>json({items,total:items.length,has_more:false,page:1})
  if(path==='/api/auth/config')return json({google_enabled:false,sms_enabled:false})
  if(path==='/api/users/me/profile')return json({id:'example',name:'Guest',email_verified:true,onboarding_completed:true})
  if(path==='/api/battles'&&method==='GET')return page(rows)
  if(path.startsWith('/api/battles/')&&method==='GET'){
    const b=examples.find(b=>b.id===id)
    if(b)return json(b)
  }
  if(path==='/api/saved'&&method==='GET')return page([...saved.values()].reverse())
  if(path==='/api/saved'&&method==='POST'){
    const b=examples.find(b=>b.id===JSON.parse(options.body).battleId)
    if(b)return json(keep(b))
  }
  if(method==='DELETE'&&path.startsWith('/api/saved/')&&saved.delete(id))return json({success:true,id})
  return Response.json({message:'This example is unavailable. Choose a debate from History.'},{status:404})
}
function Examples(){
  return <section className="aw-workspace" aria-labelledby="aw-title">
    <header>${header}
      <h1 id="aw-title">What should we debate?</h1>
      <p>Choose a sample decision to compare two perspectives.</p>
    </header>
    <div className="example-list">
      {examples.map(b=><Link key={b.id} to={'/app/arena/'+b.id}>
        <span>{b.topic}</span><strong>{b.question}</strong><StudioIcon name="arrow"/>
      </Link>)}
    </div>
    <footer>Prewritten examples · No live AI · Reload to reset saved answers</footer>
  </section>
}
function Workspace(){
  const {pathname}=useLocation()
  React.useLayoutEffect(()=>{window.scrollTo({top:0,behavior:'instant'})},[pathname])
  return <DashboardLayout/>
}
createRoot(document.getElementById('root')).render(
  <HashRouter><AuthProvider><ToastProvider><Routes>
    <Route path="/app" element={<Workspace/>}>
      <Route index element={<Navigate replace to="/app/arena"/>}/>
      <Route path="arena" element={<Examples/>}/>
      <Route path="arena/:id" element={<ArenaViewPage/>}/>
      <Route path="history" element={<HistoryPage/>}/>
      <Route path="saved" element={<SavedAnswersPage/>}/>
    </Route>
    <Route path="*" element={<Navigate replace to="/app/arena"/>}/>
  </Routes></ToastProvider></AuthProvider></HashRouter>)
`
const out=await build({
  stdin:{contents:source,resolveDir:process.cwd(),loader:'jsx'},
  bundle:true,write:false,minify:true,outdir:'offline',target:'es2022',
  define:{'process.env.NODE_ENV':'"production"','import.meta.env':'{}'},
  plugins:[{name:'preview-only',setup(builder){
    builder.onLoad({filter:/DashboardLayout\.jsx$/},({path})=>{
      const contents=read(path)
        .replace(/  \['dashboard',[\s\S]*?\n\]/,'\n]')
        .replace('href="/app"','href="/app/arena"')
        .replace(/<Link className="aw-new".*?<\/Link>/,'')
        .replace(/<Link className="aw-public".*?<\/Link>/,'')
        .replace(/<div className="aw-account">[\s\S]*?<\/div>/,'')
        .replace(/<span className="aw-beta">[\s\S]*?<\/Link>/,'<span className="aw-beta">Offline preview</span>')
      if(contents.includes('Sign out')||contents.includes('Billing')) throw Error('Review offline navigation')
      return {contents,loader:'jsx'}
    })
    builder.onLoad({filter:/ArenaViewPage\.jsx$/},({path})=>({loader:'jsx',contents:read(path)
      .replace('Saved to your account.', 'Saved until you reload this preview.')
      .replace('New debate</Link>', 'More examples</Link>')
      .replace(/\{`Edited by [^\n]+`\}/,'Prewritten example · No live AI')}))
    builder.onLoad({filter:/HistoryPage\.jsx$/},({path})=>({loader:'jsx',contents:read(path).replace('+ New battle','Examples')}))
  }}]
})
const logo='data:image/png;base64,'+readFileSync('public/sangram-logo.png').toString('base64')
const js=out.outputFiles.find(f=>f.path.endsWith('.js')).text.replaceAll('"/sangram-logo.png"','window.exampleLogo')
const css=out.outputFiles.find(f=>f.path.endsWith('.css')).text
if(/@import|url\(\s*['"]?https?:/i.test(css)) throw Error('Unexpected external stylesheet or asset')
const html=`<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sangram AI · Offline preview</title>
<style>${css}
.aw-top .aw-beta{display:flex}
.example-list{border:1px solid var(--aw-line);background:var(--aw-panel);border-radius:18px;padding:0 20px}
.example-list a{display:grid;grid-template-columns:106px 1fr 18px;gap:12px;align-items:center;text-align:left;padding:20px 0;color:var(--aw-text)}
.example-list a+a{border-top:1px solid var(--aw-line)}
.example-list a:is(:hover,:focus-visible),.example-list span{color:var(--aw-mint)}
.example-list span{font-size:13px}
.example-list strong{font-size:17px;font-weight:500}
.example-list svg{color:var(--aw-muted)}
@media(max-width:640px){
.example-list{padding:0 16px}
.example-list a{grid-template-columns:1fr 18px;padding:15px 0;gap:4px 8px}
.example-list strong{font-size:16px}
.example-list svg{grid-area:1/2/3/3}
}
</style></head><body><div id="root"></div><script>window.exampleLogo="${logo}";${js.replace(/<\/script/gi,'<\\/script')}</script></body></html>`
writeFileSync('../../deliverables/Sangram-07-09-Arena/preview/Open-Sangram.html',html)
console.log('Offline file bytes',Buffer.byteLength(html))
