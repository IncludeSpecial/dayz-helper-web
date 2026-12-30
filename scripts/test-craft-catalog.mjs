import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFile } from 'node:fs/promises'
import ts from 'typescript'
const source=await readFile(new URL('../utils/craft-catalog.ts',import.meta.url),'utf8')
const compiled=ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText
const {parseCraftCatalog,searchCraftRecipes,normalizeCraftFavorites}=await import('data:text/javascript;base64,'+Buffer.from(compiled).toString('base64'))
const rev='a'.repeat(40), base='https://github.com/BohemiaInteractive/DayZ-Script-Diff'
const make=(id, title, category, ingredients, results)=>({id,title,category,ingredients:[{classes:ingredients,label:'Предметы'}],results,notes:['Только тестовая запись'],sourcePath:'scripts/test.c',sourceUrl:base+'/blob/'+rev+'/scripts/test.c'})
const data={schema:'dayz-craft-recipes-v1',gameBuild:'1.30.164484',scriptRevision:128487,sourceRevision:rev,sourceDate:'2026-12-15',sourceUrl:base+'/tree/'+rev,license:'DPL',licenseUrl:'https://example.org/license',attribution:'Test',recipes:[make('fixture-food','Тестовая пища','food',['TestFood'],[{className:'TestResult',label:'Результат'}]),make('fixture-repair','Тестовый ремонт','repair',['TestRepair'],[])]}
test('validate source and accept result-free repair without invented output',()=>{
 const catalog=parseCraftCatalog(data)
 assert.equal(catalog.recipes.length,2)
 assert.equal(catalog.recipes[1].results.length,0)
 assert.throws(()=>parseCraftCatalog({...data,recipes:[{...data.recipes[0],sourceUrl:'https://example.org/fake'}]}))
 assert.throws(()=>parseCraftCatalog({...data,recipes:[{...data.recipes[0],category:'constructor'}]}))
 assert.throws(()=>parseCraftCatalog({...data,recipes:[data.recipes[0],data.recipes[0]]}))
})
test('search class, result, Russian words, category and only favorites',()=>{
 const {recipes}=parseCraftCatalog(data)
 assert.equal(searchCraftRecipes(recipes,'testresult')[0].id,'fixture-food')
 assert.equal(searchCraftRecipes(recipes,'testrepair ремонт')[0].id,'fixture-repair')
 assert.equal(searchCraftRecipes(recipes,'','repair').length,1)
 assert.equal(searchCraftRecipes(recipes,'',undefined,true,['fixture-food']).length,1)
 assert.deepEqual(normalizeCraftFavorites(['fixture-repair','fixture-repair','invalid'],recipes),['fixture-repair'])
})
