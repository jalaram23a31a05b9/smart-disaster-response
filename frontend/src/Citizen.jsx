import React, { useState } from 'react'
import { Send, ClipboardList, CheckCircle, Radio } from 'lucide-react'
import { levels, active, ticket } from './api'
import { Counts, Picker, Reports } from './Shared'
import RoadMap from './RoadMap'

export default function Citizen({ data, save, busy, page, go }) {
  const [node, setNode]=useState(6)
  const [tracking, setTracking]=useState(null)
  async function submit(e) {
    e.preventDefault()
    const form=new FormData(e.currentTarget)
    const result=await save('/reports', { ...Object.fromEntries(form), node_id:node, people:+form.get('people') },
      'Your report was submitted.')
    if(result){setTracking(result.id);go('My reports')}
  }
  if(page==='New report') return <form onSubmit={submit} className="split">
    <section className="panel stack">
      <h2>Report an incident</h2>
      <p>Use fictional details only. This exercise does not contact emergency services.</p>
      <div className="pair">
        <label>Category<select name="category">{['Flood','Fire','Medical','Storm'].map(s=><option key={s}>{s}</option>)}</select></label>
        <label>Severity<select name="reported" defaultValue="High">{levels.map(s=><option key={s}>{s}</option>)}</select></label>
      </div>
      <div className="pair">
        <Picker data={data} value={node} change={setNode}/>
        <label>People affected<input type="number" min="1" max="100000" name="people" defaultValue="1" required/></label>
      </div>
      <label>Description<textarea name="description" placeholder="Describe the incident and its location" minLength={5} maxLength={500} required/></label>
      <button className="primary" disabled={busy}><Send size={16}/> Submit report</button>
    </section>
    <RoadMap data={data} selected={node} onSelect={setNode}/>
  </form>
  return <>
    {tracking && <div className="notice">Your tracking ID is <strong>{ticket(tracking)}</strong>. Follow updates below.</div>}
    <Counts items={[[ 'My reports',data.reports.length,ClipboardList],['Team assigned',data.reports.filter(active).length,Radio],
      ['Resolved',data.reports.filter(r=>r.status==='RESOLVED').length,CheckCircle]]}/>
    <Reports data={data} empty="Use New report to submit your first incident."/>
  </>
}
