"use client";
import {useCallback,useEffect,useState} from 'react';
import {Activity,RefreshCw} from 'lucide-react';
import {getHealth,type Health} from '@/lib/api';
export function SystemStatus(){
 const [health,setHealth]=useState<Health|null>(null);const [state,setState]=useState<'loading'|'online'|'offline'>('loading');
 const check=useCallback(async()=>{setState('loading');setHealth(null);try{setHealth(await getHealth());setState('online')}catch{setState('offline')}},[]);
 useEffect(()=>{void check()},[check]);
 return <section className="rounded-2xl border border-slate-800 bg-slate-900 p-4"><div className="flex items-center justify-between"><h2 className="flex items-center gap-2 text-sm font-semibold"><Activity size={17} className="text-indigo-400"/> API status</h2><button onClick={check} disabled={state==='loading'} aria-label="Refresh connection" className="rounded-lg border border-slate-700 p-2 disabled:opacity-50"><RefreshCw size={14} className={state==='loading'?'animate-spin':''}/></button></div><div aria-live="polite" className="mt-4 text-xs">{state==='loading'?<p className="text-slate-400">Checking backend…</p>:state==='online'?<><p className="text-emerald-400">● Backend connected</p><p className="mt-1 text-slate-500">v{health?.version} · {health?.environment}</p></>:<><p className="text-red-400">● Backend unavailable</p><p className="mt-1 text-slate-500">Start FastAPI, then refresh.</p></>}</div></section>
}
