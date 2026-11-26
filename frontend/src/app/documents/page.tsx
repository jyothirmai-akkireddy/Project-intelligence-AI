"use client";
import {useState,type FormEvent} from "react";
import {AlertCircle,CheckCircle2,FileText,LoaderCircle,UploadCloud} from "lucide-react";
import {EmptyProject,useWorkspace} from "@/components/workspace";
import {uploadDocument} from "@/lib/api";
function formatBytes(bytes:number){if(bytes<1024)return`${bytes} B`;if(bytes<1048576)return`${(bytes/1024).toFixed(1)} KB`;return`${(bytes/1048576).toFixed(1)} MB`}

export default function Documents(){
 const {project:selectedProject,documents,loading:documentsLoading,reload}=useWorkspace();
 const [uploading,setUploading]=useState(false),[error,setError]=useState("");
 const [selectedFile,setSelectedFile]=useState<File|null>(null);
 if(!selectedProject)return <EmptyProject/>;
 async function handleUpload(event:FormEvent<HTMLFormElement>){
    event.preventDefault();
    if(!selectedFile||!selectedProject)return;
    const form=event.currentTarget;
    setUploading(true);setError("");
    try{await uploadDocument(selectedProject.id,selectedFile);setSelectedFile(null);form.reset();reload();}
    catch(e){setError(e instanceof Error?e.message:"Upload failed");}
    finally{setUploading(false);}
 }
 return <>{error&&<p className="error" role="alert">{error}</p>}<section id="documents" className="mt-6 grid gap-5 xl:grid-cols-[0.75fr_1.25fr]">
     <form onSubmit={handleUpload} className="rounded-2xl border border-slate-800 bg-slate-900 p-6"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold tracking-widest text-indigo-400">UPLOAD</p><h2 className="mt-2 text-xl font-semibold">Upload a document</h2></div><UploadCloud className="text-indigo-400"/></div><label className="mt-5 block cursor-pointer rounded-2xl border border-dashed border-slate-600 bg-slate-950/70 p-7 text-center hover:border-indigo-500"><input type="file" className="sr-only" accept=".pdf,.docx,.csv,.txt" onChange={e=>setSelectedFile(e.target.files?.[0]??null)}/><FileText className="mx-auto text-slate-500"/><span className="mt-3 block text-sm font-medium">{selectedFile?selectedFile.name:'Choose PDF, DOCX, CSV or TXT'}</span><span className="mt-1 block text-xs text-slate-500">Maximum file size: 20 MiB</span></label><button disabled={!selectedFile||uploading} className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold hover:bg-indigo-500 disabled:opacity-50">{uploading?<LoaderCircle className="animate-spin" size={17}/>:<UploadCloud size={17}/>}Upload document</button></form>
     <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold tracking-widest text-indigo-400">DOCUMENTS</p><h2 className="mt-2 text-xl font-semibold">{selectedProject.name}</h2></div>{documentsLoading&&<LoaderCircle className="animate-spin text-slate-500"/>}</div><div className="mt-5 space-y-3">{!documentsLoading&&!documents.length?<p className="rounded-xl border border-dashed border-slate-700 p-8 text-center text-sm text-slate-500">No documents uploaded yet.</p>:documents.map(d=><article key={d.id} className="flex flex-col gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-4 sm:flex-row sm:items-center"><div className="rounded-lg bg-slate-800 p-2"><FileText size={18}/></div><div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{d.filename}</p><p className="mt-1 text-xs text-slate-500">{d.file_type.toUpperCase()} · {formatBytes(d.file_size)} · {d.extracted_text_length.toLocaleString()} characters</p>{d.error_message&&<p className="mt-1 text-xs text-red-300">{d.error_message}</p>}</div><span className={`inline-flex items-center gap-1.5 self-start rounded-full px-2.5 py-1 text-xs font-medium sm:self-auto ${d.status==='indexed'?'bg-emerald-500/15 text-emerald-300':d.status==='failed'?'bg-red-500/15 text-red-300':'bg-amber-500/15 text-amber-300'}`}>{d.status==='indexed'?<CheckCircle2 size={13}/>:d.status==='failed'?<AlertCircle size={13}/>:<LoaderCircle size={13}/>} {d.status}</span></article>)}</div></div>
    </section> </>;}