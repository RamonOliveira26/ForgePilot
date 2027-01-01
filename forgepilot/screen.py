HTML = """<!doctype html><html lang="pt-BR"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>ForgePilot • Projetos</title>
<style>
*{box-sizing:border-box;overflow-wrap:anywhere}body{font:1rem/1.55 system-ui;color:#172e39;background:#f2f5f4;margin:0}
header{background:#122e39;color:white;padding:1.4rem 6%;border-bottom:4px solid #53d7bb}
main{max-width:980px;margin:auto;padding:1rem}article,form{background:white;padding:1.25rem;border:1px solid #cededb;border-radius:14px;margin:1rem 0}
button,input,select{max-width:100%;padding:.7rem;font:inherit;border:1px solid #9fbbb5;border-radius:8px;margin:.25rem .25rem .25rem 0}
button{cursor:pointer;background:#006557;color:white;font-weight:600;border-color:transparent}
button:hover{background:#134437}button:disabled{opacity:.6}input{background:#fbfdfc}
:focus-visible{outline:3px solid #cc6700;outline-offset:2px}b{letter-spacing:.05em}h1,h2{margin:.25em 0}
small{display:block;color:#385665}pre{white-space:pre-wrap}summary{cursor:pointer;color:#006557}
#status{position:sticky;top:0;background:#e0efec;padding:.6rem;border-radius:8px}progress{accent-color:#007566;width:100%}
</style><header><b>◩ ForgePilot</b>　 /　 Console local</header>
<main><p role=status id=status>Use o código temporário exibido no terminal.</p>
<form id=login><label>Código de acesso <input id=key type=password required></label><button>Entrar</button></form>
<section hidden id=desk><h1>Projetos e execuções</h1>
<form id=add><label>Raiz Git local <input id=root placeholder="Vazio para demonstração"></label>
<label>Alvo <input id=target value=ForgePilot required></label><button>Cadastrar</button>
<small>O agente simulado executa apenas a demonstração integrada. Outros planos ficam em revisão.</small></form>
<label>Filtrar <input id=filter type=search></label><button id=reload>Atualizar</button><button id=exit>Sair</button>
<div id=cards></div><div id=review></div></section></main><script>
const el=id=>document.getElementById(id), note=t=>el('status').textContent=t
let csrf='', rows=[], busy=false
function node(p,tag,t){let e=document.createElement(tag);e.textContent=t;p.append(e);return e}
function button(p,t,fn){let b=node(p,'button',t);b.onclick=()=>work(fn);return b}
async function work(fn){if(busy)return;busy=true;document.body.dataset.busy='1';note('Atualizando…')
try{await fn();note('Atualizado • '+new Date().toLocaleTimeString())}
catch(e){note(navigator.onLine?e.message:'Sem conexão. Atualize ao reconectar.')}finally{busy=false;delete document.body.dataset.busy}}
function clear(){csrf='';rows=[];el('cards').replaceChildren();el('review').replaceChildren();el('desk').hidden=true;el('login').hidden=false}
async function post(body,url='/console',extra={}){
let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json','x-csrf':csrf,...extra},body:JSON.stringify(body)})
if(r.status===403){clear();throw Error('Acesso expirado. Faça novo pareamento.')}
if(!r.ok)throw Error('Operação bloqueada. Confira o plano, alvo e estado do Git.')
return r.json()}
async function refresh(){rows=await post({action:'list'});draw()}
function draw(){
async function inspectRun(job,change){
let data=await post({action:'review',job,...change}),area=el('review');area.replaceChildren()
let h=node(area,'h2','Revisão local • '+job);h.tabIndex=-1;h.focus()
node(area,'small','Revisões • '+data.changes.map(x=>x.revision.slice(0,10)).join(' → '))
button(area,'Exportar JSON',async()=>{
let doc=await post({action:'export',job}),a=document.createElement('a')
a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}))
a.download='revisao.json';a.click();URL.revokeObjectURL(a.href)})
button(area,'Filtrar lacunas',async()=>{for(let a of area.querySelectorAll('article[data-ok]'))a.hidden=!a.hidden})
let grid=node(area,'section','');grid.id='matrix'
for(let [id,cells] of Object.entries(data.matrix))node(grid,'p',id+' • '+Object.values(cells).map(c=>c.status).join(' / '))
for(let r of data.rows){
let a=node(area,'article',''),m=data.matrix[r.stage];if(!m){node(a,'pre',r.diff);continue};a.id='proof-'+r.stage
node(a,'h2',r.stage+' • '+r.file)
let link=node(a,'a','Ver evidência');link.href='#diff-'+r.stage
node(a,'p','Commit '+r.commit+' • teste '+r.checks)
let pre=node(a,'pre',r.diff+(r.truncated?'…':''));pre.id='diff-'+r.stage
node(a,'p',Object.entries(m).map(([k,c])=>k+' · '+c.status).join(' / '))
if(['approved','not_applicable'].includes(m.accepted.status))a.dataset.ok='1'
else for(let label of ['Homologar','Não aplicável'])button(a,label,async()=>{
let reason=label==='Homologar'?null:prompt('Justificativa obrigatória')
if(label!=='Homologar'&&!reason?.trim())throw Error('Justifique a decisão')
if(confirm(label+' '+r.stage+'?'))await inspectRun(job,{action:'assess',revision:data.revision,item:r.stage,commit:r.commit,reason})})
}}
let out=el('cards');out.replaceChildren()
for(let r of rows.filter(x=>x.label.toLowerCase().includes(el('filter').value.toLowerCase()))){
let a=node(out,'article',''),v=r.view,s=r.stats
node(a,'h2',r.label);node(a,'small',r.job+' • Fila '+r.state)
let total=v?.order.length||0
node(a,'p',(r.completed||0)+' de '+total+' etapas • '+(r.last||'Sem evidência'))
let bar=node(a,'progress','');bar.max=total||1;bar.value=r.completed||0;bar.setAttribute('aria-label','Etapas concluídas')
node(a,'p','Esforço solicitado High • observado indisponível • tempo '+(r.seconds==null?'indisponível':r.seconds+' s')+' • previsão '+(s?'concluída':'sem histórico'))
node(a,'small','Tokens '+(s?.tokens??'sem medição')+' • custo '+(s?.cost??'desconhecido')+' • bytes por aprovação '+(s?.bytes??'indisponíveis'))
if(v){node(a,'p','Versão '+v.approval.slice(0,10)+' • anterior '+(v.previous?.slice(0,10)||'nenhuma')+' • +'+v.added.length+' / −'+v.removed.length)
node(a,'small',Object.keys(v.blocked).length?'Conflitos • '+JSON.stringify(v.blocked):'Validado • '+v.order.join(', '))}
let send=async (action,source)=>{await post({job:r.job,approval:v?.approval,action,source});await refresh()}
if(!r.permit){
let f=node(a,'input','');f.type='file';f.accept='.md';f.setAttribute('aria-label','Plano Markdown')
button(a,'Importar e validar',async()=>{if(!f.files.length&&!r.fixture)throw Error('Selecione o plano');await send('import',await f.files[0]?.text())})
if(v&&!Object.keys(v.blocked).length)button(a,'Aprovar',async()=>{if(confirm('Aprovar a versão '+v.approval+'?'))await send('approve')})
}else if(r.state==='ready'||r.state==='queued')button(a,'Iniciar',async()=>{if(confirm('Executar no Git descartável?'))await send('start')})
else if(!s)node(a,'p','Em espera • execução restrita ao cenário integrado')
if(s)button(a,'Revisar execução',()=>inspectRun(r.job))
if(s){let d=node(a,'details','');node(d,'summary','Inspecionar seleção e economia')
for(let x of r.selection)node(d,'p',x.stage+' • '+x.reference+' → '+x.bytes+' bytes • redução '+(x.reference-x.bytes)+' • exclusões '+x.removed)}
}
if(!out.childElementCount)node(out,'p','Nenhum projeto encontrado.')}
el('login').onsubmit=e=>{e.preventDefault();work(async()=>{let k=el('key').value;el('key').value=''
csrf=(await post({},'/session',{'x-pairing':k})).csrf;el('login').hidden=true;el('desk').hidden=false;await refresh()})}
el('add').onsubmit=e=>{e.preventDefault();work(async()=>{await post({action:'register',root:el('root').value,target:el('target').value});await refresh()})}
el('filter').oninput=draw;el('reload').onclick=()=>work(refresh)
el('exit').onclick=()=>work(async()=>{await post({},'/logout');clear()})
window.addEventListener('offline',()=>note('Sem conexão'))
</script></html>"""
