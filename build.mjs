import {mkdir,readFile,writeFile,copyFile} from 'node:fs/promises';
const files=['index.html','style.css','app.js','inference-worker.js','favicon.svg'];
const assets={};for(const file of files)assets['/'+file]={body:await readFile(new URL('./web/'+file,import.meta.url),'utf8'),type:file.endsWith('.html')?'text/html; charset=utf-8':file.endsWith('.css')?'text/css; charset=utf-8':file.endsWith('.svg')?'image/svg+xml':'text/javascript; charset=utf-8'};
await mkdir(new URL('./dist/server/',import.meta.url),{recursive:true});
const code=`const assets=${JSON.stringify(assets)};
export default {async fetch(request,env){const url=new URL(request.url);if(url.pathname==='/api/health')return Response.json({status:'ok',engine:'browser',rewrite_configured:!!env.LLM_API_KEY});if(url.pathname.startsWith('/api/'))return Response.json({detail:'托管版使用浏览器本地模型。请在运行设置中选择浏览器模式。'},{status:503});const file=assets[url.pathname==='/'?'/index.html':url.pathname];if(!file)return new Response('Not found',{status:404});return new Response(file.body,{headers:{'Content-Type':file.type,'X-Content-Type-Options':'nosniff','Cache-Control':'no-cache'}})}};`;
await writeFile(new URL('./dist/server/index.js',import.meta.url),code);
// Sites metadata is optional and private to each deployment.
try {
 await readFile(new URL('./.openai/hosting.json',import.meta.url));
 await mkdir(new URL('./dist/.openai/',import.meta.url),{recursive:true});
 await copyFile(new URL('./.openai/hosting.json',import.meta.url),new URL('./dist/.openai/hosting.json',import.meta.url));
} catch (error) { if (error.code !== 'ENOENT') throw error; }
console.log('Built browser-inference Worker.');
