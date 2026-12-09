export const catalog=Object.freeze(Object.fromEntries([
['quiet-current','The Quiet Current','book','Reflect on patient practice.'],
['compass','Compass token','keepsake','Remember your freedom to choose a direction.'],
['crystal','Crystal stone','crystal','A reminder to observe before acting.'],
['journal','Journey journal','journal','Record discoveries and reflections.'],
['family-photo','Family photograph','keepsake','A personal reminder of family connections.'],
['first-journey','First Journey medallion','keepsake','Remember the beginning of your journey.']
].map(([id,name,type,description])=>[id,Object.freeze({id,name,type,description})])));
export function freshInventory(){return {version:1,items:[],discoveries:[],equipped:null};}
export function discover(s,id,source,day){if(!Object.hasOwn(catalog,id)||typeof source!=='string'||!source.trim()||!Number.isSafeInteger(day)||day<1)throw new Error('Invalid discovery');if(s.items.some(i=>i.id===id))return s;return {...s,items:[...s.items,{id,read:false}],discoveries:[...s.discoveries,{id,source,day}]};}
export function inspect(s,id){return s.items.some(i=>i.id===id)?catalog[id]:null;}
export function readBook(s,id){if(inspect(s,id)?.type!=='book')return s;return {...s,items:s.items.map(i=>i.id===id?{...i,read:true}:i)};}
export function equip(s,id){if(id!==null&&!['keepsake','crystal'].includes(inspect(s,id)?.type))return s;return {...s,equipped:id};}
export function listItems(s,type){return s.items.filter(i=>!type||catalog[i.id].type===type).map(i=>({...catalog[i.id],...i}));}
export function restoreInventory(s){if(s?.version!==1||!Array.isArray(s.items)||!Array.isArray(s.discoveries)||!s.items.every(i=>i&&Object.hasOwn(catalog,i.id)&&typeof i.read==='boolean')||new Set(s.items.map(i=>i.id)).size!==s.items.length)return freshInventory();return {...s,equipped:s.items.some(i=>i.id===s.equipped&&['keepsake','crystal'].includes(catalog[i.id].type))?s.equipped:null};}
