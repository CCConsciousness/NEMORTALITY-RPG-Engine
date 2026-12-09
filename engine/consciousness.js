export const dimensions=Object.freeze(['awareness','wisdom','discipline','integrity','compassion','courage','equanimity']);
const clamp=n=>Math.max(0,Math.min(100,n));
export function freshCharacter(){return {version:1,traits:Object.fromEntries(dimensions.map(k=>[k,50])),decisions:[],habits:{},reflections:[]};}
export function applyDecision(state,event){
 if(!event||typeof event.id!=='string'||!event.id||typeof event.choice!=='string'||!event.choice)throw new Error('Invalid decision');
 if(state.decisions.some(d=>d.id===event.id))return state;
 const effects=event.effects??{};
 for(const [k,v] of Object.entries(effects))if(!dimensions.includes(k)||!Number.isFinite(v)||Math.abs(v)>5)throw new Error('Invalid trait effect');
 const traits={...state.traits};
 for(const k of dimensions)traits[k]=clamp(traits[k]+(effects[k]??0));
 const habits={...state.habits};const key=JSON.stringify([event.context??'general',event.choice]);habits[key]=(habits[key]??0)+1;
 return {...state,traits,habits,decisions:[...state.decisions,{id:event.id,choice:event.choice,context:event.context??'general',effects:{...effects}}]};
}
export function reflect(state,entry){if(typeof entry!=='string'||!entry.trim())return state;return {...state,reflections:[...state.reflections,entry.trim().slice(0,2000)]};}
export function profile(state){return dimensions.map(k=>({dimension:k,value:state.traits[k],observations:state.decisions.filter(d=>Object.hasOwn(d.effects,k)).length}));}
export function teachingFocus(state){const observed=profile(state).filter(p=>p.observations>=3);return observed.sort((a,b)=>a.value-b.value)[0]?.dimension??'awareness';}
export function restoreCharacter(raw){try{const s=typeof raw==='string'?JSON.parse(raw):raw;if(s?.version!==1||!Array.isArray(s.decisions)||!Array.isArray(s.reflections)||!s.habits||!dimensions.every(k=>Number.isFinite(s.traits?.[k])&&s.traits[k]>=0&&s.traits[k]<=100))return freshCharacter();return s;}catch{return freshCharacter();}}
