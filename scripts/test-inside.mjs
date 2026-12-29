// Whether the car looks the same without what its closed body hides, from many sides: APP=$PWD [CAR=key] node scripts/test-inside.mjs FOLDER [how many] [first]
// Up to 100 of 345,600 pixels may differ: edges that touch flicker between two objects at the same depth
import fs from 'fs';import {start} from './serve.mjs';
const [out,count=24,first=0]=process.argv.slice(2);fs.mkdirSync(out,{recursive:true});const {g,end}=await start(720,480,false,{car:process.env.CAR||''});let bad=0;const ok=(n,v,x='')=>{if(!v)bad++;console.log(v?'ok  ':'FAIL',n,x)};
await g.evaluate(()=>garage.debug.stop());await g.waitForFunction('garage.loaded()',{timeout:290000});await g.evaluate(()=>{const d=garage.debug;d.stop();d.set(9);
 const gl=d.renderer.getContext(),shot=on=>{d.brisk(on);d.draw(1000.2,false);const b=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,b);return[b,d.renderer.info.render.calls]};
 // the same picture with and without: how many pixels differ, and the number of objects drawn
 window.compare=()=>{d.controls.update();d.brisk(true);d.draw(1000,true);const holds=d.holds(),[a,n]=shot(true),[b,m]=shot(false);let diff=0;for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>24)diff++;d.brisk(true);return{holds,diff,n,m}}});
let sum=[0,0];for(let i=+first;i<+first+ +count;i++){const r=await g.evaluate(i=>{const d=garage.debug,f=k=>Math.abs(Math.sin((i+1)*k)*43758.5453)%1,a=f(12.9898)*7,y=f(78.233)*1.7-.7,far=14+f(37.719)*50,L=Math.hypot(1,y);
  d.controls.target.set((f(3.17)-.5)*8,-2+f(5.71)*2,-10+(f(9.13)-.5)*22);d.camera.position.set(Math.cos(a)*far/L,y*far/L,Math.sin(a)*far/L).add(d.controls.target);d.camera.lookAt(d.controls.target);return{...window.compare(),far}},i);
 sum[0]+=r.n;sum[1]+=r.m;if(r.diff>100)await g.evaluate(()=>garage.debug.draw(1000,true)),await g.screenshot({path:`${out}/view-${i}.png`});ok('view '+i,r.diff<=100,`${r.diff} pixels differ, ${r.n} of ${r.m} objects, ${r.far.toFixed(0)} away${r.holds?'':', everything drawn'}`)}
console.log(`on average ${(sum[0]/count).toFixed(0)} of ${(sum[1]/count).toFixed(0)} objects`);await end();process.exit(bad?1:0);
