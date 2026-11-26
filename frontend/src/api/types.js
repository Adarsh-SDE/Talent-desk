/** @typedef {"Applied"|"Screened"|"Interviewed"|"Selected"|"Joined"|"Rejected"} CandidateStage */
/** @typedef {"Open"|"On hold"|"Closed"} JobStatus */
/** @typedef {{id:number,title:string,client_name:string,location:string,openings:number,status:JobStatus,created_at:string,stage_counts:Record<CandidateStage,number>}} Job */
/** @typedef {{id:number,name:string,email:string,phone:string|null,current_ctc:number|null,expected_ctc:number|null,notice_days:number,job_id:number,stage:CandidateStage,updated_at:string}} Candidate */
/** @typedef {{id:number,candidate_id:number,from_stage:CandidateStage|null,to_stage:CandidateStage,changed_by:{id:number,email:string},created_at:string}} StageEvent */
/** @typedef {{items:StageEvent[]}} StageEventList */
/** @typedef {{id:number,filename:string,status:"pending"|"processing"|"ready"|"failed",error:string|null,page_count:number|null,created_at:string,uploaded_by:{id:number,email:string}}} Document */
/** @typedef {{label:string,document_id:number,filename:string,page:number,chunk_index:number,snippet:string}} Source */
/** @typedef {{name:string,args:Record<string,unknown>,status:"done"|"error"}} ChatToolCall */
/** @typedef {{answer:string,sources:Source[],tool_calls:ChatToolCall[]}} ChatResponse */
/** @typedef {{code:string,message:string,details?:Array<{field:string,message:string}>}} ApiErrorBody */
/** @template T @typedef {{items:T[],total:number,page:number,page_size:number}} Page */
