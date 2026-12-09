import {freshCharacter,restoreCharacter} from './consciousness.js';
import {freshWorld,restoreWorld} from './living-world.js';
import {freshMentors} from './masters.js';
import {freshQuests} from './quests.js';
import {freshInventory,restoreInventory} from './inventory.js';
import {freshLife,restoreLife} from './life.js';
export const MEMORY_KEY='yodabuntu-campaign-v1';
export function freshMemory(){return {version:1,character:freshCharacter(),world:freshWorld(),mentors:freshMentors(),quests:freshQuests(),inventory:freshInventory(),life:freshLife(),events:[]};}
export function remember(s,event){if(!event||typeof event.id!=='string'||!event.id.trim()||typeof event.kind!=='string')throw new Error('Invalid event');if(s.events.some(e=>e.id===event.id))return s;return {...s,events:[...s.events,{id:event.id,kind:event.kind,minute:s.world.minute,detail:typeof event.detail==='string'?event.detail.slice(0,2000):''}]};}
export function recall(s,kind){return s.events.filter(e=>!kind||e.kind===kind);}
export function decodeMemory(raw){try{const s=JSON.parse(raw);if(s?.version!==1||!Array.isArray(s.events)||!s.events.every(e=>e&&typeof e.id==='string'&&typeof e.kind==='string')||s.mentors?.version!==1||!Array.isArray(s.mentors.encounters)||s.quests?.version!==1||!['active','completed','deferred'].every(k=>Array.isArray(s.quests[k])))return null;return {...s,character:restoreCharacter(s.character),world:restoreWorld(s.world),inventory:restoreInventory(s.inventory),life:restoreLife(s.life)};}catch{return null;}}
export function saveMemory(storage,s){try{const raw=JSON.stringify(s);if(!decodeMemory(raw))return false;storage.setItem(MEMORY_KEY,raw);return true;}catch{return false;}}
export function loadMemory(storage){try{return decodeMemory(storage.getItem(MEMORY_KEY));}catch{return null;}}
export function clearMemory(storage,confirmed){if(confirmed!==true)return false;try{storage.removeItem(MEMORY_KEY);return true;}catch{return false;}}
