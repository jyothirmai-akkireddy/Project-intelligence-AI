"use client";
import Link from "next/link";
import {usePathname, useRouter} from "next/navigation";
import {createContext, useContext, useEffect, useRef, useState, type ReactNode} from "react";
import {ArrowUpRight, FileText, Search, ScanLine} from "lucide-react";
import {Navigation} from "./navigation";
import {ApiError, createProject, listDocuments, listProjects, generateReport, getProjectAnalysis, runProjectAnalysis, type DocumentRecord, type Project, type ProjectAnalysis, type ProjectReport} from "@/lib/api";

function useProjectData(project:Project|null) {
  const [documents,setDocuments]=useState<DocumentRecord[]>([]);
  const [loading,setLoading]=useState(Boolean(project));
  const [error,setError]=useState("");
  const [analysis,setAnalysis]=useState<ProjectReport|null>(null);
  const [running,setRunning]=useState(false);
  const [analysisError,setAnalysisError]=useState("");
  const [retry,setRetry]=useState(false);
  const [wait,setWait]=useState(0);
  const [agentAnalysis,setAgentAnalysis]=useState<ProjectAnalysis|null>(null);
  const [agentsLoading,setAgentsLoading]=useState(false);
  const [agentsRunning,setAgentsRunning]=useState(false);
  const [agentsError,setAgentsError]=useState("");
  const [agentRetry,setAgentRetry]=useState(false);
  const [agentWait,setAgentWait]=useState(0);
  const [resumeIds,setResumeIds]=useState<{scope_id?:string;risk_id?:string}>({});
  const [refresh,setRefresh]=useState(0);
  const projectId=project?.id;
  const activeProjectRef=useRef(projectId);
  activeProjectRef.current=projectId;
  useEffect(()=>{
    let active=true;
    if(projectId){
      setLoading(true);
      listDocuments(projectId).then(rows=>{if(active){setDocuments(rows);setError("");}})
        .catch(e=>{if(active)setError(e.message);}).finally(()=>{if(active)setLoading(false);});
    }
    return ()=>{active=false;};
  },[projectId,refresh]);
  useEffect(()=>{
    let active=true;
    setAgentAnalysis(null);
    setAgentsError("");
    setAgentRetry(false);
    setAgentWait(0);
    setResumeIds({});
    if(projectId){
      setAgentsLoading(true);
      getProjectAnalysis(projectId)
        .then(data=>{if(active)setAgentAnalysis(data);})
        .catch(e=>{if(active&&!(e instanceof ApiError&&e.status===404))setAgentsError(e instanceof Error?e.message:"Could not load agent analysis.");})
        .finally(()=>{if(active)setAgentsLoading(false);});
    }
    return ()=>{active=false;};
  },[projectId]);
  const indexed=documents.filter(d=>d.status==="indexed");
  const key="risk-advisor:brief:"+projectId+":"+indexed.map(d=>d.id+"@"+d.updated_at).sort().join(",");
  useEffect(()=>{
    let cached:ProjectReport|null=null;
    try { cached=JSON.parse(sessionStorage.getItem(key)||"null"); } catch { /* Storage is optional. */ }
    setAnalysis(cached);
    setRetry(false);
    setAnalysisError("");
    setWait(0);
  },[key]);
  useEffect(()=>{
    if(!wait)return;
    const timer=setTimeout(()=>setWait(n=>Math.max(0,n-1)),1000);
    return ()=>clearTimeout(timer);
  },[wait]);
  useEffect(()=>{
    if(!agentWait)return;
    const timer=setTimeout(()=>setAgentWait(n=>Math.max(0,n-1)),1000);
    return ()=>clearTimeout(timer);
  },[agentWait]);
  async function analyze(){
    if(!projectId||running||wait||loading||!indexed.length)return;
    setRunning(true);setAnalysisError("");
    try{
      const report=await generateReport(projectId);
      setAnalysis(report);setRetry(false);
      try { sessionStorage.setItem(key,JSON.stringify(report)); } catch { /* Still show the report. */ }
    }catch(e){
      if(e instanceof ApiError)setWait(Number(e.headers.get("Retry-After"))||0);
      setRetry(true);setAnalysisError(e instanceof Error?e.message:"Analysis could not finish.");
    }finally{setRunning(false);}
  }
  async function runAgents(){
    if(!projectId||agentsRunning||agentWait||loading||!indexed.length)return;
    setAgentsRunning(true);setAgentsError("");
    let currentResume={...resumeIds};
    try{
      for(let attempt=0;attempt<4;attempt++){
        if(activeProjectRef.current!==projectId)return;
        const params=new URLSearchParams();
        if(currentResume.scope_id)params.set("scope_id",currentResume.scope_id);
        if(currentResume.risk_id)params.set("risk_id",currentResume.risk_id);
        try{
          const result=await runProjectAnalysis(projectId,params);
          if(activeProjectRef.current!==projectId)return;
          setAgentAnalysis(result);
          setAgentRetry(false);
          setAgentWait(0);
          setResumeIds({});
          return;
        }catch(e){
          if(activeProjectRef.current!==projectId)return;
          if(e instanceof ApiError&&e.status===429&&attempt<3){
            const completedScope=e.headers.get("X-Completed-scope")||currentResume.scope_id;
            const completedRisk=e.headers.get("X-Completed-risk")||currentResume.risk_id;
            currentResume={scope_id:completedScope||undefined,risk_id:completedRisk||undefined};
            setResumeIds(currentResume);
            const delay=Math.min(65,Math.max(2,(Number(e.headers.get("Retry-After"))||10)+1));
            setAgentWait(delay);
            await new Promise(resolve=>setTimeout(resolve,delay*1000));
            setAgentWait(0);
            continue;
          }
          if(e instanceof ApiError){
            setAgentWait(Number(e.headers.get("Retry-After"))||0);
            const completedScope=e.headers.get("X-Completed-scope")||currentResume.scope_id;
            const completedRisk=e.headers.get("X-Completed-risk")||currentResume.risk_id;
            if(completedScope||completedRisk)setResumeIds({scope_id:completedScope||undefined,risk_id:completedRisk||undefined});
          }
          setAgentRetry(true);
          setAgentsError(e instanceof Error?e.message:"Multi-agent analysis could not finish.");
          return;
        }
      }
    }finally{if(activeProjectRef.current===projectId)setAgentsRunning(false);}
  }
  return {
    project,documents,indexedCount:indexed.length,loading,error,
    analysis,running,analysisError,retry,wait,analyze,
    agentAnalysis,agentsLoading,agentsRunning,agentsError,agentRetry,agentWait,resumeIds,runAgents,
    reload:()=>setRefresh(n=>n+1)
  };
}
const Data=createContext<ReturnType<typeof useProjectData>|null>(null);
export function useWorkspace(){const data=useContext(Data);if(!data)throw Error("Workspace is missing");return data;}
const Create=createContext<(name:string,description:string)=>Promise<void>>(async()=>{});
export function useCreate(){return useContext(Create);}
function ProjectView({project,children}:{project:Project|null;children:ReactNode}){
  const data=useProjectData(project);
  return <Data.Provider value={data}>{data.error&&<p className="error" role="alert">{data.error}</p>}{children}</Data.Provider>;
}
const titles:Record<string,string>={"/":"Dashboard","/documents":"Documents","/analysis":"Analysis","/agents/scope":"Scope & Deliverable Extraction Agent","/agents/risk":"Risk Detection & Delivery Forecasting Agent","/agents/blocker":"Blocker & Action Item Identification Agent","/assistant":"AI Project Assistant","/search":"Search"};
export function Workspace({children}:{children:ReactNode}){
  const [projects,setProjects]=useState<Project[]>([]);
  const [id,setId]=useState("");
  const [ready,setReady]=useState(false);
  const [error,setError]=useState("");
  const path=usePathname();
  useEffect(()=>{
    listProjects().then(rows=>{
      setProjects(rows);
      const saved=localStorage.getItem("risk-advisor:project");
      setId(rows.find(p=>p.id===saved)?.id||rows[0]?.id||"");
    }).catch(e=>setError(e.message)).finally(()=>setReady(true));
  },[]);
  function select(id:string){setId(id);localStorage.setItem("risk-advisor:project",id);}
  async function create(name:string,description:string){
    const project=await createProject(name,description);
    setProjects(old=>[project,...old]);select(project.id);
  }
  return <Create.Provider value={create}><Navigation/><main className="shell">
    <header className="page-heading"><h1>{titles[path]||"Dashboard"}</h1><label>Active project<select value={id} disabled={!projects.length} onChange={e=>select(e.target.value)}>{!projects.length&&<option>{ready?"No projects":"Loading…"}</option>}{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label></header>
    {error&&<p className="error" role="alert">{error}</p>}
    {!ready?<p role="status">Loading workspace…</p>:<ProjectView key={id} project={projects.find(p=>p.id===id)||null}>{children}</ProjectView>}
  </main></Create.Provider>;
}
export function Dashboard(){
  const {project,documents,indexedCount,loading,runAgents,agentsRunning,agentWait,agentRetry,agentAnalysis}=useWorkspace();
  const create=useCreate(), router=useRouter();
  const [open,setOpen]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState("");
  return <>
    {project&&<section className="hero"><div className="hero-inner"><div className="project-symbol"><ScanLine size={30}/></div>
      <h2>{project.name}</h2>{project.description&&<p>{project.description}</p>}
      <div className="counts">{loading?"Loading documents…":documents.length+" documents · "+indexedCount+" indexed"}</div>
      {indexedCount>0?<button className="primary" disabled={agentsRunning||agentWait>0} onClick={()=>{router.push("/analysis");if(!agentAnalysis)void runAgents();}}>{agentsRunning?"Running 3 AI agents…":agentWait?"Retry in "+agentWait+"s":agentAnalysis?"View agent analysis":agentRetry?"Resume AI agents":"Run 3 AI agents"} <ArrowUpRight size={16}/></button>:<Link className="primary" href="/documents">{documents.length?"View documents":"Upload first document"} <ArrowUpRight size={16}/></Link>}
    </div></section>}
    {project&&<div className="tiles">{[{href:"/documents",title:"Documents",text:"Upload PDF, DOCX, CSV or TXT and check indexing.",Icon:FileText},{href:"/analysis",title:"AI Agents & Analysis",text:"Scope Extraction, Risk Forecasting & Blocker Agents.",Icon:ScanLine},{href:"/search",title:"Semantic Search",text:"Find cited passages by meaning, deadline or owner.",Icon:Search}].map(({href,title,text,Icon})=><Link href={href} key={href}><Icon/><h3>{title}</h3><p>{text}</p></Link>)}</div>}
    <section className="new-project">{!open&&project?<button className="secondary" onClick={()=>setOpen(true)}>+ New project</button>:<form onSubmit={async e=>{e.preventDefault();const f=new FormData(e.currentTarget);setBusy(true);setError("");try{await create(String(f.get("name")).trim(),String(f.get("description")).trim());setOpen(false);}catch(e){setError(e instanceof Error?e.message:"Could not create project");}finally{setBusy(false);}}}><h2>Create a project</h2><label>Project name<input required pattern=".*\S.*" name="name" maxLength={200}/></label><label>Description (optional)<input name="description" maxLength={5000}/></label>{error&&<p role="alert">{error}</p>}<button className="primary" disabled={busy}>{busy?"Creating…":"Create project"}</button></form>}</section>
  </>;
}
export function EmptyProject(){return <p>Select a project above or <Link className="underline" href="/">create one on the dashboard</Link>.</p>;}

