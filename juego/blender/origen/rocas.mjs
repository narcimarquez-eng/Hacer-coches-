import {Document,NodeIO} from '@gltf-transform/core';import {createRequire} from 'node:module';
const M='/home/user/narcimarquez-eng/mundos-2.0/';const E=createRequire(import.meta.url)(M+'js/escenario-core.js');const {mallaFormacion}=await import(M+'js/geo/formaciones-malla.js');
const d=new Document(),b=d.createBuffer(),sc=d.createScene(),mt=d.createMaterial('roca_mundos').setRoughnessFactor(.95).setMetallicFactor(0);let t=0;
for(const [f,q] of Object.entries(E.AFLORAMIENTOS.nuevas))for(const s of [3,8]){const m=mallaFormacion({kind:q.kind,form:q.form,semilla:s,lod:'mid',raiz:.7,cajas:true});if(!m)continue;const n=m.positions.length/3;
const p=d.createPrimitive().setMaterial(mt).setAttribute('POSITION',d.createAccessor().setType('VEC3').setArray(new Float32Array(m.positions)).setBuffer(b)).setAttribute('NORMAL',d.createAccessor().setType('VEC3').setArray(new Float32Array(m.normals)).setBuffer(b));
if(m.colors)p.setAttribute('COLOR_0',d.createAccessor().setType(m.colors.length/n===4?'VEC4':'VEC3').setArray(new Float32Array(m.colors)).setBuffer(b));const ix=m.indices||m.index;if(ix)p.setIndices(d.createAccessor().setType('SCALAR').setArray(new Uint32Array(ix)).setBuffer(b));
const tr=(ix?ix.length:n)/3;t+=tr;console.log(f,s,n,tr,JSON.stringify(q.caja));sc.addChild(d.createNode(`${f}_${s}`).setMesh(d.createMesh(`${f}_${s}`).addPrimitive(p)))}
await new NodeIO().write('rocas0.glb',d);console.log(t);
