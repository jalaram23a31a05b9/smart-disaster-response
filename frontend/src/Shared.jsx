import React, { useState } from 'react'
import { Waves, Flame, HeartPulse, CloudLightning, Search, Clock3 } from 'lucide-react'
import { date, place, statusName, ticket } from './api'

const icons = { Flood: Waves, Fire: Flame, Medical: HeartPulse, Storm: CloudLightning }
export function Badge({ value }) {
  return <span className={'badge '+value}>{statusName[value] || value}</span>
}

export function Counts({ items }) {
  return <div className="counts">{items.map(([name,number,Icon])=>
    <div className="count" key={name}>
      <span><Icon size={18}/>{name}</span><strong>{number}</strong>
    </div>)}</div>
}

export function Picker({ data, value, change, label='Location' }) {
  return <label>{label}<select value={value} onChange={e=>change(+e.target.value)}>
    {data.nodes.map(n=><option key={n.id} value={n.id}>{n.name}</option>)}
  </select></label>
}

export function History({ report }) {
  return <details className="history"><summary><Clock3 size={15}/> Status history ({report.history.length})</summary>
    <ol>{report.history.map(e=><li key={e.status}>
      <strong>{statusName[e.status]}</strong> {e.note && '· '+e.note}
      <small>{date(e.at)} · {e.role}</small>
    </li>)}</ol>
  </details>
}

export function Summary({ report:r, data, rank }) {
  const Icon = icons[r.category]
  return <div className="summary">
    <span className={'symbol '+r.category}><Icon size={21}/></span>
    <div><div className="line wrap"><strong>{r.category} in {place(data,r.node_id)}</strong>
      <Badge value={r.severity || r.reported}/></div>
      <small>{rank ? '#'+rank+' · ' : ''}{ticket(r.id)} · {r.people} affected · {date(r.created_at)}</small>
    </div>
  </div>
}

export function Reports({ data, actions, empty='No reports yet.' }) {
  const [search,setSearch]=useState(''), [status,setStatus]=useState('')
  const rows=data.reports.filter(r=>(!status || r.status===status) &&
    [ticket(r.id),r.category,place(data,r.node_id),r.description,r.team].join(' ')
      .toLowerCase().includes(search.toLowerCase().trim()))
  return <section className="panel">
    <div className="filters">
      <label className="search"><Search size={17}/><input aria-label="Search reports"
        placeholder="Search by ID, location or category" value={search} onChange={e=>setSearch(e.target.value)}/></label>
      <select aria-label="Filter status" value={status} onChange={e=>setStatus(e.target.value)}>
        <option value="">All statuses</option>
        {Object.entries(statusName).map(([key,text])=><option key={key} value={key}>{text}</option>)}
      </select>
    </div>
    {!rows.length && <p className="empty">{data.reports.length ? 'No matching reports.' : empty}</p>}
    {rows.map(r=><article key={r.id} className="report">
      <div className="line between wrap"><Summary data={data} report={r}/><Badge value={r.status}/></div>
      <p>{r.description}</p>
      {r.team && <p>Assigned team <b>{r.team}</b></p>}
      {actions?.(r)}
      <History report={r}/>
    </article>)}
  </section>
}
