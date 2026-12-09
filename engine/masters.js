import {teachingFocus} from './consciousness.js';
export const mentors=Object.freeze([
{id:'gardener',name:'The Gardener',place:'park',hours:[7,18],themes:['compassion','equanimity'],prompt:'What happens when you offer kindness without expecting recognition?'},
{id:'librarian',name:'The Librarian',place:'library',hours:[9,17],themes:['wisdom','awareness'],prompt:'What evidence might change your mind about something you believe?'},
{id:'coach',name:'The Swimming Instructor',place:'aquatic',hours:[7,20],themes:['discipline','courage'],prompt:'How could you practice something difficult without comparing yourself to others?'},
{id:'caretaker',name:'The Caretaker',place:'school',hours:[8,15],themes:['integrity','awareness'],prompt:'What would you choose if nobody could see your actions?'}
].map(m=>Object.freeze({...m,hours:Object.freeze(m.hours),themes:Object.freeze(m.themes)})));
export function freshMentors(){return {version:1,encounters:[]};}
export function availableMentors(world,place,memory){return mentors.filter(m=>m.place===place&&world.hour>=m.hours[0]&&world.hour<m.hours[1]&&!memory.encounters.some(e=>e.mentor===m.id&&e.day===world.day));}
export function beginEncounter(character,world,place,memory){const focus=teachingFocus(character);const available=availableMentors(world,place,memory);const m=available.find(m=>m.themes.includes(focus))??available[0];if(!m)return null;return {id:m.id+':'+world.day,mentor:m.id,day:world.day,name:m.name,prompt:m.prompt,focus:m.themes.includes(focus)?focus:m.themes[0],options:['Reflect','Ask a question','Return later']};}
export function respond(memory,encounter,choice){if(!encounter||!encounter.options.includes(choice))throw new Error('Invalid response');if(choice==='Return later'||memory.encounters.some(e=>e.id===encounter.id))return memory;return {...memory,encounters:[...memory.encounters,{id:encounter.id,mentor:encounter.mentor,day:encounter.day,choice,focus:encounter.focus}]};}
export function followUp(encounter,choice){if(!encounter.options.includes(choice))throw new Error('Invalid response');return choice==='Reflect'?'Consider one small action you can try today.':choice==='Ask a question'?'What part of this question feels uncertain to you?':'You are welcome to return when you wish.';}
