// usage: node shot.js '[["out.png","m=/x.glb&..."],...]'   (serveur http sur :8791 racine terrarium-labo)
const {chromium}=require('/opt/node-tools/node_modules/playwright');
(async()=>{const jobs=JSON.parse(process.argv[2]);const base=process.env.BASE||'http://127.0.0.1:8791/essais/3d/personnages/outils/view.html?';
const b=await chromium.launch({args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files']});
for(const [out,qs] of jobs){const m=/w=(\d+)/.exec(qs),h=/h=(\d+)/.exec(qs);const p=await b.newPage({viewport:{width:m?+m[1]:540,height:h?+h[1]:960}});
p.on('console',x=>{if(x.type()==='error')console.log('ERR',x.text().slice(0,200))});p.on('pageerror',e=>console.log('PE',String(e).slice(0,300)));
await p.goto(base+qs);try{await p.waitForFunction('window.__done',null,{timeout:180000});console.log(out,JSON.stringify(await p.evaluate('window.__info')));await p.screenshot({path:out});}catch(e){console.log(out,'FAIL',e.message.slice(0,100))}await p.close();}
await b.close();})();
