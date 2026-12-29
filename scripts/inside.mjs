// Finds what the closed body of a car hides, so that the app doesn't draw it: node scripts/inside.mjs cars/KEY   -> cars/KEY/model/inside.json
// Looks at the car from N x N directions, with every part that stands in the way in its place. About 10 minutes. Again after any change to a 3D file
import fs from 'fs';import path from 'path';import {start} from './serve.mjs';import {modelsOf} from './models-of.mjs';
const dir=process.argv[2].replace(/\/$/,''),N=24;process.env.APP||=process.cwd();
const {g,end}=await start(300,200,false,{car:path.basename(dir)});await g.evaluate(()=>garage.debug.stop());await g.waitForFunction('garage.loaded()',{timeout:290000});await g.evaluate(()=>garage.debug.stop());
await g.evaluate(async N=>{
 const {THREE}=await import('/js/scene.js'),P=(await import('/'+garage.at+'data/parts.js')).default,F=(await import('/'+garage.at+'data/fitted.js')).default,U=await import('/js/unseen.js'),d=garage.debug,r=d.renderer,gl=r.getContext();
 d.set(9);r.shadowMap.autoUpdate=false;r.shadowMap.needsUpdate=false;let scene=Object.values(d.nodes)[0];while(scene.parent)scene=scene.parent;
 // parts that may be swapped or left off can't be relied on to cover anything
 const loose=new Set(Object.values(F).flatMap(f=>[...Object.values(f.takesOff||{}).flat(),...Object.values(f.poses||{}).flat().flatMap(p=>p.parts)])),own={};for(const id in P){for(const n of P[id].nodes)own[n]=id;if(P[id].spare||P[id].until)loose.add(id);for(const o of P[id].replaces||[])loose.add(o)}
 const id=n=>own[n]||own[n.replace(/_r$/,'')],names=Object.keys(d.nodes).filter(n=>d.nodes[n].visible&&id(n)),covers=n=>!loose.has(id(n))&&d.size[id(n)]>4;
 const side=s=>{const make=(o)=>new THREE.ShaderMaterial({side:s,vertexShader:'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'void main(){gl_FragColor=vec4(1.);}',...o});return{solid:make({}),ask:make({depthWrite:false,side:2})}},sides={0:side(0),1:side(1),2:side(2)};
 const box=new THREE.Box3(),meshes=[],by=new Set;scene.updateMatrixWorld(true);
 for(const n of names)for(const m of d.nodes[n].meshes){const t=[m.material].flat();m.visible=true;m.layers.set(3);meshes.push([n,m,t[0]]);if(covers(n)&&t.every(t=>!t.transparent&&!t.alphaTest&&!t.alphaMap)){by.add(n);m.userData.solid=true}}
 for(const n of by)box.expandByObject(d.nodes[n]);const all=new THREE.Box3;for(const n of names)all.expandByObject(d.nodes[n]);
 const c=all.getCenter(new THREE.Vector3),R=all.getSize(new THREE.Vector3).length()/2,cam=new THREE.OrthographicCamera(-R,R,R,-R,.1,4*R),rt=new THREE.WebGLRenderTarget(2048,2048),asked=[];
 // first the depth of what covers, then each object against it
 const pass=(ask)=>{for(const[n,m,t]of meshes){m.layers.set(ask||m.userData.solid?0:3);m.material=sides[t.side][ask?'ask':'solid'];m.renderOrder=0;m.onBeforeRender=ask?()=>{const q=gl.createQuery();gl.beginQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE,q);asked.push([n,q])}:()=>{};m.onAfterRender=ask?()=>gl.endQuery(gl.ANY_SAMPLES_PASSED_CONSERVATIVE):()=>{}}r.render(scene,cam)};
 const look=async dir=>{cam.position.set(...dir).multiplyScalar(2*R).add(c);cam.up.set(0,Math.abs(dir[1])>.9?0:1,Math.abs(dir[1])>.9?1:0);cam.lookAt(c);cam.updateMatrixWorld();cam.updateProjectionMatrix();r.setRenderTarget(rt);r.autoClear=true;r.clear();pass(false);r.autoClear=false;pass(true);r.setRenderTarget(null);gl.flush();
  while(!asked.every(([,q])=>gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE)))await new Promise(f=>setTimeout(f,5));const out=new Set;for(const[n,q]of asked){if(gl.getQueryParameter(q,gl.QUERY_RESULT))out.add(n);gl.deleteQuery(q)}asked.length=0;return out};
 const seen=[],dirs=[];for(let i=0;i<N*N;i++)dirs.push(U.direction(i%N+.5,Math.floor(i/N)+.5,N));const angle=(a,b)=>Math.acos(Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2]));
 window.lookAt=async i=>{seen[i]=await look(dirs[i])};
 window.wrapUp=()=>{const near=dirs.map((d,i)=>{const col=i%N,row=Math.floor(i/N),reach=Math.max(...[[0,0],[1,0],[0,1],[1,1]].map(([a,b])=>angle(d,U.direction(col+a,row+b,N))))+U.LEAN;return dirs.map((e,k)=>k).filter(k=>angle(d,dirs[k])<=reach)}),out={};
  for(const n of names){const bits=new Uint8Array(Math.ceil(N*N/8));let all=true;near.forEach((l,i)=>{if(l.some(k=>seen[k].has(n)))bits[i>>3]|=1<<(i&7);else all=false});if(!all)out[n]=btoa(String.fromCharCode(...bits))}
  return{N,box:[...box.min.toArray().map(v=>Math.floor(v*10)/10),...box.max.toArray().map(v=>Math.ceil(v*10)/10)],by:[...by],seen:out,counts:seen.map(s=>s.size),names:names.length}};
},N);
const t=Date.now();for(let i=0;i<N*N;i++){await g.evaluate(i=>window.lookAt(i),i);if(i%40===39)console.log(`${i+1} of ${N*N} directions, ${Math.round((Date.now()-t)/1000)} s`)}
const {counts,names,...file}=await g.evaluate(()=>window.wrapUp());await end();
fs.writeFileSync(dir+'/model/inside.json',JSON.stringify({of:modelsOf(dir),...file}).replace(/("seen":\{|",)/g,'$1\n')+'\n');
console.log(`${dir}/model/inside.json: ${file.by.length} objects cover ${Object.keys(file.seen).length} of ${names}. In sight from one direction: ${Math.min(...counts)} to ${Math.max(...counts)}`);
