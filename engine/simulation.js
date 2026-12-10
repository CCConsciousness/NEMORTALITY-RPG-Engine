import {recover} from './emotions.js';
import {advanceEvents} from './consequences.js';
import {worldView} from './living-world.js';
// One authoritative game-time transition; rendering never advances the clock.
export function advanceSimulation(state,target,community){
 const start=state.world.minute,end=target.minute;
 if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||end<start||target.seed!==state.world.seed)throw Error('Invalid simulation transition');
 if(typeof community!=='function')throw Error('Missing community stage');
 const emotional=end===start?state.emotional:recover(state.emotional,end-start);
 const events=advanceEvents(state.events,end);
 const view=worldView(target);
 state.world=target;state.emotional=emotional;state.events=events;state.day=view.day;
 community();
 const previous=state.simulation?.transitions;
 state.simulation={version:1,minute:end,transitions:(Number.isSafeInteger(previous)&&previous>=0?previous:0)+(end>start?1:0)};
 return view;
}
