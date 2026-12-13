/* ===== Carregador do pessoa.js =====
   O pessoa.js é um script clássico: roda na hora e publica window.PESSOA, lendo window.THREE (o three.js com alguns complementos
   juntos). Este módulo monta esse window.THREE e injeta o script; depois, o avatar.js pode carregar pessoas.

     import { carregarMotores } from './motores/personagens/carregar.js';
     await carregarMotores(['pessoa']);                       // → { THREE, PESSOA }
     const { carregarPessoa } = await import('./motores/personagens/avatar.js');

   Precisa de 'three' e 'three/addons/' no importmap (three@0.186.1). */
import * as TRES from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

/* nome → [arquivo (relativo a esta pasta), global que ele publica] */
export const SCRIPTS = { pessoa:['pessoa.js', 'PESSOA'] };

/* o THREE que os scripts clássicos leem: o three.js mais os complementos que eles usam */
export function instalarThree(){
  if(!window.THREE || !window.THREE.mergeGeometries) window.THREE = Object.assign({}, TRES, { GLTFLoader, mergeGeometries, mergeVertices });
  return window.THREE; }

const carregados = new Map();
function script(src){ if(carregados.has(src)) return carregados.get(src);
  const p = new Promise((ok, erro) => { const s = document.createElement('script'); s.src = src; s.async = false; s.onload = ok; s.onerror = () => erro(new Error('não carregou ' + src)); document.head.appendChild(s); });
  carregados.set(src, p); return p; }

/* carrega os scripts pedidos; devolve os globais publicados e o THREE. base: esta pasta (padrão) */
export async function carregarMotores(nomes = ['pessoa'], { base = new URL('./', import.meta.url).href } = {}){
  instalarThree();
  for(const n of nomes){ const d = SCRIPTS[n]; if(!d) throw new Error('motor desconhecido: ' + n); await script(new URL(d[0], base).href); }
  const out = { THREE:window.THREE }; for(const n of nomes) out[SCRIPTS[n][1]] = window[SCRIPTS[n][1]]; return out; }
