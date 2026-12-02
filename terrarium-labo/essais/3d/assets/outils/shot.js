const {chromium}=require('/opt/node-tools/node_modules/playwright');
(async()=>{const jobs=JSON.parse(process.argv[2]);
const b=await chromium.launch({args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files']});
for(const [out,qs] of jobs){const p=await b.newPage({viewport:{width:540,height:960}});p.on('console',m=>{if(m.type()==='error')console.log('ERR',m.text().slice(0,200))});p.on('pageerror',e=>console.log('PE',String(e).slice(0,300)));
await p.goto('http://127.0.0.1:8777/view.html?'+qs);try{await p.waitForFunction('window.__done',null,{timeout:120000});console.log(out,JSON.stringify(await p.evaluate('window.__info')));await p.screenshot({path:out});}catch(e){console.log(out,'FAIL',e.message.slice(0,100))}await p.close();}
await b.close();})();
