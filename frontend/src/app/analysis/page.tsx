"use client";
import {useState} from "react";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Compass,
  FileText,
  LoaderCircle,
  ShieldAlert,
} from "lucide-react";
import {useWorkspace, EmptyProject} from "@/components/workspace";
import type {EvidenceCitation} from "@/lib/api";
import {formatReport} from "@/lib/report-format";

function InlineText({text}:{text:string}){
  return <>{text.split(/(\*\*[^*]+\*\*)/g).map((part,i)=>
    part.startsWith("**")&&part.endsWith("**")?<strong key={i}>{part.slice(2,-2)}</strong>:part
  )}</>;
}

function EvidenceList({items}:{items:EvidenceCitation[]}){
  if(!items.length)return null;
  return <details className="evidence-box">
    <summary><FileText size={14}/><span>{items.length} cited passage{items.length>1?"s":""}</span><ChevronDown size={14}/></summary>
    <div className="evidence-items">{items.map((c,i)=>
      <blockquote key={`${c.chunk_id}-${i}`}>
        <div className="evidence-meta">
          <strong>{c.filename}</strong>
          <span>Passage {c.chunk_index+1}{c.similarity!==null?` · ${(c.similarity*100).toFixed(0)}% match`:""}</span>
        </div>
        <p>“{c.quote}”</p>
      </blockquote>
    )}</div>
  </details>;
}

function Badge({label,tone="neutral"}:{label:string;tone?:string}){
  return <span className={`badge badge-${tone}`}>{label.replace(/_/g," ")}</span>;
}

function toneFor(value:string){
  const v=value.toLowerCase();
  if(v==="critical"||v==="open")return "danger";
  if(v==="high"||v==="at_risk")return "warn";
  if(v==="medium"||v==="recommended")return "accent";
  if(v==="low"||v==="on_track"||v==="resolved"||v==="explicit")return "ok";
  return "neutral";
}

export default function Analysis(){
  const {
    project,indexedCount,loading,
    agentAnalysis,agentsLoading,agentsRunning,agentsError,agentWait,agentRetry,resumeIds,runAgents,
    analysis,running,analysisError,wait,retry,analyze,
  }=useWorkspace();
  const [tab,setTab]=useState<"agents"|"brief">("agents");
  if(!project)return <EmptyProject/>;

  const scopeDone=Boolean(agentAnalysis?.scope||resumeIds.scope_id);
  const riskDone=Boolean(agentAnalysis?.risk||resumeIds.risk_id);
  const blockerDone=Boolean(agentAnalysis?.blocker);

  const steps=[
    {
      num:"1",
      name:"Scope & Deliverable Extraction Agent",
      role:"Goals, deliverables, milestones, timelines & responsibilities",
      done:scopeDone,
      Icon:Compass,
    },
    {
      num:"2",
      name:"Risk Detection & Delivery Forecasting Agent",
      role:"Schedule risks, dependency gaps & delivery forecast",
      done:riskDone,
      Icon:AlertTriangle,
    },
    {
      num:"3",
      name:"Blocker & Action Item Identification Agent",
      role:"Open blockers, pending decisions & assigned/recommended actions",
      done:blockerDone,
      Icon:ShieldAlert,
    },
  ];

  const agentButtonLabel=agentsRunning
    ?"Running 3 agents…"
    :agentWait
      ?`Resume in ${agentWait}s`
      :resumeIds.scope_id||resumeIds.risk_id
        ?"Resume remaining agents"
        :agentRetry
          ?"Retry 3 agents"
          :agentAnalysis
            ?"Re-run 3 agents"
            :"Run 3 AI agents";

  return <section className="panel">
    <div className="brief-toolbar">
      <div>
        <h2>AI Multi-Agent Project Analysis</h2>
        <p>{project.name} · LangGraph Pipeline (Scope → Risk → Blocker)</p>
      </div>
      <div className="toolbar-actions">
        <button className="primary" disabled={loading||!indexedCount||agentsRunning||agentWait>0} onClick={()=>{setTab("agents");void runAgents();}}>
          {agentsRunning&&<LoaderCircle className="animate-spin" size={16}/>}{agentButtonLabel}
        </button>
        <button className="secondary" disabled={loading||!indexedCount||running||wait>0} onClick={()=>{setTab("brief");void analyze();}}>
          {running?"Writing brief…":wait?`Brief in ${wait}s`:retry?"Retry brief":analysis?"Refresh brief":"Quick brief"}
        </button>
      </div>
    </div>

    <div className="agent-pipeline" aria-label="Specialist AI Agents">
      {steps.map(({num,name,role,done,Icon})=>
        <div key={num} className={`pipeline-step${done?" is-done":""}`}>
          <div className="pipeline-head">
            <span className="pipeline-num"><Icon size={15}/> Agent {num}</span>
            <span className={`pipeline-state${done?" is-done":""}`}>
              {done?<><CheckCircle2 size={13}/> Completed</>:agentsRunning?<><LoaderCircle className="animate-spin" size={13}/> Running</>:"Ready"}
            </span>
          </div>
          <h3>{name}</h3>
          <p>{role}</p>
        </div>
      )}
    </div>

    <div className="view-tabs" role="tablist" aria-label="Analysis views">
      <button role="tab" aria-selected={tab==="agents"} className={tab==="agents"?"is-active":""} onClick={()=>setTab("agents")}>
        3 Specialist Agents
      </button>
      <button role="tab" aria-selected={tab==="brief"} className={tab==="brief"?"is-active":""} onClick={()=>setTab("brief")}>
        Quick Executive Brief
      </button>
    </div>

    {!loading&&!indexedCount&&<p>Upload and index a document to run the AI agents.</p>}

    {tab==="agents"&&<>
      {agentsError&&<p role="alert" className="error">{agentsError}</p>}
      {agentsLoading&&!agentAnalysis&&<p className="counts">Loading saved agent results…</p>}
      {!agentsLoading&&!agentAnalysis&&indexedCount>0&&!agentsRunning&&
        <p className="counts">Click <strong>Run 3 AI agents</strong> above to execute the Scope, Risk, and Blocker agents on your indexed documents.</p>}

      {agentAnalysis&&<div className="agents-stack" aria-live="polite">
        <article className="agent-card">
          <header className="agent-card-head">
            <div>
              <span className="agent-kicker">AGENT 1 · SCOPE &amp; DELIVERABLES</span>
              <h3>Scope and Deliverable Extraction Agent</h3>
            </div>
            <span className="agent-model">{agentAnalysis.scope.model}</span>
          </header>
          <p className="agent-summary">{agentAnalysis.scope.output.summary}</p>

          {agentAnalysis.scope.output.goals.length>0&&<div className="agent-group">
            <h4>Goals ({agentAnalysis.scope.output.goals.length})</h4>
            <div className="finding-grid">{agentAnalysis.scope.output.goals.map((g,i)=>
              <div key={i} className="finding-item">
                <strong>{g.title}</strong>
                <p>{g.description}</p>
                <EvidenceList items={g.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.scope.output.deliverables.length>0&&<div className="agent-group">
            <h4>Deliverables ({agentAnalysis.scope.output.deliverables.length})</h4>
            <div className="finding-grid">{agentAnalysis.scope.output.deliverables.map((d,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{d.name}</strong>
                  {d.status&&<Badge label={d.status} tone={toneFor(d.status)}/>}
                </div>
                <p>{d.description}</p>
                <div className="finding-meta">
                  {d.owner&&<span>Owner: {d.owner}</span>}
                  {d.due_date&&<span>Due: {d.due_date}</span>}
                  {d.dependencies.length>0&&<span>Depends on: {d.dependencies.join(", ")}</span>}
                </div>
                <EvidenceList items={d.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.scope.output.milestones.length>0&&<div className="agent-group">
            <h4>Milestones ({agentAnalysis.scope.output.milestones.length})</h4>
            <div className="finding-grid">{agentAnalysis.scope.output.milestones.map((m,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{m.name}</strong>
                  {m.status&&<Badge label={m.status} tone={toneFor(m.status)}/>}
                </div>
                <p>{m.description}</p>
                <div className="finding-meta">
                  {m.target_date&&<span>Target: {m.target_date}</span>}
                  {m.dependencies.length>0&&<span>Depends on: {m.dependencies.join(", ")}</span>}
                </div>
                <EvidenceList items={m.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.scope.output.responsibilities.length>0&&<div className="agent-group">
            <h4>Responsibilities ({agentAnalysis.scope.output.responsibilities.length})</h4>
            <div className="finding-grid">{agentAnalysis.scope.output.responsibilities.map((r,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{r.owner}</strong>
                  {r.due_date&&<Badge label={`Due ${r.due_date}`}/>}
                </div>
                <p>{r.responsibility}</p>
                <EvidenceList items={r.evidence}/>
              </div>
            )}</div>
          </div>}

          {(agentAnalysis.scope.output.assumptions.length>0||agentAnalysis.scope.output.unknowns.length>0)&&<div className="agent-notes">
            {agentAnalysis.scope.output.assumptions.length>0&&<div>
              <h4>Assumptions</h4>
              <ul className="brief-list">{agentAnalysis.scope.output.assumptions.map((a,i)=><li key={i}>{a}</li>)}</ul>
            </div>}
            {agentAnalysis.scope.output.unknowns.length>0&&<div>
              <h4>Scope Unknowns</h4>
              <ul className="brief-list">{agentAnalysis.scope.output.unknowns.map((u,i)=><li key={i}>{u}</li>)}</ul>
            </div>}
          </div>}
        </article>

        <article className="agent-card">
          <header className="agent-card-head">
            <div>
              <span className="agent-kicker">AGENT 2 · RISK &amp; DELIVERY FORECAST</span>
              <h3>Risk Detection and Delivery Forecasting Agent</h3>
            </div>
            <div className="badge-row">
              <Badge label={`Overall: ${agentAnalysis.risk.output.overall_risk_level}`} tone={toneFor(agentAnalysis.risk.output.overall_risk_level)}/>
              <Badge label={`Forecast: ${agentAnalysis.risk.output.delivery_forecast.status}`} tone={toneFor(agentAnalysis.risk.output.delivery_forecast.status)}/>
            </div>
          </header>
          <p className="agent-summary">{agentAnalysis.risk.output.summary}</p>

          <div className="forecast-box">
            <div className="finding-top">
              <strong>Delivery Forecast</strong>
              {agentAnalysis.risk.output.delivery_forecast.forecast_date&&
                <span>Target / Forecast date: {agentAnalysis.risk.output.delivery_forecast.forecast_date}</span>}
            </div>
            <p>{agentAnalysis.risk.output.delivery_forecast.rationale}</p>
            <EvidenceList items={agentAnalysis.risk.output.delivery_forecast.evidence}/>
          </div>

          {agentAnalysis.risk.output.risks.length>0&&<div className="agent-group">
            <h4>Detected Risks ({agentAnalysis.risk.output.risks.length})</h4>
            <div className="finding-grid">{agentAnalysis.risk.output.risks.map((r,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{r.title}</strong>
                  <div className="badge-row">
                    <Badge label={r.category}/>
                    <Badge label={`${r.severity} severity`} tone={toneFor(r.severity)}/>
                  </div>
                </div>
                <p>{r.description}</p>
                <div className="finding-meta">
                  <span>Probability: {r.probability}</span>
                  <span>Impact: {r.impact}</span>
                  {r.affected_deliverables.length>0&&<span>Affects: {r.affected_deliverables.join(", ")}</span>}
                </div>
                <p className="mitigation"><strong>Mitigation:</strong> {r.mitigation}</p>
                <EvidenceList items={r.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.risk.output.dependency_gaps.length>0&&<div className="agent-group">
            <h4>Dependency Gaps ({agentAnalysis.risk.output.dependency_gaps.length})</h4>
            <div className="finding-grid">{agentAnalysis.risk.output.dependency_gaps.map((g,i)=>
              <div key={i} className="finding-item">
                <p><strong>{g.description}</strong></p>
                {g.affected_items.length>0&&<div className="finding-meta"><span>Affected: {g.affected_items.join(", ")}</span></div>}
                <p className="mitigation"><strong>Recommendation:</strong> {g.recommendation}</p>
                <EvidenceList items={g.evidence}/>
              </div>
            )}</div>
          </div>}
        </article>

        <article className="agent-card">
          <header className="agent-card-head">
            <div>
              <span className="agent-kicker">AGENT 3 · BLOCKERS &amp; ACTION ITEMS</span>
              <h3>Blocker and Action Item Identification Agent</h3>
            </div>
            <span className="agent-model">{agentAnalysis.blocker.model}</span>
          </header>
          <p className="agent-summary">{agentAnalysis.blocker.output.summary}</p>

          {agentAnalysis.blocker.output.blockers.length>0&&<div className="agent-group">
            <h4>Unresolved Blockers ({agentAnalysis.blocker.output.blockers.length})</h4>
            <div className="finding-grid">{agentAnalysis.blocker.output.blockers.map((b,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{b.title}</strong>
                  <Badge label={b.status} tone={toneFor(b.status)}/>
                </div>
                <p>{b.description}</p>
                <div className="finding-meta">
                  {b.owner&&<span>Owner: {b.owner}</span>}
                  {b.affected_items.length>0&&<span>Affects: {b.affected_items.join(", ")}</span>}
                </div>
                <p className="mitigation"><strong>Resolution needed:</strong> {b.resolution_needed}</p>
                <EvidenceList items={b.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.blocker.output.pending_decisions.length>0&&<div className="agent-group">
            <h4>Pending Decisions ({agentAnalysis.blocker.output.pending_decisions.length})</h4>
            <div className="finding-grid">{agentAnalysis.blocker.output.pending_decisions.map((d,i)=>
              <div key={i} className="finding-item">
                <strong>{d.decision}</strong>
                <div className="finding-meta">
                  {d.owner&&<span>Owner: {d.owner}</span>}
                  {d.due_date&&<span>Due: {d.due_date}</span>}
                </div>
                <p className="mitigation"><strong>Impact if delayed:</strong> {d.impact_if_delayed}</p>
                <EvidenceList items={d.evidence}/>
              </div>
            )}</div>
          </div>}

          {agentAnalysis.blocker.output.action_items.length>0&&<div className="agent-group">
            <h4>Action Items ({agentAnalysis.blocker.output.action_items.length})</h4>
            <div className="finding-grid">{agentAnalysis.blocker.output.action_items.map((a,i)=>
              <div key={i} className="finding-item">
                <div className="finding-top">
                  <strong>{a.action}</strong>
                  <div className="badge-row">
                    <Badge label={a.source} tone={toneFor(a.source)}/>
                    <Badge label={`${a.priority} priority`} tone={toneFor(a.priority)}/>
                  </div>
                </div>
                <div className="finding-meta">
                  {a.owner&&<span>Owner: {a.owner}</span>}
                  {a.due_date&&<span>Due: {a.due_date}</span>}
                </div>
                <p>{a.rationale}</p>
                <EvidenceList items={a.evidence}/>
              </div>
            )}</div>
          </div>}
        </article>
      </div>}
    </>}

    {tab==="brief"&&<>
      {analysisError&&<p role="alert" className="error">{analysisError}</p>}
      {!analysis&&indexedCount>0&&!running&&
        <p className="counts">Click <strong>Quick brief</strong> above to generate a single plain-English summary report.</p>}
      {analysis&&<div aria-live="polite" className="brief">
        <article aria-label="Generated report">{formatReport(analysis.text).map((section,i)=>
          <section key={i} className="brief-section">
            {section.title&&<h3>{section.title}</h3>}
            {section.blocks.map((block,j)=>block.kind==="paragraph"?
              <p key={j}><InlineText text={block.lines.join(" ")}/></p>:
              <ul className={block.kind==="steps"?"brief-steps":"brief-list"} key={j}>
                {block.lines.map((line,k)=><li key={k}><InlineText text={line}/></li>)}
              </ul>)}
          </section>)}</article>
        <aside className="brief-sources"><h3><BookOpen size={18}/>Source passages</h3>
          {analysis.sources.map(source=><details key={source.document_id+":"+source.chunk_index}>
            <summary><FileText size={16}/><span>{source.filename}<small>Passage {source.chunk_index+1}</small></span><ChevronDown size={15}/></summary>
            <blockquote>{source.excerpt}</blockquote>
          </details>)}
        </aside>
      </div>}
    </>}
  </section>;
}
