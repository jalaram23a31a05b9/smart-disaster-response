import React from 'react'
import { MapPin, Route } from 'lucide-react'
import { place } from './api'

export default function RoadMap({ data, selected, route, onSelect }) {
  const path = route?.path || []
  const byId = Object.fromEntries(data.nodes.map(n => [n.id, n]))
  return <section className="mapbox">
    <div className="line between maphead">
      <h3 className="line"><MapPin size={17}/> District map</h3>
      <small>{onSelect ? 'Choose a location' : 'Simulated minutes'}</small>
    </div>
    <svg className="map" viewBox="0 0 550 365" role="group" aria-label="Fictional district road map">
      <defs>
        <pattern id="grid" width="41" height="41" patternUnits="userSpaceOnUse" patternTransform="rotate(22)">
          <rect width="37" height="37" rx="3" fill="#dae7df"/>
          <path d="M0 17H37M23 0V37" stroke="#e9f0e9" strokeWidth="3"/>
        </pattern>
      </defs>
      <rect width="550" height="365" fill="#ecf2ec"/>
      <rect width="550" height="365" fill="url(#grid)"/>
      <path d="M364 -10 C315 90 416 146 347 221 S370 300 309 390" stroke="#afdadf" strokeWidth="32" fill="none"/>
      <path d="M-5 180Q80 119 120 169T80 260L0 257Z" fill="#c1ddc8"/>
      {data.roads.map(edge => {
        const a = byId[edge.a], b = byId[edge.b]
        const used = path.some((v,i) => (v===a.id && path[i+1]===b.id) || (v===b.id && path[i+1]===a.id))
        const pos = { x1:a.x, x2:b.x, y1:a.y, y2:b.y }
        return <g key={edge.id}>
          <line {...pos} stroke="white" strokeWidth="10" strokeLinecap="round"/>
          <line {...pos} stroke={edge.blocked ? '#c13b24' : used ? '#007569' : '#8ba19c'}
            strokeWidth={used ? 6 : 3} strokeDasharray={edge.blocked ? '6 5' : undefined}/>
          <text x={(a.x+b.x)/2} y={(a.y+b.y)/2+5} className="roadtime"
            fill={edge.blocked ? '#b82f1d' : '#244c48'}>{edge.blocked ? '×' : edge.minutes}</text>
        </g>
      })}
      {data.nodes.map(n => <g key={n.id} transform={'translate('+n.x+' '+n.y+')'}
        {...(onSelect ? {
          role:'button', tabIndex:0, 'aria-label':'Select '+n.name, 'aria-pressed':n.id===selected,
          onClick:()=>onSelect(n.id),
          onKeyDown:e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();onSelect(n.id)}},
        } : {})}>
        <circle r="16" fill="transparent" />
        {selected===n.id && <circle r="17" fill="#ff7a37" opacity=".25"/>}
        <circle r={selected===n.id ? 10 : 8} stroke="white" strokeWidth="3"
          fill={selected===n.id ? '#df5819' : path.includes(n.id) ? '#007569' : '#294c49'} />
        <text y={n.id<=3 ? -18 : 28} className="maplabel">{n.name}</text>
      </g>)}
    </svg>
    <div className="legend">
      <span><i/>Location</span><span><i/>Route</span><span><i/>Blocked</span>
    </div>
    {route && <div className="route"><Route size={18}/><strong>{route.minutes} min</strong>
      <span>{path.map(id => place(data,id)).join(' → ')}</span></div>}
  </section>
}
