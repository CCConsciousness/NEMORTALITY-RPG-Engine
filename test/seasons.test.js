import test from 'node:test';
import assert from 'node:assert/strict';
import {seasonAt,gardenCount} from '../engine/seasons.js';
test('seasonal cycle is deterministic and repeats',()=>{assert.deepEqual([0,30,60,90,120].map(d=>seasonAt(d*1440).name),['spring','summer','autumn','winter','spring']);assert.equal(seasonAt(30*1440-1).name,'spring')});
test('gardens grow within bounds and become dormant in winter',()=>{assert.equal(gardenCount(0),2);assert.equal(gardenCount(45*1440),12);assert.equal(gardenCount(75*1440),6);assert.equal(gardenCount(100*1440),0)});
