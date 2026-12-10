import test from 'node:test';
import assert from 'node:assert/strict';
import {advanceSimulation} from '../engine/simulation.js';
import {freshWorld,advanceWorld} from '../engine/living-world.js';
import {freshEmotions} from '../engine/emotions.js';
import {freshConsequences} from '../engine/consequences.js';
test('simulation coordinates clock, community and day',()=>{
 const s={world:freshWorld(),emotional:freshEmotions(),events:freshConsequences()};
 let calls=0;
 const next=advanceWorld(s.world,1440);
 advanceSimulation(s,next,()=>{calls++;assert.equal(s.world.minute,next.minute)});
 assert.equal(s.day,2);assert.equal(calls,1);assert.equal(s.simulation.transitions,1);
 advanceSimulation(s,next,()=>{calls++});
 assert.equal(s.simulation.transitions,1);
 assert.throws(()=>advanceSimulation(s,freshWorld(),()=>{}));
});
