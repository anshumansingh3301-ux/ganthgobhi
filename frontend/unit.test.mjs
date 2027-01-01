import test from 'node:test'
import assert from 'node:assert/strict'
import {blend} from './src/blend.mjs'
test('endpoint weights',()=>{assert.equal(blend(1,0,100),1);assert.equal(blend(.9,.2,0),.2)})
test('equal blend',()=>assert.equal(blend(.9,.3,50),.6))
test('invalid weights',()=>{for(const w of [-1,101,NaN])assert.throws(()=>blend(0,1,w))})
