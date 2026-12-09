import {test} from 'node:test';
import assert from 'node:assert/strict';
import {move} from '../engine/grid.js';
test('movement and collision',()=>{const map=[[0,1],[0,0]],p={x:0,y:0};assert.deepEqual(move(map,p,1,0),p);assert.deepEqual(move(map,p,0,1),{x:0,y:1});assert.deepEqual(move(map,p,-1,0),p);});
