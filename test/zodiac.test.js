import test from 'node:test';
import assert from 'node:assert/strict';
import {western,chinese,zodiacEntry} from '../engine/zodiac.js';
test('all zodiac traditions contain twelve distinct signs',()=>{for(const tradition of ['western','chinese','esoteric'])assert.equal(new Set(Array.from({length:12},(_,i)=>zodiacEntry(tradition,i)[1])).size,12)});
test('navigation wraps in both directions',()=>{assert.equal(zodiacEntry('western',12),western[0]);assert.equal(zodiacEntry('chinese',-1),chinese[11]);assert.equal(zodiacEntry('esoteric',-12),western[0])});
