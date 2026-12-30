import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
import {parseVegetationManifest,parseVegetationShard,vegetationKeys} from '../utils/map-vegetation.ts'
const terrains=[{id:'chernarus',size:15360},{id:'livonia',size:12800},{id:'sakhal',size:15360},{id:'nasdara',size:16384}]
const base=new URL('../public/maps/vegetation/',import.meta.url)
test('all generated vegetation shards validate declared counts and bounds',async()=>{
 execFileSync(process.execPath,['scripts/build-vegetation-shards.mjs'],{cwd:new URL('../',import.meta.url)})
 const raw=JSON.parse(await readFile(new URL('manifest.json',base)))
 const manifest=parseVegetationManifest(raw,terrains)
 let count=0
 for(const [region,spec] of Object.entries(manifest.regions))
  for(const [key,cell] of Object.entries(spec.cells)){
   const data=JSON.parse(await readFile(new URL(cell.url.replace('/maps/vegetation/',''),base)))
   count+=parseVegetationShard(data,manifest.revision,region,spec,key).length
  }
 assert.equal(count,421208)
 const spec=manifest.regions.livonia
 assert.deepEqual(vegetationKeys(spec,{minX:100,maxX:800,minZ:200,maxZ:1000}),['0:0'])
 const rawCopy=JSON.parse(JSON.stringify(raw));rawCopy.regions.livonia.cells['0:0'].url='https://invalid.example/'
 assert.throws(()=>parseVegetationManifest(rawCopy,terrains))
 const data=JSON.parse(await readFile(new URL('livonia/x0/z0.json',base)))
 assert.throws(()=>parseVegetationShard({...data,revision:'bad'},manifest.revision,'livonia',spec,'0:0'))
 data.points[0][0]=200000
 assert.throws(()=>parseVegetationShard(data,manifest.revision,'livonia',spec,'0:0'))
})
