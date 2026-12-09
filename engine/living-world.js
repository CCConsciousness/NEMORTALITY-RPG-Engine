export const DAY=1440;
export function freshWorld(){return {version:1,minute:420,seed:42};}
export function advanceWorld(s,minutes){if(!Number.isSafeInteger(minutes)||minutes<0||!Number.isSafeInteger(s.minute+minutes))throw new Error('Invalid time advance');return {...s,minute:s.minute+minutes};}
export function worldView(s){const day=Math.floor(s.minute/DAY)+1,m=s.minute%DAY,h=Math.floor(m/60);const phase=h<6?'night':h<9?'dawn':h<17?'day':h<20?'dusk':'night';const n=((Math.imul(day,1664525)+Math.imul(s.seed,1013904223))>>>0)%10;return {day,hour:h,minute:m%60,phase,weather:n<6?'clear':n<9?'cloudy':'rain',weekday:(day-1)%7,schoolOpen:(day-1)%7<5&&h>=8&&h<15,aquaticOpen:h>=7&&h<20,traffic:h>=7&&h<9||h>=16&&h<18?'busy':'quiet'};}
export function restWorld(s){return {...s,minute:(Math.floor(s.minute/DAY)+1)*DAY+420};}
export function restoreWorld(s){return s?.version===1&&Number.isSafeInteger(s.minute)&&s.minute>=0&&Number.isSafeInteger(s.seed)?s:freshWorld();}
export function clockLabel(s){const v=worldView(s);return 'Day '+v.day+' · '+String(v.hour).padStart(2,'0')+':'+String(v.minute).padStart(2,'0')+' · '+v.weather;}
