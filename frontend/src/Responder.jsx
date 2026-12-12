import React from 'react'
import { ArrowRight, Navigation, CheckCircle } from 'lucide-react'
import { active } from './api'
import { Counts, Reports } from './Shared'
import RoadMap from './RoadMap'

const actions = { ASSIGNED:['EN_ROUTE','Start journey'], EN_ROUTE:['ON_SITE','Mark on site'], ON_SITE:['RESOLVED','Resolve incident'] }

export default function Responder({ data, save, busy }) {
  const job=data.reports.find(active)
  return <>
    <Counts items={[[ 'Active mission',job ? 1 : 0,Navigation],
      ['Completed',data.reports.filter(r=>r.status==='RESOLVED').length,CheckCircle]]}/>
    <div className={job ? 'split' : ''}>
      <Reports data={data} empty="Your team has no assignments yet." actions={r=>{
        if(!active(r))return null
        const [status,label]=actions[r.status]
        const blocked=r.status==='ASSIGNED' && !r.route
        return <div className="stack">
          {blocked && <p role="alert">No open route. Ask your coordinator to check closures.</p>}
          <button className="primary" disabled={busy || blocked}
            onClick={()=>save('/reports/'+r.id+'/status',{status},'Mission status updated.')}>
            {label}<ArrowRight size={16}/>
          </button>
        </div>
      }}/>
      {job && <div className="stack">
        <RoadMap data={data} selected={job.node_id} route={job.route}/>
        <small>Routes start at your team base. Travel times are simulated.</small>
      </div>}
    </div>
  </>
}
