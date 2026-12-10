// Agency records distinguish reflection from action; neither is a moral ranking.
export function restoreAgency(raw){
 const entries=Array.isArray(raw?.entries)?raw.entries.filter(e=>e&&typeof e.id==='string'&&typeof e.choice==='string').slice(-200):[];
 return {version:1,entries};
}
export function recordAgency(state,event){
 const s=restoreAgency(state);
 if(typeof event?.id!=='string'||typeof event.choice!=='string'||!event.id||!event.choice)throw Error('Invalid agency event');
 if(s.entries.some(e=>e.id===event.id))return s;
 return {...s,entries:[...s.entries,{id:event.id,choice:event.choice,context:String(event.context??''),emotion:String(event.emotion??'unknown'),intensity:Math.max(0,Math.min(100,Number(event.intensity)||0)),reflected:event.reflected===true,minute:Number(event.minute)||0}].slice(-200)};
}
export function agencySummary(state){
 const entries=restoreAgency(state).entries;
 return {total:entries.length,reflected:entries.filter(e=>e.reflected).length,recent:entries.slice(-5)};
}
