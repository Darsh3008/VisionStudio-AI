import test from 'node:test';import assert from 'node:assert/strict';import {validate} from './validation.js';
const tool={fields:[{id:'n',type:'number',default:2,min:1,max:4},{id:'mode',type:'select',default:'a',options:['a','b']}]};
test('defaults and unknown fields dropped',()=>assert.deepEqual(validate(tool,{junk:'bad'}),{n:2,mode:'a'}));
test('range enforced',()=>assert.throws(()=>validate(tool,{n:9})));
test('enum enforced',()=>assert.throws(()=>validate(tool,{mode:';rm'})));
