import assert from 'node:assert/strict'
import {example} from '../../deliverables/Sangram-07-09-Arena/preview/examples.mjs'

export async function compare({wait,execute,click,width,checkLayout,capture}) {
  const messages=example(0).messages
  const rows=()=>execute("return [...document.querySelectorAll('[data-source-id]')].map(el=>[el.dataset.sourceId,el.closest('.position').dataset.side,el.querySelector('p').textContent])")
  const expected=messages=>messages.map(m=>[m.id,m.speaker,m.text])
  await wait('two final positions',"document.querySelectorAll('.position').length===2")
  assert.deepEqual(await rows(),expected(messages.slice(-2)))
  await checkLayout(width)
  await click('.compare-toggle')
  await wait('all positions',"document.querySelectorAll('.position').length===8")
  assert.deepEqual(await rows(),expected(messages))
  await execute("document.querySelector('.argument-comparison').scrollIntoView({block:'start',behavior:'instant'})")
  await capture('rounds')
  await checkLayout(width)
  const pair=await execute("return [...document.querySelectorAll('.compare-round:first-child .position')].map(el=>{const r=el.getBoundingClientRect();return [r.x,r.y,r.bottom,r.right]})")
  assert.ok(width>700?pair[0][1]===pair[1][1] && pair[0][3]<=pair[1][0]:pair[0][2]<=pair[1][1])
  for (const side of ['A','B']) {
    await click('[data-choice='+side+']')
    await wait('single side',"document.querySelectorAll('.position').length===4")
    assert.deepEqual(await rows(),expected(messages.filter(m=>m.speaker===side)))
    await checkLayout(width)
  }
  await click('[data-choice=Both]')
  for (const n of [2,4,1,3]) {
    const jump='.compare-round:nth-child('+n+') .compare-stage button'
    await click(jump)
    await wait('round focus',"document.querySelector('details').open && document.activeElement.matches('.stage-step-btn[aria-pressed=true]')")
    assert.deepEqual(await execute("return [...document.querySelectorAll('.debate-round-box')].map(el=>[el.dataset.messageId,el.dataset.speaker,el.querySelector('.round-speech-text').textContent])"),expected(messages.filter(m=>m.round===n)))
    await checkLayout(width)
    await click('.compare-return')
    assert.equal(await execute("return document.activeElement===document.querySelector(arguments[0])",jump),true)
  }
  await click('.compare-toggle')
  assert.deepEqual(await rows(),expected(messages.slice(-2)))
  console.log('PASS comparison',width,'eight IDs, verbatim text and sides, both filters, layout, each transcript jump and return focus')
}

export async function incomplete({preview,go,wait,click,execute,checkLayout,width}) {
  // Inject only into the loopback fixture and navigate directly to its stored result.
  const sample=example(0)
  const long='Long reply '+('x'.repeat(700))+' end'
  sample.messages=sample.messages.filter(m=>m.id!==sample.id+'-4A').reverse()
  sample.messages[0].text=long
  sample.messages[1].speaker='unknown'
  preview.battles.set(sample.id,{finished:true,completed:sample})
  const count=preview.calls.length
  await go('/app/arena/'+sample.id)
  await wait('missing side',"document.querySelector('[data-side=A] .position-missing')")
  assert.equal(await execute("return document.querySelector('[data-side=B] p').innerText.endsWith('…')"),true)
  await click('.position button')
  assert.equal(await execute("return document.querySelector('[data-side=B] p').textContent"),long)
  await checkLayout(width)
  await click('.position button')
  await click('.compare-toggle')
  await wait('reshuffled messages',"document.querySelectorAll('.position').length===8")
  assert.deepEqual(await execute("return [...document.querySelectorAll('[data-source-id]')].map(el=>el.dataset.sourceId)"),
    sample.messages.filter(m=>m.speaker!=='unknown').reverse().map(m=>m.id))
  assert.equal(await execute("return document.querySelectorAll('.position .position-missing').length"),2)
  await checkLayout(width)
  assert.equal(preview.calls.length,count)
  console.log('PASS incomplete',width,'missing A, unknown speaker, reversed messages, long reply expand and collapse, no writes')
}
