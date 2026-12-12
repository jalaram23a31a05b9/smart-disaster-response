import React, { useState } from 'react'
import { ClipboardList, ListOrdered, Truck, Users, ArrowRight, Route, TriangleAlert } from 'lucide-react'
import { levels, place, ticket, active, date } from './api'
import { Counts, Picker, Reports, Summary, History } from './Shared'
import Resources from './Resources'
import RoadMap from './RoadMap'

function Review({ report, save, busy }) {
  const [level,setLevel]=useState(report.reported), [reject,setReject]=useState(false)
  const path='/reports/'+report.id
  if(report.status!=='REPORTED')return null
  if(reject)return <form className="line wrap" onSubmit={e=>{
    e.preventDefault()
    save(path+'/reject',{reason:new FormData(e.currentTarget).get('reason')},'Report rejected.')
  }}>
    <input name="reason" aria-label="Reason" placeholder="Reason for rejection" minLength={3} maxLength={240} required/>
    <button disabled={busy} className="danger">Reject report</button>
    <button type="button" onClick={()=>setReject(false)}>Cancel</button>
  </form>
  return <div className="line wrap">
    <select aria-label={'Confirm severity for '+ticket(report.id)} value={level} onChange={e=>setLevel(e.target.value)}>
      {levels.map(s=><option key={s}>{s}</option>)}
    </select>
    <button disabled={busy} className="primary" onClick={()=>save(path+'/verify',{severity:level},'Verified and added to the queue.')}>Verify severity</button>
    <button disabled={busy} onClick={()=>setReject(true)}>Reject</button>
  </div>
}

function Queue({ data, busy, save }) {
  const [selected,select]=useState(null)
  const queue=data.queue.map(id=>data.reports.find(r=>r.id===id))
  const current=queue.find(r=>r.id===selected) || queue[0]
  const plan=current?.route
  const team=data.teams.find(t=>t.id===plan?.team_id)
  return <div className="split queue">
    <section className="panel flush">
      <div className="intro">
        <h2>Priority queue</h2>
        <p>Confirmed severity first, then people affected, oldest report and lowest ID.</p>
      </div>
      {queue.map((r,i)=><button key={r.id} className="job" aria-pressed={current.id===r.id} onClick={()=>select(r.id)}>
        <Summary report={r} data={data} rank={i+1}/><ArrowRight size={17}/>
      </button>)}
      {!current && <p className="empty">The queue is clear. Verify a report to add it here.</p>}
    </section>
    <section className="stack">
      {current && <div className="panel stack compact">
        <div className="line between wrap"><h2>{ticket(current.id)} · {place(data,current.node_id)}</h2>
          <small>{date(current.created_at)}</small></div>
        <p>{current.description}</p>
        {team ? <>
          <div className="line between wrap"><strong className="line"><Truck size={18}/> Team {team.name}</strong>
            <small>{place(data,team.base)} · {plan.minutes} min</small></div>
          <button className="primary" disabled={busy} onClick={()=>save('/reports/'+current.id+'/assign',plan,
            'Team '+team.name+' assigned to '+ticket(current.id)+'.')}>Confirm assignment <ArrowRight size={16}/></button>
        </> : <div className="warning"><TriangleAlert size={18}/> No reachable team. Check road closures and team availability.</div>}
        <History report={current}/>
      </div>}
      <RoadMap data={data} selected={current?.node_id} route={plan}/>
    </section>
  </div>
}

function Network({ data, save, busy }) {
  return <div className="split">
    <section className="stack">
      <div className="panel stack">
        <h2>Team availability</h2>
        {data.teams.map(t=><div className="team" key={t.id}>
          <div className="line between">
            <div><strong>{t.name}</strong><small>{t.skills.join(' · ')}</small></div>
            <button disabled={t.busy || busy} onClick={()=>save('/teams/'+t.id,{base:t.base,active:!t.active},'Duty updated.','PATCH')}>
              {t.busy ? 'On mission' : t.active ? 'Take off duty' : 'Put on duty'}
            </button>
          </div>
          <fieldset disabled={t.busy || busy}><Picker label={t.name+' base'} data={data} value={t.base}
            change={base=>save('/teams/'+t.id,{active:t.active,base},'Team base updated.','PATCH')}/></fieldset>
        </div>)}
      </div>
      <RoadMap data={data}/>
    </section>
    <section className="panel stack compact">
      <h2 className="line"><Route size={20}/> Road closures</h2>
      <p>Blocking a road updates every route from a team base.</p>
      {data.roads.map(r=><div className="line between road" key={r.id}>
        <div><strong>{place(data,r.a)} – {place(data,r.b)}</strong>
          <small>{r.blocked ? 'Blocked' : 'Open'} · {r.minutes} min</small></div>
        <button disabled={busy} className={r.blocked ? 'danger' : ''} onClick={()=>save('/roads/'+r.id,
          {blocked:!r.blocked},r.blocked ? 'Road reopened.' : 'Road blocked.','PATCH')}>{r.blocked ? 'Reopen' : 'Block'}</button>
      </div>)}
    </section>
  </div>
}

export default function Coordinator(props) {
  const { data, page }=props
  return <>
    <Counts items={[
      ['Awaiting review', data.reports.filter(r=>r.status==='REPORTED').length, ClipboardList],
      ['In queue', data.queue.length, ListOrdered],
      ['Active missions', data.reports.filter(active).length, Truck],
      ['Teams ready', data.teams.filter(t=>t.active && !t.busy).length, Users],
    ]}/>
    {page==='Dispatch' && <Queue {...props}/>}
    {page==='Reports' && <Reports data={data} actions={r=><Review {...props} report={r}/>}/>}
    {page==='Teams & roads' && <Network {...props}/>}
    {page==='Supplies' && <Resources {...props}/>}
  </>
}
