const API_BASE = '/api/v1';

export type Health = {status:string;service:string;version:string;environment:string};
export type Project = {id:string;name:string;description:string;created_at:string;updated_at:string};
export type DocumentRecord = {id:string;project_id:string;filename:string;file_type:'pdf'|'docx'|'csv'|'txt';file_size:number;status:'pending'|'processing'|'indexed'|'failed';error_message:string|null;extracted_text_length:number;created_at:string;updated_at:string};
export type RetrievalResult = {chunk_id:string;document_id:string;project_id:string;filename:string;chunk_index:number;content:string;metadata:Record<string,unknown>;similarity:number};
export type AssistantAnswer = {answer:string;sources:Array<{document_id:string;filename:string;chunk_index:number;excerpt:string;similarity:number}>};
export type EvidenceCitation = {chunk_id:string;document_id:string;filename:string;chunk_index:number;quote:string;similarity:number|null};
export type ScopeOutput = {
  summary:string;
  goals:Array<{title:string;description:string;evidence:EvidenceCitation[]}>;
  deliverables:Array<{name:string;description:string;owner:string|null;due_date:string|null;status:string|null;dependencies:string[];evidence:EvidenceCitation[]}>;
  milestones:Array<{name:string;description:string;target_date:string|null;status:string|null;dependencies:string[];evidence:EvidenceCitation[]}>;
  responsibilities:Array<{owner:string;responsibility:string;due_date:string|null;evidence:EvidenceCitation[]}>;
  assumptions:string[];
  unknowns:string[];
};
export type RiskOutput = {
  summary:string;
  overall_risk_level:string;
  delivery_forecast:{status:string;forecast_date:string|null;rationale:string;evidence:EvidenceCitation[]};
  risks:Array<{title:string;category:string;description:string;probability:string;impact:string;severity:string;rationale:string;mitigation:string;affected_deliverables:string[];evidence:EvidenceCitation[]}>;
  dependency_gaps:Array<{description:string;affected_items:string[];recommendation:string;evidence:EvidenceCitation[]}>;
  unknowns:string[];
};
export type BlockerOutput = {
  summary:string;
  blockers:Array<{title:string;description:string;status:string;owner:string|null;affected_items:string[];resolution_needed:string;evidence:EvidenceCitation[]}>;
  pending_decisions:Array<{decision:string;owner:string|null;due_date:string|null;impact_if_delayed:string;evidence:EvidenceCitation[]}>;
  action_items:Array<{action:string;owner:string|null;due_date:string|null;priority:string;source:'explicit'|'recommended';rationale:string;evidence:EvidenceCitation[]}>;
  unknowns:string[];
};
export type ProjectAnalysis = {
  scope:{id:string;model:string;finished_at:string;output:ScopeOutput};
  risk:{id:string;model:string;finished_at:string;output:RiskOutput};
  blocker:{id:string;model:string;finished_at:string;output:BlockerOutput};
};
export type ScopeAnalysisRun = {id:string;model:string;finished_at:string;output:ScopeOutput};
export type RiskAnalysisRun = {id:string;model:string;finished_at:string;output:RiskOutput};
export type BlockerAnalysisRun = {id:string;model:string;finished_at:string;output:BlockerOutput};
type Envelope<T> = {data:T};

export class ApiError extends Error { constructor(message:string, public readonly status:number, public readonly headers: Headers = new Headers()) { super(message); } }

async function request<T>(path:string, init?:RequestInit):Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers:init?.body instanceof FormData?init.headers:{'Content-Type':'application/json',...init?.headers}, cache:'no-store', signal:AbortSignal.timeout(120000) });
  if (!response.ok) {
    let message=`Request failed (${response.status})`;
    try { const body=await response.json() as {detail?:string}; if(body.detail) message=body.detail; } catch { /* Safe fallback. */ }
    throw new ApiError(message,response.status,response.headers);
  }
  return response.json() as Promise<T>;
}

export async function getHealth():Promise<Health>{const data=await request<Health>('/health');if(data.status!=='healthy')throw new Error('Unhealthy response');return data;}
export async function listProjects():Promise<Project[]>{return(await request<Envelope<Project[]>>('/projects')).data;}
export async function createProject(name:string,description:string):Promise<Project>{return(await request<Envelope<Project>>('/projects',{method:'POST',body:JSON.stringify({name,description})})).data;}
export async function listDocuments(projectId:string):Promise<DocumentRecord[]>{return(await request<Envelope<DocumentRecord[]>>(`/projects/${projectId}/documents`)).data;}
export async function uploadDocument(projectId:string,file:File):Promise<DocumentRecord>{const form=new FormData();form.append('file',file);return(await request<Envelope<DocumentRecord>>(`/projects/${projectId}/documents`,{method:'POST',body:form})).data;}
export async function semanticSearch(projectId:string,query:string,topK=5,minSimilarity=0):Promise<RetrievalResult[]>{return(await request<Envelope<RetrievalResult[]>>(`/projects/${projectId}/retrieval/search`,{method:'POST',body:JSON.stringify({query,top_k:topK,min_similarity:minSimilarity})})).data;}
export async function askProjectAssistant(projectId:string,question:string):Promise<AssistantAnswer>{return(await request<Envelope<AssistantAnswer>>(`/projects/${projectId}/assistant`,{method:'POST',body:JSON.stringify({question})})).data;}
export async function runProjectAnalysis(projectId:string, resume = new URLSearchParams()):Promise<ProjectAnalysis>{return(await request<Envelope<ProjectAnalysis>>(`/projects/${projectId}/analysis?${resume}`,{method:'POST'})).data;}
export async function getProjectAnalysis(projectId:string):Promise<ProjectAnalysis>{return(await request<Envelope<ProjectAnalysis>>(`/projects/${projectId}/analysis`)).data;}
export async function runScopeAgent(projectId:string):Promise<ScopeAnalysisRun>{return(await request<Envelope<ScopeAnalysisRun>>(`/projects/${projectId}/analysis/scope`,{method:'POST'})).data;}
export async function getScopeAgent(projectId:string):Promise<ScopeAnalysisRun>{return(await request<Envelope<ScopeAnalysisRun>>(`/projects/${projectId}/analysis/scope`)).data;}
export async function runRiskAgent(projectId:string):Promise<RiskAnalysisRun>{return(await request<Envelope<RiskAnalysisRun>>(`/projects/${projectId}/analysis/risks`,{method:'POST'})).data;}
export async function getRiskAgent(projectId:string):Promise<RiskAnalysisRun>{return(await request<Envelope<RiskAnalysisRun>>(`/projects/${projectId}/analysis/risks`)).data;}
export async function runBlockerAgent(projectId:string):Promise<BlockerAnalysisRun>{return(await request<Envelope<BlockerAnalysisRun>>(`/projects/${projectId}/analysis/blockers`,{method:'POST'})).data;}
export async function getBlockerAgent(projectId:string):Promise<BlockerAnalysisRun>{return(await request<Envelope<BlockerAnalysisRun>>(`/projects/${projectId}/analysis/blockers`)).data;}
export async function downloadAgentPdf(projectId:string,kind:'scope'|'risk'|'blocker'):Promise<void>{
  const segment=kind==='scope'?'scope':kind==='risk'?'risks':'blockers';
  const response=await fetch(`${API_BASE}/projects/${projectId}/analysis/${segment}/pdf`);
  if(!response.ok){let message=`PDF export failed (${response.status})`;try{const body=await response.json() as {detail?:string};if(body.detail)message=body.detail;}catch{}throw new Error(message);}
  const blob=await response.blob(),url=URL.createObjectURL(blob),anchor=document.createElement('a');
  anchor.href=url;anchor.download=`${kind}-analysis.pdf`;document.body.appendChild(anchor);anchor.click();anchor.remove();URL.revokeObjectURL(url);
}

export type ProjectReport = {
  text: string;
  sources: {document_id: string; filename: string; chunk_index: number; excerpt: string}[];
};

export async function generateReport(projectId: string): Promise<ProjectReport> {
  const result = await request<Envelope<ProjectReport>>(`/projects/${projectId}/report`, {method: 'POST'});
  return result.data;
}
