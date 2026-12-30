import {test} from 'node:test'
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,mkdtempSync,mkdirSync,cpSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import path from 'node:path'
const root=path.resolve(import.meta.dirname,'..')
test('all official Chernarus CE loot hulls and shard hashes validate',()=>{
  execFileSync(process.execPath,['scripts/build-loot-extents-shards.mjs'],{cwd:root})
  const m=JSON.parse(readFileSync(path.join(root,'public/maps/loot-extents/manifest.json')))
  assert.equal(m.count,5012);assert.equal(Object.keys(m.cells).length,56);assert.equal(m.maxReach,35)
  let count=0;const ids=new Set()
  for(const [key,c] of Object.entries(m.cells)){
    const bytes=readFileSync(path.join(root,'public',c.url));assert.equal(createHash('sha256').update(bytes).digest('hex'),c.sha256)
    const s=JSON.parse(bytes);assert.equal(s.cellX+':'+s.cellZ,key);assert.equal(s.features.length,c.count)
    for(const f of s.features){assert.ok(!ids.has(f.id));ids.add(f.id);count++;assert.ok(f.hull.length>=3&&f.pointCount>=3&&f.yMin<=f.yMax)}
  }assert.equal(count,m.count)
})
test('pack corruption rejected on existing valid build',()=>{
 const dir=mkdtempSync(path.join(tmpdir(),'loot-extents-test-'))
 try{
  mkdirSync(path.join(dir,'scripts'),{recursive:true})
  cpSync(path.join(root,'scripts/build-loot-extents-shards.mjs'),path.join(dir,'scripts/build-loot-extents-shards.mjs'))
  cpSync(path.join(root,'data/loot-extents-packs'),path.join(dir,'data/loot-extents-packs'),{recursive:true})
  const run=()=>execFileSync(process.execPath,['scripts/build-loot-extents-shards.mjs'],{cwd:dir,stdio:'pipe'})
  run()
  const file=path.join(dir,'data/loot-extents-packs/chernarus.json.gz'),b=readFileSync(file);b[50]^=1;writeFileSync(file,b)
  assert.throws(run,/Loot extents source hash mismatch/)
 }finally{rmSync(dir,{recursive:true,force:true})}
})
test('client parser and buffered boundary selection, all actual shards', async()=>{
 const {parseLootExtentManifest, parseLootExtentShard, visibleLootExtentKeys}=await import('../utils/map-loot-extents.ts')
 const raw=JSON.parse(readFileSync(path.join(root,'public/maps/loot-extents/manifest.json')))
 const m=parseLootExtentManifest(raw)
 for(const [key,c] of Object.entries(m.cells)){
  const s=JSON.parse(readFileSync(path.join(root,'public',c.url)))
  assert.equal(parseLootExtentShard(s,m,key).features.length,c.count)
  const bad=structuredClone(s);bad.features[0].hull[0][0]=-1
  assert.throws(()=>parseLootExtentShard(bad,m,key))
 }
 assert.ok(visibleLootExtentKeys(m,{minX:2040,maxX:2050,minZ:5000,maxZ:5010}).every(k=>k in m.cells))
 assert.throws(()=>parseLootExtentManifest({...raw,count:0}))
})
test('close-up Chernarus fixture distinguishes current point hulls from historical rectangles',()=>{
 const m=JSON.parse(readFileSync(path.join(root,'public/maps/loot-extents/manifest.json')))
 const near=(name,x,z)=>Object.values(m.cells).flatMap(c=>JSON.parse(readFileSync(path.join(root,'public',c.url))).features).find(f=>f.className===name&&Math.hypot(f.x-x,f.z-z)<.002)
 const house=near('Land_House_1W09',13445.294,6342.524)
 assert.ok(house)
 assert.equal(house.pointCount,23);assert.equal(house.hull.length,8)
 assert.ok(house.hull.some(([x,z])=>Math.hypot(x-13441.941,z-6347.533)<.002))
 const other=near('Land_House_2W01',13390.952,6372.770)
 assert.ok(other);assert.equal(other.pointCount,25);assert.equal(other.hull.length,9)
 assert.equal(near('Land_House_1W09',13297.541,6291.192),undefined,'tilted placement must be excluded')
 assert.equal(near('Land_Rail_Station_Small',13361.0,6141.9),undefined,'station outside whitelist must remain a point')
})
