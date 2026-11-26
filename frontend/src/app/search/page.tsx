"use client";
import {useState,type FormEvent} from "react";
import {Search,LoaderCircle} from "lucide-react";
import {semanticSearch,type RetrievalResult} from "@/lib/api";
import {useWorkspace,EmptyProject} from "@/components/workspace";
export default function DocumentSearch(){
 const {project:selectedProject,indexedCount}=useWorkspace();
 const [query,setQuery]=useState(""),[results,setResults]=useState<RetrievalResult[]>([]);
 const [searching,setSearching]=useState(false),[searched,setSearched]=useState(false),[error,setError]=useState("");
 if(!selectedProject)return <EmptyProject/>;
 async function handleSearch(e:FormEvent){
    e.preventDefault();if(!selectedProject||!query.trim())return;
    setSearching(true);setSearched(false);setError("");setResults([]);
    try{setResults(await semanticSearch(selectedProject.id,query.trim()));setSearched(true);}
    catch(e){setError(e instanceof Error?e.message:"Search failed");}finally{setSearching(false);}
 }
 return <>{error&&<p role="alert" className="error">{error}</p>}    <section id="retrieval" className="mt-6 rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8"><div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div><p className="text-xs font-semibold tracking-widest text-indigo-400">DOCUMENT SEARCH</p><h2 className="mt-2 text-2xl font-semibold">Search documents in {selectedProject.name}</h2><p className="mt-2 text-sm text-slate-400">Find source passages by topic, deadline or owner.</p></div></div><form onSubmit={handleSearch} className="mt-6 flex flex-col gap-3 sm:flex-row"><input aria-label="Semantic search query" value={query} onChange={e=>setQuery(e.target.value)} maxLength={2000} required placeholder="Ask about risks, decisions, owners, or deadlines…" className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-slate-950 px-4 py-3"/><button disabled={searching||!query.trim()||indexedCount===0} className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold hover:bg-indigo-500 disabled:opacity-50">{searching?<LoaderCircle className="animate-spin" size={17}/>:<Search size={17}/>}Search</button></form>{indexedCount===0&&<p className="mt-3 text-xs text-amber-300">Upload and index a document before searching.</p>}
     <div className="mt-6 space-y-4" aria-live="polite">{searched&&!results.length&&<p>No matching passages found.</p>}{results.map((r,index)=><article key={r.chunk_id} className="rounded-2xl border border-slate-800 bg-slate-950/70 p-5"><div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-2 text-sm font-medium"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-indigo-500/15 text-xs text-indigo-300">{index+1}</span>{r.filename}<span className="text-xs font-normal text-slate-500">chunk {r.chunk_index}</span></div><span className="rounded-full bg-indigo-500/15 px-3 py-1 text-xs font-semibold text-indigo-300">{(r.similarity*100).toFixed(1)}% match</span></div><p className="mt-4 whitespace-pre-wrap text-sm leading-7 text-slate-300">{r.content}</p></article>)}</div>
    </section>
</>;}