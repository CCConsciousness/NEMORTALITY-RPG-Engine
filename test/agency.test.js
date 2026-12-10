import test from 'node:test';
import assert from 'node:assert/strict';
import {restoreAgency,recordAgency,agencySummary} from '../engine/agency.js';
test('agency preserves choice and reflection without duplicate events',()=>{
 const a=recordAgency(restoreAgency(null),{id:'one',choice:'listen',reflected:true,intensity:120});
 const b=recordAgency(a,{id:'one',choice:'leave'});
 assert.equal(agencySummary(b).total,1);
 assert.equal(agencySummary(b).reflected,1);
 assert.equal(b.entries[0].choice,'listen');
 assert.equal(b.entries[0].intensity,100);
 assert.equal(restoreAgency(JSON.parse(JSON.stringify(b))).entries.length,1);
});
test('direct decisions are valid and not automatically reflected',()=>{
 const a=recordAgency(null,{id:'two',choice:'observe'});
 assert.equal(agencySummary(a).reflected,0);
});
