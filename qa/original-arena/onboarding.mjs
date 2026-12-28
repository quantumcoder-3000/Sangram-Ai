import assert from 'node:assert/strict'

// State is discarded after every width. No account store, session, mail or provider.
export function makeFixture(base) {
  let user = null
  const calls = []
  const expected = [
    'POST /api/auth/register',
    'POST /api/auth/verify-email',
    'POST /api/auth/verify-email',
    'PUT /api/users/me/onboarding',
    'PUT /api/users/me/onboarding'
  ]
  return {
    get profile() { return user },
    async reply(req, res, path, reject) {
      const call = req.method+' '+path
      if (call !== expected[calls.length]) return reject()
      let data, raw = ''
      for await (const chunk of req) raw += chunk
      try { data = JSON.parse(raw) } catch { return reject() }
      calls.push(call)
      const answer = (body, status=200) =>
        res.writeHead(status,{'Content-Type':'application/json'}).end(JSON.stringify(body))
      switch(calls.length) {
        case 1:
          if (data.email !== base.email || data.name !== base.name || !data.password) return reject()
          user = {...base, email_verified:false, onboarding_completed:false}
          return answer(user)
        case 2:
          if (data.code !== '111111') return reject()
          return answer({verified:false})
        case 3:
          if (data.code !== '222222') return reject()
          user = {...user, email_verified:true}
          return answer({verified:true})
        case 4:
        case 5:
          if (!user.email_verified || !data.occupation || data.models?.join() !== 'gemma,nemotron_lightning'
              || data.archetype !== 'one') return reject()
          if (calls.length===4) return answer({message:'Simulated temporary error'},503)
          user = {...user, onboarding_completed:true, preferences:{
            default_models:data.models, default_archetype:data.archetype
          }}
          return answer(user)
      }
    },
    verify() {
      assert.deepEqual(calls,expected)
      assert.ok(user?.onboarding_completed)
    }
  }
}

export async function journey({go,wait,execute,click,command,session,checkLayout,width,height,fixture,manual}) {
  const submit = 'form button[type=submit]'
  const code = '#verification-code'
  async function type(selector,text,index=0) {
    const matches = await command(session+'/elements',{using:'css selector',value:selector})
    assert.ok(matches[index],'missing '+selector)
    const url = session+'/element/'+matches[index]['element-6066-11e4-a52e-4f735466cecf']
    await command(url+'/clear',{})
    await command(url+'/value',{text})
  }
  async function route(path, selector) {
    await wait(path,'location.pathname==='+JSON.stringify(path)+' && document.querySelector('+JSON.stringify(selector)+')!==null')
    assert.equal(await execute('return location.search+location.hash'),'','draft leaked into redirect URL')
    await checkLayout(width)
  }
  async function step(n) {
    await route('/onboarding','.aw-setup')
    await wait('step '+n,'document.activeElement===document.querySelector(".aw-setup h1") && document.querySelector(".aw-step").textContent==="Step '+n+' of 3"')
  }
  const question = 'Library or garden? A & B + 20%'
  const context = 'Test draft #1 / पुस्तकालय'
  const draft = new URLSearchParams({q:question,context,m1:'nemotron_lightning',m2:'gemma',a1:'two',a2:'one'})
  await go(manual ? '/task-6' : '/app/arena/new?'+draft)
  await route('/auth/login','a.auth-action-link')
  await click('a.auth-action-link')
  await route('/auth/signup','.auth-form')
  await type('form input[type=text]','Example')
  await type('form input[type=email]','test@example.org')
  for (const i of [0,1]) await type('form input[type=password]','FixtureOnly!2026',i)
  await click('.checkbox-label input[type=checkbox]')
  await click(submit)
  await route('/auth/verify-email',code)
  await type(code,'11111')
  assert.ok(await execute("return document.querySelector('.verify-form button[type=submit]').disabled"))
  await type(code,'111111')
  await click(submit)
  await wait('incorrect code stays on verification',"location.pathname==='/auth/verify-email' && document.querySelector('.verify-form [role=alert]')?.innerText.includes('Email not verified')")
  await type(code,'222222')
  await click(submit)
  await step(1)
  assert.equal(await execute("return document.querySelector('.aw-setup [role=status]')?.innerText"),'Email verified successfully.')
  await click(submit)
  await step(2)
  await wait('model selectors',"document.querySelectorAll('.aw-model select').length===2")
  await click(submit)
  await step(3)
  await click(submit)
  if (!manual) {
    await wait('temporary error retained step',"location.pathname==='/onboarding' && document.querySelector('.aw-warning')?.innerText.includes('Could not save')")
    assert.equal(await execute("return document.querySelector('.aw-setup input:checked').value"),'one')
    await click(submit)
  }
  await route('/app/arena/new','#prompt-input')
  await wait('restored editor',"document.querySelector('.aw-primary')?.disabled===false")
  assert.deepEqual(await execute("return ['#prompt-input','#context-input','#debate-model-a','#debate-model-b','#debate-lens-a','#debate-lens-b'].map(s=>document.querySelector(s).value)"),
    manual ? ['Should we plant trees?','School garden','nemotron_lightning','gemma','one','two'] :
      [question,context,'nemotron_lightning','gemma','two','one'])
  assert.equal(await execute("return document.body.innerText.includes('Email verified successfully.')"),false)
  // Check the actual hit target at three locations without creating a battle.
  const hits = await execute("const b=document.querySelector('.aw-actions .aw-primary');"+
    "b.scrollIntoView({block:'center',behavior:'instant'});const r=b.getBoundingClientRect();"+
    "return [0.2,0.5,0.8].map(x=>b.contains(document.elementFromPoint(r.left+x*r.width,r.top+r.height/2)))")
  assert.deepEqual(hits,[true,true,true],'Start battle covered')
  await checkLayout(width)
  fixture.verify()
  console.log(manual?'PASS preview':'PASS onboarding',width,height,'short code blocked, wrong code rejected, inline notice, step focus,',manual?'normal save':'503 retry','draft restored, 3/3 button hits')
}
