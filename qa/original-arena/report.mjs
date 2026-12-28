import assert from 'node:assert/strict'
import {writeFileSync,readFileSync} from 'node:fs'
import {execFileSync as run} from 'node:child_process'
import {join} from 'node:path'
import {example} from '../../deliverables/Sangram-07-09-Arena/preview/examples.mjs'

function emit(name, bytes) {
  for(const chunk of bytes.toString('base64').match(/.{1,6000}/g)) console.log('FRAME',name,chunk)
}

const pdfFailures=[]
async function inspect(ctx,name) {
  try { await verifyPDF(ctx,name) }
  catch(error){ console.error('PDF inspection failed',name,error.message); pdfFailures.push(name) }
}
export function requireVerifiedPDFs(){
  assert.deepEqual(pdfFailures,[],'every PDF must pass inspection')
}

async function verifyPDF({session,command}, name) {
  const {data}=await command(session+'/goog/cdp/execute',{cmd:'Page.printToPDF',
    params:{preferCSSPageSize:true,printBackground:true,displayHeaderFooter:false}})
  const bytes=Buffer.from(data,'base64')
  const path=join(process.env.RUNNER_TEMP,name+'.pdf')
  writeFileSync(path,bytes)
  if(name==='decision') emit('pdf',bytes)
  const text=run('pdftotext',['-raw',path,'-'],{encoding:'utf8'})
  const pages=text.split('\f').filter(s=>s.trim())
  const normalized=pages.map(page=>page.replace(/^\s*\d+\s*\/\s*\d+\s+Sangram AI\s*/, '')).join(' ').replace(/\s+/g,' ').trim()
  console.log('Inspecting',name,pages.length,'pages',bytes.length,'bytes',normalized.slice(0,170))
  if(name==='decision'||name==='brief'||name==='long') {
    const prefix=join(process.env.RUNNER_TEMP,'page-'+name)
    run('pdftoppm',['-f','1','-singlefile','-scale-to','1150','-jpeg',path,prefix])
    emit(name+'Page',readFileSync(prefix+'.jpg'))
  }
  assert.ok(normalized.includes('Prewritten example'.toUpperCase()))
  assert.ok(normalized.includes('Recommendation'.toUpperCase()))
  assert.doesNotMatch(normalized,/Save answer|View round|Offline preview|localhost|127\.0\.0\.1|file:\/|Print \/ PDF|Recent battles|Close report/)
  assert.ok(pages.every(s=>s.trim().length>40),'unexpected empty page')
  const bbox=run('pdftotext',['-bbox',path,'-'],{encoding:'utf8'})
  const metrics=bbox.match(/<page width="([\d.]+)" height="([\d.]+)"/)
  assert.ok(Math.abs(Number(metrics[1])-595)<2 && Math.abs(Number(metrics[2])-842)<2,'A4 paper')
  const words=[...bbox.matchAll(/<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)"/g)]
  assert.ok(words.length>10 && words.every(w=>+w[1]>5 && +w[3]<590 && +w[2]>5 && +w[4]<841),'printable bounds')
  if(name==='long'){
    assert.ok(pages.length>1)
    assert.match(normalized,/No reply recorded/)
    assert.match(normalized,/Unassigned replies/)
    assert.match(normalized,/LASTPARAGRAPH/)
    assert.equal((normalized.match(/Test passage/g)||[]).length,78)
  }else{
    const b=example(0)
    assert.equal(pages.length,1)
    assert.ok(normalized.includes(b.question))
    assert.ok(normalized.includes(b.finalAnswer),normalized.slice(0,500))
    for(const m of b.messages) {
      const included=name==='decision'||m.round===4
      assert.equal(normalized.includes(m.text),included,'expected text for '+m.id)
    }
  }
  console.log('PASS PDF',name,pages.length,'A4 pages, content, printable bounds and no workspace chrome')
}

async function open(ctx){
  await ctx.click('.dr-trigger')
  await ctx.wait('report modal',"document.querySelector('.dr-dialog[open] .dr-paper')")
  assert.equal(await ctx.execute("return document.querySelector('.dr-dialog').contains(document.activeElement)"),true)
  assert.equal(await ctx.execute("return [...document.querySelectorAll('.dr-dialog,.dr-scroll,.dr-dialog .dr-paper')].every(el=>el.scrollWidth<=el.clientWidth+1)"),true)
  await ctx.checkLayout(ctx.width)
}

export async function report(ctx){
  const {wait,execute,click,width,capture,command,session}=ctx
  const originalTitle=await execute('return document.title')
  await open(ctx)
  const rows=()=>execute("return [...document.querySelectorAll('.dr-dialog [data-reply]')].map(el=>[el.dataset.reply,el.textContent]).sort()")
  const expected=example(0).messages.map(m=>[m.id,m.text]).sort()
  assert.deepEqual(await rows(),expected)
  await capture('report')
  await execute('window.originalPrint=window.print;window.testPrint=0;window.print=()=>{window.testPrint++}')
  await click('.dr-print')
  assert.equal(await execute('window.print=window.originalPrint;return window.testPrint'),1)
  if(width===1440)await inspect(ctx,'decision')
  await click('.dr-options input')
  await wait('brief',"document.querySelectorAll('.dr-dialog [data-reply]').length===2")
  assert.deepEqual(await rows(),expected.slice(-2))
  if(width===390)await inspect(ctx,'brief')
  await command(session+'/actions',{actions:[{type:'key',id:'reportkeys',actions:[
    {type:'keyDown',value:'\uE00C'},{type:'keyUp',value:'\uE00C'}]}]})
  await wait('dialog dismissed',"!document.querySelector('.dr-dialog,.dr-output')")
  assert.equal(await execute('return document.title'),originalTitle)
  assert.equal(await execute("return document.activeElement.matches('.dr-trigger')"),true)
  await open(ctx)
  assert.deepEqual(await rows(),expected)
  await click('.dr-close')
  await wait('report closed',"!document.querySelector('.dr-dialog,.dr-output')")
  console.log('PASS report',width,'all eight sources, final two, print invocation, Escape, focus, reopen, close')
}

export async function longReport(ctx){
  const {go,preview,wait,execute,click,width}=ctx
  const b=example(1)
  b.messages=b.messages.filter(m=>m.id!==b.id+'-4A').reverse()
  b.messages[0].text='Test passage for wrapping and page flow. Every sentence must survive export. '.repeat(78)+'LASTPARAGRAPH'
  b.messages[1].speaker='unknown'
  b.messages[1].text='<img src=x onerror="alert(1)"> This is literal text.'
  b.messages[2].text='w'.repeat(520)
  preview.battles.set(b.id,{finished:true,completed:b})
  const count=preview.calls.length
  await go('/app/arena/'+b.id)
  await wait('long report source',"document.querySelector('.dr-trigger')")
  await open(ctx)
  assert.equal(await execute("return document.querySelectorAll('.dr-dialog [data-reply]').length"),7)
  assert.equal(await execute("return document.querySelectorAll('.dr-dialog .dr-empty').length"),2)
  assert.equal(await execute("return document.querySelectorAll('.dr-dialog img').length"),0)
  assert.equal(await execute("return document.querySelector('.dr-dialog .dr-extra').innerText.includes('<img')"),true)
  if(width===1024)await inspect(ctx,'long')
  await click('.dr-close')
  assert.equal(preview.calls.length,count)
  console.log('PASS report edge',width,'reordered, missing, unknown, literal markup, unbroken text, no writes')
}
