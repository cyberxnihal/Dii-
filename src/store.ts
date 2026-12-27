import {create} from 'zustand';import {persist} from 'zustand/middleware';
export type Scene='load'|'portal'|'home'|'stars'|'gifts'|'quest'|'cake'|'room'|'letter'|'sibling'|'finale';
type Q='low'|'medium'|'high';
export const useSave=create<{done:number;quality:Q;complete:(n:number)=>void;setQ:(q:Q)=>void;reset:()=>void}>()(persist(set=>({
done:0,quality:(navigator.hardwareConcurrency||4)<=4?'low':'medium',
complete:n=>set(s=>({done:Math.max(s.done,n)})),setQ:quality=>set({quality}),reset:()=>set({done:0})}),{name:'pragya-exe'}));