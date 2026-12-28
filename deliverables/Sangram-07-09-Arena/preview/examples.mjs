// Handwritten examples for the two preview formats. No provider or account.
import { fixture } from './sample.mjs'

export const cases = [
  ['Product', 'Should we launch to everyone on Friday?',
    'Invite 50 teams on Tuesday. Expand after two days if every team can finish setup and support can resolve new issues the same day. Keep the previous version available for rollback.',
    'A public launch gets us real feedback before our next sprint.',
    'A Friday release leaves one person on call for the entire weekend.',
    'We can limit the release to teams already waiting for an invite.',
    'Even a small group can hit the same setup bug at once.',
    'A guided first session will show us exactly where setup breaks.',
    'Guided sessions can hide problems. Watch some teams try it alone.',
    'Invite 50 teams and track unassisted setup completion.',
    'Start on Tuesday with support available and a rollback plan.'],
  ['Engineering', 'Do we build search or use a hosted service?',
    'Start with the database search we already have. Compare it with a hosted service on 100 representative queries before adding a second system.',
    'Database search keeps permissions close to the records.',
    'Hosted search handles typos and ranking out of the box.',
    'Our most common searches use exact project names.',
    'Search logs miss people who gave up after a spelling mistake.',
    'Include misspellings and shorthand in the test set.',
    'Also check whether private results stay hidden after a permission change.',
    'Keep one system if it passes the query test.',
    'Compare relevance and permission updates before choosing.'],
  ['Research', 'Can five interviews guide the next release?',
    'Use five interviews to find friction, then check the most common problem against product data. Avoid estimating how many users share it from five conversations.',
    'Watching five people work is enough to surface repeated obstacles.',
    'Our volunteers are experienced users. Beginners may struggle elsewhere.',
    'Recruit two people who abandoned setup.',
    'People who left are also the hardest to recruit.',
    'Offer a brief screen share instead of a full interview.',
    'A live guide can change how a new user behaves.',
    'Observe silently and ask questions after the task.',
    'Use funnel data to estimate how widespread the issue is.'],
  ['Learning', 'Should our study group meet daily or weekly?',
    'Meet weekly for a worked problem. Use a short daily check-in only in the week before the exam, then review attendance.',
    'Daily practice makes it easier to remember unfamiliar methods.',
    'A daily meeting conflicts with labs and travel.',
    'A ten-minute check-in can fit between classes.',
    'Some students need time to work through a problem alone.',
    'Send the problem in advance and let everyone post one step.',
    'Too many messages can make the important parts hard to find.',
    'Try short check-ins before the exam.',
    'Keep a weekly session for deeper discussion.'],
  ['Community', 'Courtyard archive · Should Luma open a library?', 'Open a reading room with a courtyard garden.']
]

export function example(index) {
  const [topic,question,finalAnswer,...lines] = cases[index]
  const id='sample-'+(1001+cases.length-1-index)
  const {completed:b} = fixture(id)
  const roles=['Analyst','Skeptic']
  b.fighters.forEach((fighter,i)=>Object.assign(fighter,{name:roles[i],provider:'Example',modelLabel:roles[i],modelId:roles[i]}))
  b.messages.forEach((message,i)=>{
    const role=roles[i%2]
    Object.assign(message,{modelId:role,modelName:role,provider:'Example',modelLabel:role})
    if(lines.length) {
      message.text=lines[i]
      message.challenges=i<2?null:lines[i%2?i-3:i-1]
    }
  })
  const date='2026-12-'+(28-index)+'T12:00:00Z'
  return {...b,question,finalAnswer,topic,date,insights:{a:b.messages[6].text,b:b.messages[7].text}}
}
export function row(b) {
  return {id:b.id,title:b.question,date:b.date,topic:b.topic,status:b.status,
    models:b.fighters.map(f=>f.name),summary:b.finalAnswer}
}
