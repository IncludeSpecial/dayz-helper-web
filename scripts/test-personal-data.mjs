import test from 'node:test'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/personal-data.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {backup,parseNotes,mergeNotes,parsePasswords,mergePasswords,parseDefaults,generateCodes,csvCell,readBackup}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const n={id:'a',title:'Test',content:'1234',createdAt:'2026-12-30T00:00:00.000Z'}
const p={password:'0123',source:'door',date:'2026-12-30T00:00:00.000Z'}
test('notes legacy and versioned backups, idempotent additive restore',()=>{
  assert.deepEqual(parseNotes([n]),[n])
  assert.deepEqual(parseNotes(JSON.parse(backup('dayz-notes',[n]))),[n])
  const m=mergeNotes([n],[n,{...n,content:'4567'}],()=> 'b')
  assert.deepEqual(m,[n,{...n,id:'b',content:'4567'}])
  assert.deepEqual(mergeNotes(m,[n,{...n,content:'4567'}],()=> 'c'),m)
  assert.throws(()=>parseNotes([n,{...n,content:22}]))
  assert.throws(()=>parseNotes([n,{...n,createdAt:'invalid'}]))
  assert.throws(()=>parseNotes(JSON.parse(backup('dayz-passwords',[p]))))
})
test('password JSON exact leading zeros and isolated backup',()=>{
  assert.deepEqual(parsePasswords(JSON.parse(backup('dayz-passwords',[p]))),[p])
  assert.deepEqual(mergePasswords([p],[p,{...p,password:'0000'}]),[p,{...p,password:'0000'}])
  assert.throws(()=>parsePasswords([p,{...p,password:123}]))
  assert.throws(()=>parsePasswords([p,{...p,password:'x123'}]))
  assert.throws(()=>parseDefaults({length:3,count:3.5,source:''}))
  assert.throws(()=>parsePasswords(JSON.parse(backup('dayz-notes',[n]))))
})
test('Web Crypto codes are unique exact-width digits and reject malformed counts',()=>{
  const values=generateCodes(3,100)
  assert.equal(new Set(values).size,100)
  assert.ok(values.every(x=>/^\d{3}$/.test(x)))
  for(const count of [NaN,0,1.2,101])assert.throws(()=>generateCodes(3,count))
  assert.throws(()=>generateCodes(2,1))
  assert.equal(csvCell('=2+2'),'"\'=2+2"')
})
test('oversize file rejected before parsing',async()=>{
  await assert.rejects(readBackup({size:6000000,text:async()=>{throw new Error('must not read')}}))
})
