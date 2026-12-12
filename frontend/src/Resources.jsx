import React, { useState } from 'react'
import { PackagePlus } from 'lucide-react'
import { place, ticket, date, active } from './api'

export default function Resources({data,save,busy}) {
  const [item,select]=useState(data.stock[0].id), [kind,setKind]=useState('ISSUE')
  const [filter,setFilter]=useState(false)
  const stock=data.stock.find(s=>s.id===item)
  function outstanding(id) {
    return data.movements.filter(m=>m.incident_id===id && m.stock_id===item)
      .reduce((n,m)=>n+(m.kind==='ISSUE' ? m.quantity : -m.quantity),0)
  }
  const reports=data.reports.filter(r=>kind==='RETURN' ? outstanding(r.id)>0 : r.status==='VERIFIED' || active(r))
  async function submit(e) {
    e.preventDefault()
    const form=e.currentTarget, input=new FormData(form)
    const body={kind,quantity:+input.get('quantity')}
    if(kind!=='RESTOCK')body.incident_id=+input.get('incident')
    if(await save('/stock/'+item+'/movements',body,'Inventory updated.'))form.reset()
  }
  return <div className="stack">
    <div className="split">
      <section className="panel flush">
        <div className="intro"><h2>Stock by depot</h2><p>Select an item to record a movement.</p></div>
        {data.stock.map(s=><button className="job" key={s.id} aria-pressed={item===s.id} onClick={()=>select(s.id)}>
          <div><strong>{s.item}</strong><small>{place(data,s.node_id)}</small></div>
          <span className={'badge '+(s.quantity<=s.threshold ? 'High' : 'Low')}>
            {s.quantity<=s.threshold ? 'Low · ' : ''}{s.quantity} units
          </span>
        </button>)}
      </section>
      <form className="panel stack" onSubmit={submit}>
        <h2>{stock.item} · {place(data,stock.node_id)}</h2>
        <label>Movement<select value={kind} onChange={e=>setKind(e.target.value)}>
          <option value="ISSUE">Issue to incident</option><option value="RETURN">Record return</option>
          <option value="RESTOCK">Restock</option>
        </select></label>
        {kind!=='RESTOCK' && <label>Incident<select name="incident" key={kind+item} required defaultValue="">
          <option value="" disabled>{reports.length ? 'Choose incident' : 'No eligible incidents'}</option>
          {reports.map(r=><option key={r.id} value={r.id}>{ticket(r.id)} · {r.category} in {place(data,r.node_id)}
            {kind==='RETURN' ? ' · '+outstanding(r.id)+' due' : ''}</option>)}
        </select></label>}
        <label>Quantity<input type="number" name="quantity" required min="1" max="100000" defaultValue="1"/></label>
        <button className="primary" disabled={busy || (kind!=='RESTOCK' && !reports.length)}>
          <PackagePlus size={17}/> Record movement</button>
      </form>
    </div>
    <section className="panel">
      <div className="line between wrap"><h2>Movement history</h2>
        <button aria-pressed={filter} onClick={()=>setFilter(!filter)}>{filter ? 'Show all items' : 'Selected item only'}</button>
      </div>
      <div className="scroll"><table><thead><tr>{['When','Item','Depot','Action','Units','Incident','By'].map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{data.movements.filter(m=>!filter || m.stock_id===item).map(m=>{
          const s=data.stock.find(x=>x.id===m.stock_id)
          return <tr key={m.id}><td>{date(m.at)}</td><td>{s.item}</td><td>{place(data,s.node_id)}</td>
            <td>{m.kind}</td><td>{m.kind==='ISSUE' ? '−' : '+'}{m.quantity}</td>
            <td>{m.incident_id ? ticket(m.incident_id) : '—'}</td><td>{m.username}</td></tr>
        })}</tbody>
      </table></div>
    </section>
  </div>
}
