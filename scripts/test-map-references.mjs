import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { parseReferenceManifest,parseReferencePoints } from '../utils/map-references.ts'
test('reference manifest permits only self-hosted known paths and actual data passes bounds',async()=>{
 const base=new URL('../public/maps/references/',import.meta.url)
 const ids=['chernarus','livonia','sakhal','nasdara']
 const sizes=[15360,12800,15360,16384]
 const raw=JSON.parse(await readFile(new URL('manifest.json',base)))
 const manifest=parseReferenceManifest(raw,ids)
 const expected=[[24,0],[21,0],[14,3],[0,32]]
 for (let i=0;i<ids.length;i++) {
   let j=0
   for (const kind of ['reference','underground']) {
     const json=JSON.parse(await readFile(new URL(manifest.regions[ids[i]][kind].split('/').at(-1),base)))
     assert.equal(parseReferencePoints(json,ids[i],kind,sizes[i]).length,expected[i][j++])
   }
 }
 assert.throws(()=>parseReferenceManifest({...raw,regions:{livonia:{reference:'https://example.com/evil'}}},ids))
})
test('point parser rejects duplicate ids and invalid world bounds',()=>{
 const point={id:'a',label:'Place',x:0,y:-15,z:100}
 const data={schema:1,region:'livonia',kind:'reference',points:[point]}
 assert.deepEqual(parseReferencePoints(data,'livonia','reference',12800),[{...point,kind:'reference'}])
 assert.throws(()=>parseReferencePoints({...data,points:[point,point]},'livonia','reference',12800))
 assert.throws(()=>parseReferencePoints({...data,points:[{...point,z:12801}]},'livonia','reference',12800))
 assert.throws(()=>parseReferencePoints(data,'sakhal','reference',15360))
})
