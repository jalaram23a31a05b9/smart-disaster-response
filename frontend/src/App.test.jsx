import React from 'react'
import { afterEach, expect, test, vi } from 'vitest'
import { cleanup, render, screen, fireEvent } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import Citizen from './Citizen'
import Coordinator from './Coordinator'
import Responder from './Responder'
import Resources from './Resources'
import { App } from './main'

afterEach(()=>{cleanup();vi.unstubAllGlobals()})
const report={
  id:1,category:'Flood',people:18,node_id:6,status:'VERIFIED',severity:'Critical',
  created_at:'2026-12-12T04:00:00Z',history:[],description:'Ferry terminal flooded.',
  route:{team_id:1,minutes:11,path:[1,6]},
}
const data={
  nodes:[{id:1,name:'West Base',x:70,y:60},{id:6,name:'East Bank',x:200,y:180}],
  roads:[{id:1,a:1,b:6,minutes:11,blocked:false}],
  teams:[{id:1,name:'Delta',base:1,active:true,busy:false,skills:['Flood']}],
  reports:[report],queue:[1],stock:[{id:1,item:'Water packs',quantity:10,node_id:1,threshold:4}],
  movements:[{id:1,stock_id:1,incident_id:1,kind:'ISSUE',quantity:3,at:report.created_at}],
}

test('demo shortcuts select a username without filling a password',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue({status:401,ok:false,json:async()=>({})}))
  render(<App/>)
  fireEvent.click(await screen.findByRole('button',{name:'Coordinator'}))
  expect(screen.getByLabelText('Username').value).toBe('coordinator')
  expect(screen.getByLabelText('Password').value).toBe('')
})

test('a refreshed dashboard keeps the report draft and selected map node',async()=>{
  const save=vi.fn().mockResolvedValue({id:8}),go=vi.fn()
  const ui=props=><Citizen {...{data,save,go,page:'New report'}} {...props}/>
  const view=render(ui())
  await userEvent.click(screen.getByRole('button',{name:'Select West Base'}))
  await userEvent.type(screen.getByLabelText('Description'),'Road under water')
  view.rerender(ui({data:{...data}}))
  await userEvent.click(screen.getByRole('button',{name:'Submit report'}))
  expect(save).toHaveBeenCalledWith('/reports',expect.objectContaining({
    description:'Road under water',node_id:1,people:1,
  }),expect.any(String))
  expect(go).toHaveBeenCalledWith('My reports')
})

test('dispatch confirms the displayed route and removes confirmation when unreachable',()=>{
  const save=vi.fn()
  const ui=d=><Coordinator page="Dispatch" data={d} save={save}/>
  const view=render(ui(data))
  fireEvent.click(screen.getByRole('button',{name:'Confirm assignment'}))
  expect(save).toHaveBeenCalledWith('/reports/1/assign',report.route,expect.any(String))
  view.rerender(ui({...data,reports:[{...report,route:null}]}))
  expect(screen.getByText(/No reachable team/)).toBeTruthy()
  expect(screen.queryByRole('button',{name:'Confirm assignment'})).toBeNull()
})

test('responder departure needs an open road',()=>{
  render(<Responder data={{...data,reports:[{...report,status:'ASSIGNED',route:null}]}}/>)
  expect(screen.getByRole('button',{name:'Start journey'}).disabled).toBe(true)
})

test('the return form shows the open balance for this item and incident',async()=>{
  const save=vi.fn().mockResolvedValue({id:2})
  render(<Resources data={data} save={save}/>)
  await userEvent.selectOptions(screen.getByLabelText('Movement'),'RETURN')
  await userEvent.selectOptions(screen.getByLabelText('Incident'),screen.getByText(/3 due/))
  await userEvent.click(screen.getByRole('button',{name:'Record movement'}))
  expect(save).toHaveBeenCalledWith('/stock/1/movements',
    {kind:'RETURN',quantity:1,incident_id:1},expect.any(String))
})
