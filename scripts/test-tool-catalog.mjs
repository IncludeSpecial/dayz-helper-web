import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/tool-catalog.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {toolCatalog, searchTools, normalizeToolIds, addRecent}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
test('all 10 distinct tools discoverable with sensible aliases',()=>{
 assert.equal(toolCatalog.length,10)
 assert.equal(new Set(toolCatalog.map(t=>t.path)).size,10)
 assert.equal(searchTools('  морЗЕ  ')[0].path,'/radio')
 assert.equal(searchTools('секундомер')[0].path,'/timer')
 assert.equal(searchTools('крафт')[0].path,'/craft')
 assert.equal(searchTools('отсчет')[0].path,'/timer')
 assert.equal(searchTools('x z')[0].path,'/map')
 assert.deepEqual(searchTools('notfound-no-such'),[])
})
test('untrusted local state is sanitized and recency is deduplicated/capped',()=>{
 assert.deepEqual(normalizeToolIds(['https://outside.test','/map','/map',null,'/radio']),['/map','/radio'])
 assert.deepEqual(normalizeToolIds({path:'/map'}),[])
 assert.deepEqual(addRecent(['/map','/raid','/radio'],'/radio'),['/radio','/map','/raid'])
 assert.equal(addRecent(toolCatalog.map(t=>t.path),'/raid').length,6)
 assert.deepEqual(addRecent(['/map'],'/unknown'),['/map'])
})
