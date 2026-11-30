import { pipeline, env } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1';
env.allowLocalModels = false;
env.backends.onnx.wasm.numThreads = 1;
const DETECTOR = 'krito2025/aigc-detector-zh-onnx';
const REVISION = '315d8c250a6a18cfaef2f12079522b41a4d9ae8f';
let classifier, generator;
const progress = (id) => (p) => postMessage({id,type:'progress',message:p.file || '准备模型',progress:Number.isFinite(p.progress)?p.progress:null,status:p.status});
function splitText(text) {
 const chars=Array.from(text), chunks=[]; let start=0;
 while(start<chars.length){let end=Math.min(start+280,chars.length);if(end<chars.length){for(let j=end-1;j>start+160;j--){if(/[。！？；\n]/.test(chars[j])){end=j+1;break;}}}chunks.push({start,end,text:chars.slice(start,end).join('')});start=end;}
 if(chunks.length>1 && Array.from(chunks.at(-1).text).length<80){const tail=chunks.pop();chunks.at(-1).end=tail.end;chunks.at(-1).text+=tail.text;}
 return chunks;
}
self.onmessage=async({data})=>{
 const {id,action,text,mode}=data;
 try {
  if(action==='detect'){
   classifier ||= await pipeline('text-classification',DETECTOR,{dtype:'q8',device:'wasm',revision:REVISION,progress_callback:progress(id)});
   const chunks=splitText(text); const segments=[];const started=performance.now();
   for(let i=0;i<chunks.length;i++){
    const chunk=chunks[i];if(!chunk.text.trim())continue;
    postMessage({id,type:'progress',message:`分析片段 ${i+1} / ${chunks.length}`,progress:100*i/chunks.length,status:'inference'});
    const outputs=await classifier(chunk.text,{top_k:null,truncation:true,max_length:512});
    const scores=Array.isArray(outputs[0])?outputs[0]:outputs;
    const ai=scores.find(x=>/AI_Generated|LABEL_1|^AI$/i.test(x.label));
    if(!ai || !Number.isFinite(ai.score))throw new Error('模型类别映射不匹配，已停止统计。');
    segments.push({...chunk,score:ai.score,chars:Array.from(chunk.text.replace(/\s/gu,'')).length,level:ai.score>=.8?'high':ai.score>=.5?'medium':'low'});
   }
   const total=segments.reduce((s,x)=>s+x.chars,0),high=segments.filter(x=>x.level==='high').reduce((s,x)=>s+x.chars,0);
   postMessage({id,type:'done',result:{segments,ratio:total?high/total:0,total,seconds:(performance.now()-started)/1000,model:'MPU 中文 v3 · ONNX q8 · '+REVISION.slice(0,7),threshold:.8,engine:'browser'}});
  } else if(action==='rewrite'){
   postMessage({id,type:'progress',message:'准备轻量改写模型；首次下载可能需要数分钟',progress:null});
   generator ||= await pipeline('text-generation','onnx-community/Qwen2.5-0.5B-Instruct',{dtype:'q4',device:'wasm',revision:'22942cb7d7ba4cc81bb4673549ca4d4614469b5e',progress_callback:progress(id)});
   postMessage({id,type:'progress',message:'本机正在生成改写，请稍候…',progress:null});
   const system='你是中文编辑。把用户提供的文字改写得清楚自然，减少套话和重复。保留事实、数字、单位、人名、引用和原文观点，不增加信息，不把可能改为确定。'+(mode==='academic'?'保持学术语气和专业术语。':'保持原文的语气和用途。')+'只输出一版改写正文，不解释、不加标题，不评论AI检测。';
   const out=await generator([{role:'system',content:system},{role:'user',content:text}],{max_new_tokens:640,do_sample:false,repetition_penalty:1.08,return_full_text:false});
   const generated=out[0]?.generated_text;const rewritten=typeof generated==='string'?generated:generated?.at(-1)?.content;
   if(!rewritten?.trim())throw new Error('模型没有返回改写正文，请重试。');
   postMessage({id,type:'done',result:{text:rewritten.trim(),engine:'Qwen2.5 0.5B · 浏览器轻量模型（质量有限）'}});
  }
 } catch(err){postMessage({id,type:'error',message:err.message||String(err)});}
};
