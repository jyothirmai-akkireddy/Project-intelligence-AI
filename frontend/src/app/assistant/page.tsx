"use client";
import {useState} from "react";
import {Bot, ChevronDown, FileText, LoaderCircle, Send, Sparkles} from "lucide-react";
import {EmptyProject, useWorkspace} from "@/components/workspace";
import {askProjectAssistant, type AssistantAnswer} from "@/lib/api";

const suggestions=["What are the most important delivery risks?","Summarize upcoming milestones and owners.","What blockers or pending decisions need attention?"];

export default function AssistantPage(){
  const {project,indexedCount,loading}=useWorkspace();
  const [question,setQuestion]=useState(""),[answer,setAnswer]=useState<AssistantAnswer|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  if(!project)return <EmptyProject/>;
  async function ask(value=question){const clean=value.trim();if(!clean||busy||!project)return;setQuestion(clean);setBusy(true);setError("");try{setAnswer(await askProjectAssistant(project.id,clean));}catch(e){setError(e instanceof Error?e.message:"The assistant could not answer.");}finally{setBusy(false);}}
  return <section className="assistant-shell">
    <div className="assistant-hero"><div className="assistant-icon"><Bot size={28}/></div><div><span className="agent-kicker">PROJECT-GROUNDED AI</span><h2>Ask your project intelligence</h2><p>Answers are generated from indexed evidence in <strong>{project.name}</strong>, with source passages attached.</p></div></div>
    <div className="assistant-suggestions">{suggestions.map(item=><button key={item} disabled={!indexedCount||busy} onClick={()=>void ask(item)}><Sparkles size={14}/>{item}</button>)}</div>
    <form className="assistant-composer" onSubmit={e=>{e.preventDefault();void ask();}}><textarea aria-label="Ask the project assistant" value={question} onChange={e=>setQuestion(e.target.value)} maxLength={1000} placeholder="Ask about scope, delivery dates, risks, blockers, owners or next actions…"/><button className="primary" disabled={loading||!indexedCount||busy||question.trim().length<2}>{busy?<LoaderCircle className="animate-spin" size={17}/>:<Send size={17}/>} {busy?"Analyzing evidence…":"Ask assistant"}</button></form>
    {!loading&&!indexedCount&&<p className="error">Upload and index a project document before asking questions.</p>}{error&&<p className="error" role="alert">{error}</p>}
    {answer&&<article className="assistant-answer" aria-live="polite"><header><Bot size={20}/><div><span>AI Assistant</span><small>Grounded in {answer.sources.length} source passage{answer.sources.length===1?"":"s"}</small></div></header><div className="assistant-copy">{answer.answer.split("\n").filter(Boolean).map((line,i)=><p key={i}>{line}</p>)}</div><div className="assistant-sources"><h3>Evidence used</h3>{answer.sources.map((source,i)=><details key={`${source.document_id}-${source.chunk_index}-${i}`}><summary><FileText size={15}/><span>{source.filename}<small>Passage {source.chunk_index+1} · {(source.similarity*100).toFixed(0)}% match</small></span><ChevronDown size={14}/></summary><blockquote>{source.excerpt}</blockquote></details>)}</div></article>}
  </section>;
}
