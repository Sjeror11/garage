import p from 'puppeteer-core';import fs from 'fs';import http from 'http';import path from 'path';
const A=process.env.APP,T={'.js':'text/javascript','.html':'text/html','.json':'application/json','.css':'text/css'};
// `car`: a car of cars/index.js, without it the first one. For that one it waits until the engine bay is in
export async function start(w,h,dark,{dpr=1,version='opus',saveCar=true,car='',touch=false}={}){
 const srv=http.createServer((q,s)=>{let u=decodeURIComponent(q.url.split('?')[0]);if(u=='/')u='/index.html';fs.readFile(path.join(A,u),(e,d)=>{if(e){s.writeHead(404);return s.end()}if(u=='/index.html')d=Buffer.from(d.toString().replace(/<link rel="(preconnect|stylesheet)" href="https[^>]*>/g,''));if(u.endsWith('/data/car.js'))d=Buffer.from(d.toString().replace(/saveCar: \w+/,'saveCar: '+saveCar));s.writeHead(200,{'content-type':T[path.extname(u)]||'application/octet-stream'});s.end(d)})}).listen(0);
 const b=await p.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],protocolTimeout:600000});
 const g=await b.newPage();g.on('console',m=>{if(!/GPU stall|404/.test(m.text()))console.log('>',m.text().slice(0,300))});g.on('pageerror',e=>console.log('ERR',e.message));
 await g.evaluateOnNewDocument(v=>{try{localStorage.getItem('garage-version')||localStorage.setItem('garage-version',JSON.stringify(v))}catch{}},version);
 await g.setViewport({width:w,height:h,deviceScaleFactor:dpr,isMobile:touch,hasTouch:touch});await g.emulateMediaFeatures([{name:'prefers-color-scheme',value:dark?'dark':'light'}]);await g.goto(`http://localhost:${srv.address().port}/${car&&'?car='+car}`);await g.waitForFunction(car?"window.garage?.ready()":"window.garage?.hasNode('body')",{timeout:290000});
 return{g,b,end:async()=>{await b.close();srv.close()}};
}
