"use client";

import Link from "next/link";
import {useCallback, useEffect, useState, type ReactNode} from "react";
import {ChevronDown, Download, FileText, LoaderCircle, Play} from "lucide-react";
import {useWorkspace, EmptyProject} from "@/components/workspace";
import {
  ApiError,
  getBlockerAgent,
  getRiskAgent,
  getScopeAgent,
  runBlockerAgent,
  downloadAgentPdf,
  runRiskAgent,
  runScopeAgent,
  type BlockerAnalysisRun,
  type EvidenceCitation,
  type RiskAnalysisRun,
  type ScopeAnalysisRun,
} from "@/lib/api";

type AgentKind="scope"|"risk"|"blocker";
type AgentRun=ScopeAnalysisRun|RiskAnalysisRun|BlockerAnalysisRun;

const details={
  scope:{number:1,title:"Scope & Deliverable Extraction Agent",description:"Identifies project goals, deliverables, milestones, timelines and responsibilities from uploaded documents."},
  risk:{number:2,title:"Risk Detection & Delivery Forecasting Agent",description:"Identifies schedule risks, dependency gaps and delivery challenges grounded in project evidence."},
  blocker:{number:3,title:"Blocker & Action Item Identification Agent",description:"Extracts blockers, pending decisions, unresolved issues and assigned or recommended actions."},
};

function Evidence({items}:{items:EvidenceCitation[]}){
  if(!items.length)return null;
  return <details className="evidence-box"><summary><FileText size={14}/>{items.length} cited passage{items.length===1?"":"s"}<ChevronDown size={14}/></summary>
    <div className="evidence-items">{items.map((item,index)=><blockquote key={`${item.chunk_id}-${index}`}>
      <div className="evidence-meta"><strong>{item.filename}</strong><span>Passage {item.chunk_index+1}</span></div><p>“{item.quote}”</p>
    </blockquote>)}</div>
  </details>;
}

function Badge({children}:{children:ReactNode}){return <span className="badge">{children}</span>}
function Empty({children}:{children:ReactNode}){return <p className="counts">No {children} were found in the uploaded evidence.</p>}

function ScopeResult({run}:{run:ScopeAnalysisRun}){
  const o=run.output;
  return <article className="agent-card"><header className="agent-card-head"><div><span className="agent-kicker">AGENT 1 · SCOPE & DELIVERABLES</span><h3>Extracted project scope</h3></div><span className="agent-model">{run.model}</span></header><p className="agent-summary">{o.summary}</p>
    <section className="agent-group"><h4>Goals ({o.goals.length})</h4>{o.goals.length?<div className="finding-grid">{o.goals.map((x,i)=><div className="finding-item" key={i}><strong>{x.title}</strong><p>{x.description}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>goals</Empty>}</section>
    <section className="agent-group"><h4>Deliverables ({o.deliverables.length})</h4>{o.deliverables.length?<div className="finding-grid">{o.deliverables.map((x,i)=><div className="finding-item" key={i}><div className="finding-top"><strong>{x.name}</strong>{x.status&&<Badge>{x.status}</Badge>}</div><p>{x.description}</p><div className="finding-meta">{x.owner&&<span>Owner: {x.owner}</span>}{x.due_date&&<span>Due: {x.due_date}</span>}{x.dependencies.length>0&&<span>Dependencies: {x.dependencies.join(", ")}</span>}</div><Evidence items={x.evidence}/></div>)}</div>:<Empty>deliverables</Empty>}</section>
    <section className="agent-group"><h4>Milestones & timelines ({o.milestones.length})</h4>{o.milestones.length?<div className="finding-grid">{o.milestones.map((x,i)=><div className="finding-item" key={i}><div className="finding-top"><strong>{x.name}</strong>{x.status&&<Badge>{x.status}</Badge>}</div><p>{x.description}</p><div className="finding-meta">{x.target_date&&<span>Target: {x.target_date}</span>}{x.dependencies.length>0&&<span>Dependencies: {x.dependencies.join(", ")}</span>}</div><Evidence items={x.evidence}/></div>)}</div>:<Empty>milestones</Empty>}</section>
    <section className="agent-group"><h4>Responsibilities ({o.responsibilities.length})</h4>{o.responsibilities.length?<div className="finding-grid">{o.responsibilities.map((x,i)=><div className="finding-item" key={i}><strong>{x.owner}</strong><p>{x.responsibility}</p>{x.due_date&&<div className="finding-meta">Due: {x.due_date}</div>}<Evidence items={x.evidence}/></div>)}</div>:<Empty>responsibilities</Empty>}</section>
    <div className="agent-notes"><section><h4>Assumptions</h4>{o.assumptions.length?<ul className="brief-list">{o.assumptions.map((x,i)=><li key={i}>{x}</li>)}</ul>:<Empty>assumptions</Empty>}</section><section><h4>Unknowns</h4>{o.unknowns.length?<ul className="brief-list">{o.unknowns.map((x,i)=><li key={i}>{x}</li>)}</ul>:<Empty>unknowns</Empty>}</section></div>
  </article>;
}

function RiskResult({run}:{run:RiskAnalysisRun}){
  const o=run.output;
  return <article className="agent-card"><header className="agent-card-head"><div><span className="agent-kicker">AGENT 2 · RISK & DELIVERY FORECAST</span><h3>Grounded delivery risk assessment</h3></div><div className="badge-row"><Badge>Overall: {o.overall_risk_level}</Badge><Badge>Forecast: {o.delivery_forecast.status}</Badge></div></header><p className="agent-summary">{o.summary}</p>
    <section className="forecast-box"><div className="finding-top"><strong>Delivery forecast</strong>{o.delivery_forecast.forecast_date&&<span>{o.delivery_forecast.forecast_date}</span>}</div><p>{o.delivery_forecast.rationale}</p><Evidence items={o.delivery_forecast.evidence}/></section>
    <section className="agent-group"><h4>Detected risks ({o.risks.length})</h4>{o.risks.length?<div className="finding-grid">{o.risks.map((x,i)=><div className="finding-item" key={i}><div className="finding-top"><strong>{x.title}</strong><div className="badge-row"><Badge>{x.category}</Badge><Badge>{x.severity} severity</Badge></div></div><p>{x.description}</p><div className="finding-meta"><span>Probability: {x.probability}</span><span>Impact: {x.impact}</span>{x.affected_deliverables.length>0&&<span>Affects: {x.affected_deliverables.join(", ")}</span>}</div><p><strong>Rationale:</strong> {x.rationale}</p><p className="mitigation"><strong>Mitigation:</strong> {x.mitigation}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>risks</Empty>}</section>
    <section className="agent-group"><h4>Dependency gaps ({o.dependency_gaps.length})</h4>{o.dependency_gaps.length?<div className="finding-grid">{o.dependency_gaps.map((x,i)=><div className="finding-item" key={i}><strong>{x.description}</strong>{x.affected_items.length>0&&<div className="finding-meta">Affected: {x.affected_items.join(", ")}</div>}<p className="mitigation"><strong>Recommendation:</strong> {x.recommendation}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>dependency gaps</Empty>}</section>
    <section className="agent-group"><h4>Unknowns</h4>{o.unknowns.length?<ul className="brief-list">{o.unknowns.map((x,i)=><li key={i}>{x}</li>)}</ul>:<Empty>unknowns</Empty>}</section>
  </article>;
}

function BlockerResult({run}:{run:BlockerAnalysisRun}){
  const o=run.output;
  return <article className="agent-card"><header className="agent-card-head"><div><span className="agent-kicker">AGENT 3 · BLOCKERS & ACTION ITEMS</span><h3>Current impediments and next actions</h3></div><span className="agent-model">{run.model}</span></header><p className="agent-summary">{o.summary}</p>
    <section className="agent-group"><h4>Blockers ({o.blockers.length})</h4>{o.blockers.length?<div className="finding-grid">{o.blockers.map((x,i)=><div className="finding-item" key={i}><div className="finding-top"><strong>{x.title}</strong><Badge>{x.status}</Badge></div><p>{x.description}</p><div className="finding-meta">{x.owner&&<span>Owner: {x.owner}</span>}{x.affected_items.length>0&&<span>Affects: {x.affected_items.join(", ")}</span>}</div><p className="mitigation"><strong>Resolution needed:</strong> {x.resolution_needed}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>blockers</Empty>}</section>
    <section className="agent-group"><h4>Pending decisions ({o.pending_decisions.length})</h4>{o.pending_decisions.length?<div className="finding-grid">{o.pending_decisions.map((x,i)=><div className="finding-item" key={i}><strong>{x.decision}</strong><div className="finding-meta">{x.owner&&<span>Owner: {x.owner}</span>}{x.due_date&&<span>Due: {x.due_date}</span>}</div><p className="mitigation"><strong>Impact if delayed:</strong> {x.impact_if_delayed}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>pending decisions</Empty>}</section>
    <section className="agent-group"><h4>Action items ({o.action_items.length})</h4>{o.action_items.length?<div className="finding-grid">{o.action_items.map((x,i)=><div className="finding-item" key={i}><div className="finding-top"><strong>{x.action}</strong><div className="badge-row"><Badge>{x.source}</Badge><Badge>{x.priority} priority</Badge></div></div><div className="finding-meta">{x.owner&&<span>Owner: {x.owner}</span>}{x.due_date&&<span>Due: {x.due_date}</span>}</div><p>{x.rationale}</p><Evidence items={x.evidence}/></div>)}</div>:<Empty>action items</Empty>}</section>
    <section className="agent-group"><h4>Unknowns</h4>{o.unknowns.length?<ul className="brief-list">{o.unknowns.map((x,i)=><li key={i}>{x}</li>)}</ul>:<Empty>unknowns</Empty>}</section>
  </article>;
}

export function IndividualAgent({kind}:{kind:AgentKind}){
  const {project,indexedCount,loading}=useWorkspace();
  const [result,setResult]=useState<AgentRun|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  const info=details[kind];
  const load=useCallback(async()=>{if(!project)return;try{const value=kind==="scope"?await getScopeAgent(project.id):kind==="risk"?await getRiskAgent(project.id):await getBlockerAgent(project.id);setResult(value);}catch(e){if(!(e instanceof ApiError&&e.status===404))setError(e instanceof Error?e.message:"Saved result could not be loaded.");}},[kind,project]);
  useEffect(()=>{setResult(null);setError("");void load();},[load]);
  if(!project)return <EmptyProject/>;
  async function run(){if(busy||loading||!indexedCount)return;setBusy(true);setError("");try{const value=kind==="scope"?await runScopeAgent(project!.id):kind==="risk"?await runRiskAgent(project!.id):await runBlockerAgent(project!.id);setResult(value);}catch(e){setError(e instanceof Error?e.message:"Agent could not finish.");}finally{setBusy(false);}}
  return <section className="panel"><div className="brief-toolbar"><div><span className="agent-kicker">SPECIALIST AGENT {info.number}</span><h2>{info.title}</h2><p>{project.name} · {info.description}</p></div><div className="toolbar-actions">{result&&<button className="secondary" onClick={()=>void downloadAgentPdf(project.id,kind).catch(e=>setError(e instanceof Error?e.message:"PDF download failed."))}><Download size={16}/> Download PDF</button>}<button className="primary" disabled={busy||loading||!indexedCount} onClick={()=>void run()}>{busy?<LoaderCircle className="animate-spin" size={16}/>:<Play size={16}/>} {busy?"Running agent…":result?"Re-run this agent":"Run this agent"}</button></div></div>
    {!loading&&!indexedCount&&<p className="error">Upload and index at least one project document before running this agent.</p>}
    {kind!=="scope"&&!result&&<p className="counts">This agent requires a completed <Link className="underline" href="/agents/scope">Scope & Deliverable Agent</Link> result first.</p>}
    {error&&<p role="alert" className="error">{error}{kind!=="scope"&&error.toLowerCase().includes("scope")&&<> — <Link className="underline" href="/agents/scope">run the Scope Agent first</Link>.</>}</p>}
    {result&&<div className="agents-stack" aria-live="polite">{kind==="scope"?<ScopeResult run={result as ScopeAnalysisRun}/>:kind==="risk"?<RiskResult run={result as RiskAnalysisRun}/>:<BlockerResult run={result as BlockerAnalysisRun}/>}</div>}
  </section>;
}
