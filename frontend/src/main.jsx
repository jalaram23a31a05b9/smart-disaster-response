import React, { useCallback, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { RadioTower, LogOut, RefreshCw, ArrowRight, X, CircleAlert, FlaskConical } from 'lucide-react'
import { api } from './api'
import Coordinator from './Coordinator'
import Citizen from './Citizen'
import Responder from './Responder'
import './styles.css'

const pages = {
  citizen: ['My reports','New report'],
  coordinator: ['Dispatch','Reports','Teams & roads','Supplies'],
  responder: ['My missions'],
}
const titles = {citizen:'Citizen',coordinator:'Coordinator',responder:'Responder'}
function Brand() {
  return <div className="brand"><span><RadioTower size={23}/></span>Relay</div>
}

function SignIn({ enter }) {
  const [register,toggle]=useState(false), [error,setError]=useState('')
  const [name,setName]=useState(''), [busy,setBusy]=useState(false)
  async function login(e) {
    e.preventDefault()
    setBusy(true); setError('')
    const password=new FormData(e.currentTarget).get('password')
    try {
      enter(await api(register ? '/signup' : '/login',{method:'POST',body:{username:name.trim().toLowerCase(),password}}))
    } catch (err) {setError(err.message)}
    finally {setBusy(false)}
  }
  return <main className="welcome">
    <section className="hero">
      <Brand/>
      <div><div className="eyebrow">RESPONSE EXERCISE</div>
        <h1>Smart Disaster &amp;<br/> Crisis Response<br/> Platform</h1>
        <p>Coordinate a rescue across a fictional district, from the first report to the final update.</p>
      </div>
    </section>
    <section className="entry">
      <form className="stack" onSubmit={login}>
        <div className="simulation"><FlaskConical size={16}/> Simulation only</div>
        <div><h1>{register ? 'Create an account' : 'Sign in to Relay'}</h1>
          <p>{register ? 'New accounts have citizen access.' : 'Use your account or select a demo username.'}</p></div>
        {!register && <div className="quick">{['citizen','coordinator','delta'].map(n=>
          <button key={n} type="button" aria-pressed={name===n} onClick={()=>setName(n)}>
            {n==='delta' ? 'Responder' : titles[n]}</button>)}</div>}
        <label>Username<input autoComplete="username" required minLength={3} maxLength={32}
          placeholder="Enter username" value={name} onChange={e=>setName(e.target.value)}/></label>
        <label>Password<input name="password" required type="password" minLength={10} maxLength={128}
          autoComplete={register ? 'new-password' : 'current-password'} placeholder="At least 10 characters"/></label>
        {error && <p role="alert" className="warning">{error}</p>}
        <button className="primary" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create citizen account' : 'Sign in'} <ArrowRight size={17}/></button>
        <button type="button" className="textbutton" onClick={()=>{toggle(!register);setError('');setName('')}}>
          {register ? 'Back to sign in' : 'Create a citizen account'}</button>
        {!register && <details><summary>Demo sign-in help</summary>
          <p>Use the DEMO_PASSWORD set during setup. Responder usernames are delta, ember, pulse and tide. Ember starts with a mission.</p></details>}
        <small>Use fictional data only. Relay cannot contact emergency services.</small>
      </form>
    </section>
  </main>
}

function Workspace({ user, exit }) {
  const [data,setData]=useState(null), [page,go]=useState(pages[user.role][0])
  const [notice,notify]=useState(''), [error,fail]=useState(''), [busy,setBusy]=useState(false)
  const [last,setLast]=useState('')
  const version=useRef(0)
  const refresh=useCallback(async()=>{
    const seq=++version.current
    try {
      const [profile,fresh]=await Promise.all([api('/me'),api('/dashboard')])
      if(seq!==version.current)return
      if(profile.id!==user.id || profile.csrf!==user.csrf){exit();return}
      setData(fresh);setLast(new Date().toLocaleTimeString('en-IN'))
      fail('')
    } catch(err) {
      if(seq!==version.current)return
      if(err.status===401)exit()
      else fail('Refresh failed. '+err.message)
    }
  },[user,exit])
  useEffect(()=>{
    refresh()
    const timer=setInterval(refresh,10000)
    return ()=>{clearInterval(timer);version.current++}
  },[refresh])
  useEffect(()=>{
    if(!notice)return
    const id=setTimeout(()=>notify(''),4200)
    return ()=>clearTimeout(id)
  },[notice])
  async function save(path,body,message,method='POST') {
    if(busy)return
    setBusy(true);notify('');fail('')
    try {
      const result=await api(path,{method,body,csrf:user.csrf})
      if(path==='/logout'){exit();return}
      await refresh()
      notify(message)
      return result
    } catch(err) {
      if(err.status===401){exit();return}
      if(err.status===409)await refresh()
      notify('');fail(err.message)
    } finally {setBusy(false)}
  }
  const Board={citizen:Citizen,coordinator:Coordinator,responder:Responder}[user.role]
  return <>
    <header><div className="wrapwidth line between">
      <div className="line"><Brand/><span className="drill"><FlaskConical size={15}/> Simulation</span></div>
      <div className="line"><div className="user"><b>{user.username}</b><span>{titles[user.role]}</span></div>
        <button className="icon" aria-label="Sign out" title="Sign out" disabled={busy} onClick={()=>save('/logout',{})}><LogOut size={18}/></button>
      </div>
    </div></header>
    <main className="wrapwidth desk">
      <div className="line between wrap">
        <h1>{user.role==='coordinator' ? 'Response coordination' : user.role==='citizen' ? 'Incident reports' : 'Team '+user.username}</h1>
        <button className="sync" onClick={refresh} disabled={busy}><RefreshCw size={14}/>{last ? 'Updated '+last : 'Refresh'}</button>
      </div>
      <nav aria-label="Dashboard">{pages[user.role].map(p=><button key={p} aria-current={page===p ? 'page' : undefined}
        onClick={()=>go(p)}>{p}</button>)}</nav>
      {error && <div className="warning sticky" role="alert"><CircleAlert size={19}/>{error}
        <button className="dismiss" aria-label="Dismiss" onClick={()=>fail('')}><X size={15}/></button></div>}
      {notice && <div className="toast" role="status">{notice}</div>}
      {data ? <Board {...{data,save,busy,page,go}}/> : !error && <p role="status">Loading district data…</p>}
      <footer>Fictional training district. No connection to emergency services. Updates every 10 seconds.</footer>
    </main>
  </>
}

export function App() {
  const [user,setUser]=useState(undefined)
  const exit=useCallback(()=>setUser(null),[])
  useEffect(()=>{api('/me').then(setUser).catch(exit)},[exit])
  if(user===undefined)return <p className="empty" role="status">Opening Relay…</p>
  return user ? <Workspace user={user} exit={exit}/> : <SignIn enter={setUser}/>
}

const root=document.getElementById('root')
if(root)createRoot(root).render(<App/>)
