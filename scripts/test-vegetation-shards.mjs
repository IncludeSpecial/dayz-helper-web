import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdtempSync, mkdirSync, cpSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { gunzipSync } from 'node:zlib'
const cwd=path.resolve(import.meta.dirname,'..')
const sha=x=>createHash('sha256').update(x).digest('hex')
const parse=f=>JSON.parse(readFileSync(f))
test('official exact placements correspond to every prior 64m cell; integrity and source identity',()=>{
  execFileSync(process.execPath,['scripts/build-vegetation-shards.mjs'],{cwd})
  const m=parse(path.join(cwd,'public/maps/vegetation/manifest.json'))
  const index=parse(path.join(cwd,'data/vegetation-packs/index.json'))
  assert.equal(m.revision,index.revision)
  let total=0,cells=0
  for(const [region,r] of Object.entries(m.regions)){
    const packed=readFileSync(path.join(cwd,'data/vegetation-packs',region+'.json.gz'))
    assert.equal(sha(packed),index.packSha256[region])
    const pack=JSON.parse(gunzipSync(packed))
    assert.deepEqual(pack.sourceFiles,r.sourceFiles)
    assert.ok(pack.sourceFiles.every(f=>/^[a-f0-9]{40}$/.test(f.gitBlobSha1)))
    if(region==='nasdara')assert.ok(pack.sourceFiles.every(f=>!/[345]\.xml$/.test(f.path)))
    const base=JSON.parse(gunzipSync(readFileSync(path.join(cwd,'data/cluster-packs',region+'.json.gz'))))
    const expected=new Map(Object.values(base.shards).flatMap(s=>s.vegetation.map(v=>[v.x+':'+v.z,v.count])))
    const observed=new Map()
    let count=0
    const grid=(v,step)=>Math.min(Math.floor(v/(step*10)),Math.ceil(r.worldSize/step)-1)
    for(const [key,c] of Object.entries(r.cells)){
      const bytes=readFileSync(path.join(cwd,'public',c.url));assert.equal(sha(bytes),c.sha256)
      const s=JSON.parse(bytes);assert.equal(s.points.length,c.count);assert.equal(s.region,region)
      assert.deepEqual(s.points,pack.shards[key]);cells++
      for(const [x,z,k] of s.points){
        assert.ok(Number.isInteger(x)&&Number.isInteger(z)&&x>=0&&z>=0&&x<=r.worldSize*10&&z<=r.worldSize*10)
        assert.ok(k>=0&&k<=4);assert.equal(grid(x,2048)+':'+grid(z,2048),key)
        const id=grid(x,64)*64+':'+grid(z,64)*64;observed.set(id,(observed.get(id)||0)+1);count++
      }
    }
    assert.equal(count,r.count);assert.deepEqual(observed,expected);total+=count
  }
  assert.equal(total,421208);assert.equal(cells,149)
})
test('cache repair and corruption rejection even after a successful expansion',()=>{
  const tmp=mkdtempSync(path.join(tmpdir(),'veg-test-'))
  try{
    mkdirSync(path.join(tmp,'scripts'),{recursive:true})
    cpSync(path.join(cwd,'scripts/build-vegetation-shards.mjs'),path.join(tmp,'scripts/build-vegetation-shards.mjs'))
    cpSync(path.join(cwd,'data/vegetation-packs'),path.join(tmp,'data/vegetation-packs'),{recursive:true})
    const run=()=>execFileSync(process.execPath,['scripts/build-vegetation-shards.mjs'],{cwd:tmp,stdio:'pipe'})
    run()
    const file=path.join(tmp,'public/maps/vegetation/manifest.json')
    const valid=readFileSync(file)
    writeFileSync(file,'{}');run();assert.deepEqual(readFileSync(file),valid)
    const source=path.join(tmp,'data/vegetation-packs/chernarus.json.gz')
    const bytes=readFileSync(source);bytes[100]^=1;writeFileSync(source,bytes)
    assert.throws(run,/Vegetation source hash mismatch/)
    assert.deepEqual(readFileSync(file),valid)
  }finally{rmSync(tmp,{recursive:true,force:true})}
})
