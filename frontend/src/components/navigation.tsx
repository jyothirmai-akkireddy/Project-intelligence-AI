"use client";
import {SystemStatus} from "./system-status";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {useRef} from "react";
import {Ellipsis, X, LayoutDashboard, Files, Compass, AlertTriangle, ShieldAlert, Search, Aperture, Bot} from "lucide-react";

const destinations = [
  {href:"/", title:"Dashboard", Icon:LayoutDashboard},
  {href:"/documents", title:"Documents", Icon:Files},
  {href:"/agents/scope", title:"Scope & Deliverable Agent", Icon:Compass},
  {href:"/agents/risk", title:"Risk & Forecast Agent", Icon:AlertTriangle},
  {href:"/agents/blocker", title:"Blocker & Action Agent", Icon:ShieldAlert},
  {href:"/assistant", title:"AI Project Assistant", Icon:Bot},
  {href:"/search", title:"Search", Icon:Search}
];

export function Navigation(){
  const dialog = useRef<HTMLDialogElement>(null);
  const path = usePathname();
  return <header className="topbar">
    <button className="menu-button" aria-label="Open navigation" aria-haspopup="dialog" onClick={()=>dialog.current?.showModal()}><Ellipsis/></button>
    <Link href="/" className="brand"><Aperture size={22}/> Risk Advisor</Link>
    <dialog ref={dialog} className="drawer" aria-label="Navigation" onClick={e=>{if(e.target===dialog.current)dialog.current.close()}}>
      <div className="drawer-body"><header><span className="brand"><Aperture/> Risk Advisor</span><button aria-label="Close navigation" onClick={()=>dialog.current?.close()}><X/></button></header>
      <nav>{destinations.map(({href,title,Icon})=><Link key={href} href={href} aria-current={path===href?"page":undefined} onClick={()=>dialog.current?.close()}><Icon size={19}/>{title}</Link>)}</nav><div className="mt-8"><SystemStatus/></div></div>
    </dialog>
  </header>
}
