import assert from 'node:assert/strict'

export async function exercise({go,wait,execute,click,preview,width,checkLayout}) {
  await go('/task-7')
  await wait('example draft',"document.querySelector('.aw-primary')?.disabled===false")
  const start=()=>click('button.aw-primary')
  const expected=['Live debates are paused','Check your battle','Free beta limit reached','Start not confirmed']
  preview.failures.push(403,422,429,503)
  for(const [index,message] of expected.entries()){
    await start()
    await wait(message,"document.querySelector('.aw-warning strong')?.textContent==="+JSON.stringify(message))
    assert.equal(await execute("return document.querySelector('#prompt-input').value"),'Should Luma open a library?')
    assert.equal(preview.attempts.length,index+1)
    assert.equal(preview.battles.size,index===3?1:0)
    if(index===1){
      await click('.aw-swap')
      assert.equal(await execute("return !!document.querySelector('.aw-warning')"),false)
      assert.equal(await execute("return document.querySelector('.aw-primary').textContent.trim()"),'Start battle')
    }
  }
  await start()
  await wait('recommendation',"document.querySelector('.verdict-text-box p')?.textContent.includes('courtyard garden')")
  const [a,b,c,d,e]=preview.attempts
  assert.equal(preview.attempts.length,5)
  assert.ok(a && c && a!==c)
  assert.ok(a===b && c===d && d===e)
  assert.equal(preview.battles.size,1)
  await click('details summary')
  await wait('rounds',"document.querySelectorAll('.stage-step-btn').length===4")
  for (let i=1;i<=4;i++) {
    await click('.stage-step-btn:nth-child('+i+')')
    await wait('round '+i,"document.querySelector('#studio-round-title').textContent.startsWith('Round "+i+" ')")
    assert.equal(await execute("return document.querySelectorAll('.debate-round-box').length"),2)
  }
  console.log('PASS Task 7',width,'403 422 429 503, changed draft gets new ID, retry reused ID, one simulated battle, four rounds')

  await go('/app/history')
  await wait('created battle in history',"document.querySelector('.history-item-title a')?.pathname==='/app/arena/sample-1'")
  await go('/task-8')
  await wait('first history page',"document.querySelectorAll('.history-row-item').length===50")
  preview.faults.add('/api/battles:2')
  async function search(selector,value) {
    await execute("const el=document.querySelector(arguments[0]);Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,arguments[1]);el.dispatchEvent(new Event('input',{bubbles:true}))",selector,value)
  }
  const filter='.history-page-view input'
  await search(filter,'COURTYARD')
  await wait('history retry',"document.querySelector('.history-clean-list [role=alert]')")
  assert.equal(await execute("return Boolean(document.querySelector('.history-clean-list .empty-panel'))"),false)
  await click('.history-clean-list > button')
  await wait('older match',"document.querySelector('.history-item-title a')?.pathname==='/app/arena/sample-1001'")
  assert.deepEqual(preview.pageRequests,['/api/battles:1','/api/battles:2','/api/battles:2'])
  await click('.tag-filter-pills button:last-child')
  await wait('failed filter',"document.querySelector('.history-clean-list .empty-panel')")
  await click('.tag-filter-pills button:first-child')
  await search(filter,'')
  await wait('all history records',"document.querySelectorAll('.history-row-item').length===53")
  await search(filter,'courtyard')
  await wait('only archived battle',"document.querySelectorAll('.history-row-item').length===1")
  await click('.history-item-title a')
  await wait('reopened history',"document.querySelector('.war-room-heading')?.textContent.includes('Courtyard archive')")
  assert.equal(preview.attempts.length,0)
  console.log('PASS Task 8',width,'53 rows, page two retry, case-insensitive search, status and reopen, zero starts')
}
