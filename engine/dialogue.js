export const conversations=Object.freeze({
 discernment:{start:'opening',nodes:{
 opening:{text:'How do you decide whether a teaching is worth following?',choices:[{id:'evidence',text:'Examine the evidence',next:'evidence'},{id:'experience',text:'Consider my experience',next:'experience'},{id:'question',text:'Question the teaching',next:'question'},{id:'leave',text:'Return later',next:null}]},
 evidence:{text:'What evidence would change your mind?',choices:[{id:'finish',text:'Consider this privately',next:null}]},
 experience:{text:'Could another person experience the same situation differently?',choices:[{id:'finish',text:'Consider this privately',next:null}]},
 question:{text:'Which assumption would you like to examine?',choices:[{id:'finish',text:'Consider this privately',next:null}]}
 }}
});
export function freshDialogue(){return {version:1,active:null,history:[],journal:[]};}
export function beginDialogue(s,id,session){if(s.active||!Object.hasOwn(conversations,id)||typeof session!=='string'||!session.trim()||s.history.some(e=>e.session===session))return s;return {...s,active:{id,session,node:conversations[id].start}};}
export function currentDialogue(s){const a=s.active;if(!a)return null;const n=conversations[a.id]?.nodes[a.node];return n?{text:n.text,choices:n.choices.map(c=>({id:c.id,text:c.text}))}:null;}
export function chooseDialogue(s,id){const a=s.active;if(!a)return s;const c=conversations[a.id]?.nodes[a.node]?.choices.find(x=>x.id===id);if(!c)return s;return {...s,active:c.next?{...a,node:c.next}:null,history:[...s.history,{session:a.session,conversation:a.id,node:a.node,choice:id}]};}
export function leaveDialogue(s){return {...s,active:null};}
export function writeReflection(s,id,text){if(typeof id!=='string'||!id.trim()||typeof text!=='string'||!text.trim()||s.journal.some(e=>e.id===id))return s;return {...s,journal:[...s.journal,{id,text:text.trim().slice(0,4000)}]};}
export function deleteReflection(s,id){return {...s,journal:s.journal.filter(e=>e.id!==id)};}
export function restoreDialogue(s){if(s?.version!==1||!Array.isArray(s.history)||!Array.isArray(s.journal)||!s.journal.every(e=>e&&typeof e.id==='string'&&typeof e.text==='string')||!s.history.every(e=>e&&typeof e.session==='string'&&conversations[e.conversation]?.nodes[e.node]?.choices.some(c=>c.id===e.choice)))return freshDialogue();return {...s,active:s.active&&typeof s.active.session==='string'&&conversations[s.active.id]?.nodes[s.active.node]?s.active:null};}
