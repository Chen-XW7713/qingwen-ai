"""Optional local inference/API backend. Browser mode works without this backend."""
import os, re, time, threading, hashlib
from pathlib import Path
from collections import OrderedDict
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env')
os.environ.setdefault('HF_HOME',str(ROOT/'models'))
os.environ.setdefault('HF_HUB_DISABLE_XET','1')
MODEL=os.getenv('DETECTOR_MODEL','yuchuantian/AIGC_detector_zhv3')
_model=None; _tokenizer=None; _lock=threading.Lock(); _cache=OrderedDict()
app=FastAPI(title='清文 API',docs_url=None,redoc_url=None)

@app.middleware('http')
async def origin_guard(request:Request,call_next):
    if request.method=='POST':
        origin=request.headers.get('origin')
        if origin and origin.rstrip('/')!=str(request.base_url).rstrip('/'):
            return JSONResponse({'detail':'不允许跨站请求。'},status_code=403)
        length=request.headers.get('content-length','0')
        if not length.isdigit() or int(length)>60000:
            return JSONResponse({'detail':'请求过大。'},status_code=413)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control']='no-store'
    return response

class TextInput(BaseModel):
    text:str=Field(min_length=1,max_length=6000)
    mode:str=Field(default='academic',pattern='^(academic|general)$')

def chunks(text):
    result=[];start=0
    while start<len(text):
        end=min(start+280,len(text))
        if end<len(text):
            for j in range(end-1,start+160,-1):
                if text[j] in '。！？；\n':end=j+1;break
        result.append({'start':start,'end':end,'text':text[start:end]});start=end
    if len(result)>1 and len(result[-1]['text'])<80:
        tail=result.pop();result[-1]['end']=tail['end'];result[-1]['text']+=tail['text']
    return result

def load_detector():
    global _model,_tokenizer
    if _model is None:
        import torch
        from transformers import AutoTokenizer,AutoModelForSequenceClassification
        torch.set_num_threads(min(4,os.cpu_count() or 1))
        model_path=str(ROOT/'models'/'detector') if (ROOT/'models'/'detector'/'pytorch_model.bin').exists() else MODEL
        _tokenizer=AutoTokenizer.from_pretrained(model_path,trust_remote_code=False)
        _model=AutoModelForSequenceClassification.from_pretrained(model_path,trust_remote_code=False).eval()

@app.get('/api/health')
def health():
    return {'status':'ok','detector':MODEL,'detector_loaded':_model is not None,'rewrite_configured':bool(os.getenv('LLM_API_KEY'))}

@app.post('/api/detect')
def detect(payload:TextInput):
    text=payload.text
    if len(re.sub(r'\s','',text))<80:raise HTTPException(422,'请输入至少80个非空白字符。')
    key=hashlib.sha256(text.encode()).hexdigest()
    with _lock:
        if key in _cache:return _cache[key]
        try:
            load_detector()
            import torch
            start=time.perf_counter();segments=[]
            for item in chunks(text):
                if not item['text'].strip():continue
                inputs=_tokenizer(item['text'],return_tensors='pt',truncation=True,max_length=512)
                with torch.inference_mode():score=float(torch.softmax(_model(**inputs).logits,dim=-1)[0,1])
                segments.append({**item,'score':score,'chars':len(re.sub(r'\s','',item['text'])),'level':'high' if score>=.8 else 'medium' if score>=.5 else 'low'})
            total=sum(s['chars'] for s in segments); high=sum(s['chars'] for s in segments if s['level']=='high')
            result={'segments':segments,'ratio':high/total if total else 0,'total':total,'seconds':time.perf_counter()-start,'model':'MPU 中文 v3 · PyTorch CPU','threshold':.8,'engine':'server'}
            _cache[key]=result
            while len(_cache)>12:_cache.popitem(last=False)
            return result
        except Exception as exc:
            raise HTTPException(503,'本机模型加载或推理失败，请切换浏览器模式重试。') from exc

@app.post('/api/rewrite')
async def rewrite(payload:TextInput):
    key=os.getenv('LLM_API_KEY')
    if not key:raise HTTPException(503,'尚未配置改写 API。可在运行设置切换浏览器轻量模型，或在本机 .env 配置 LLM_API_KEY。')
    system='你是中文编辑。减少套话和重复，改善表达，保留所有事实、数字、单位、专名、引用及结论的不确定性。不能编造来源或补写数据。只输出一版改写正文，不加标题或解释。'+('保持学术语气与专业术语。' if payload.mode=='academic' else '保持原文的语气和用途。')
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response=await client.post(os.getenv('LLM_BASE_URL','https://api.deepseek.com').rstrip('/')+'/chat/completions',headers={'Authorization':'Bearer '+key},json={'model':os.getenv('LLM_MODEL','deepseek-flash'),'messages':[{'role':'system','content':system},{'role':'user','content':payload.text}],'max_tokens':3500,'temperature':.3})
            response.raise_for_status();data=response.json();text=data['choices'][0]['message']['content']
        if not isinstance(text,str) or not text.strip():raise ValueError('empty output')
        return {'text':text.strip(),'engine':os.getenv('LLM_MODEL','deepseek-flash')+' · API 改写'}
    except Exception as exc:
        raise HTTPException(502,'改写服务请求失败，请检查服务端模型配置、余额和网络后重试。') from exc

app.mount('/',StaticFiles(directory=ROOT/'web',html=True),name='web')
