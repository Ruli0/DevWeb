// Rendus de contrôle : node outils/rendus.js   (serveur http sur :8791 à la racine terrarium-labo)
const {chromium}=require(process.env.PLAYWRIGHT_DIR||'/opt/node-tools/node_modules/playwright');
const BASE='http://127.0.0.1:8791/essais/3d/personnages/controle.html?ui=0&';
const OUT=__dirname+'/../rendus/';
const jobs=[];
for(const p of ['michael','onyx','lewis']){
 jobs.push([`${p}_buste_face.png`,`perso=${p}&vue=buste`]);
 jobs.push([`${p}_buste_34.png`,`perso=${p}&vue=34`]);
 jobs.push([`${p}_visage.png`,`perso=${p}&vue=visage`]);
 jobs.push([`${p}_repos.png`,`perso=${p}&vue=buste&clip=Repos`]);
}
(async()=>{
 const b=await chromium.launch({args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files']});
 const only=process.argv[2];
 for(const [f,qs] of jobs){ if(only&&!f.includes(only))continue;
  const p=await b.newPage({viewport:{width:540,height:960}});
  p.on('pageerror',e=>console.log('PE',String(e).slice(0,200)));
  await p.goto(BASE+qs);
  try{await p.waitForFunction('window.__done',null,{timeout:90000});await p.screenshot({path:OUT+f});console.log('ok',f,JSON.stringify(await p.evaluate('window.__info')));}catch(e){console.log('FAIL',f)}
  await p.close();}
 await b.close();})();
