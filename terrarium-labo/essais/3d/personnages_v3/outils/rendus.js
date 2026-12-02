// node outils/rendus.js [filtre]  -- serveur : python3 -m http.server 8793 à la racine terrarium-labo
const {chromium}=require(process.env.PLAYWRIGHT_DIR||'/opt/node-tools/node_modules/playwright');
const BASE='http://127.0.0.1:'+(process.env.PORT||8793)+'/essais/3d/personnages_v3/controle.html?ui=0&';
const OUT=process.env.OUT||(__dirname+'/../rendus/');
const jobs=[];
for(const p of ['michael','onyx','lewis']){
 jobs.push([`${p}_buste_face.png`,`perso=${p}&vue=buste`]);
 jobs.push([`${p}_buste_34.png`,`perso=${p}&vue=34`]);
 jobs.push([`${p}_visage.png`,`perso=${p}&vue=visage`]);
 jobs.push([`${p}_visage34.png`,`perso=${p}&vue=visage34`]);
 jobs.push([`${p}_profil.png`,`perso=${p}&vue=profil`]);
 jobs.push([`${p}_profil_buste.png`,`perso=${p}&vue=profil_buste`]);
 jobs.push([`${p}_gros.png`,`perso=${p}&vue=gros`]);
 jobs.push([`${p}_dessus.png`,`perso=${p}&vue=dessus`]);
 jobs.push([`${p}_repos.png`,`perso=${p}&vue=buste&clip=Repos`]);
}
(async()=>{
 const b=await chromium.launch({args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--allow-file-access-from-files']});
 const only=process.argv[2];
 for(const [f,qs] of jobs){ if(only&&!f.includes(only))continue;
  const p=await b.newPage({viewport:{width:540,height:960}});
  p.on('pageerror',e=>console.log('PE',String(e).slice(0,200)));
  await p.goto(BASE+qs+(process.env.EXTRA||''));
  try{await p.waitForFunction('window.__done',null,{timeout:90000});await p.screenshot({path:OUT+f});console.log('ok',f);}catch(e){console.log('FAIL',f)}
  await p.close();}
 await b.close();})();
