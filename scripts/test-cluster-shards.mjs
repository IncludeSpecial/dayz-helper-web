import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdtemp, mkdir, cp, readFile, writeFile, rm } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { gunzipSync, gzipSync } from 'node:zlib'
import { fileURLToPath } from 'node:url'

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..')
const output=path.join(root,'public/maps/clusters')
const expected={
  chernarus:{counts:{vegetation:165206,fruit:28403,path:8744,rail:2652},segments:0,footprints:0},
  livonia:{counts:{vegetation:198175,fruit:0,path:22066,rail:0},segments:7868,footprints:13284},
  sakhal:{counts:{vegetation:57827,fruit:0,path:8505,rail:0},segments:1299,footprints:5666},
  nasdara:{counts:{vegetation:0,fruit:89163,path:29652,rail:0},segments:7777,footprints:5190},
}
const sha256=bytes=>createHash('sha256').update(bytes).digest('hex')
const run=(file)=>spawnSync(process.execPath,[file],{encoding:'utf8'})
const builder=path.join(root,'scripts/build-cluster-shards.mjs')
const existsWithin=(n,lo,hi)=>Number.isFinite(n)&&n>=lo-.011&&n<=hi+.011

test('official CE cluster counts, exact coordinates, model-derived geometry and hash-verified generated cells',async()=>{
  const build=run(builder)
  assert.equal(build.status,0,build.stderr)
  const manifest=JSON.parse(await readFile(path.join(output,'manifest.json')))
  assert.equal(manifest.schema,'dayz-ce-clusters-v1')
  let grand=0
  for(const [region,want] of Object.entries(expected)){
    const info=manifest.regions[region]
    assert.deepEqual(info.counts,want.counts)
    assert.equal(info.segmentCount,want.segments)
    assert.equal(info.footprintCount,want.footprints)
    assert.equal(info.straightFootprintCount,want.segments)
    const total=Object.values(want.counts).reduce((a,b)=>a+b,0)
    grand+=total
    const summaryRaw=await readFile(path.join(output,region,'summary.json'))
    assert.equal(sha256(summaryRaw),info.summarySha256)
    const summary=JSON.parse(summaryRaw)
    for(const kind of Object.keys(want.counts))assert.equal(summary.cells.reduce((sum,c)=>sum+c[kind],0),want.counts[kind])
    const all={vegetation:0,fruit:0,path:0,rail:0}
    let segments=0, footprints=0, straightFootprints=0
    const models=new Map((info.roadModels??[]).map(model=>[model.path,model]))
    for(const [key,cell] of Object.entries(info.cells)){
      const [x,z]=key.split(':').map(Number)
      const raw=await readFile(path.join(output,region,'x'+x,'z'+z+'.json'))
      assert.equal(sha256(raw),cell.sha256)
      const data=JSON.parse(raw)
      assert.equal(data.cellX,x);assert.equal(data.cellZ,z)
      assert.equal(data.region,region);assert.equal(data.revision,manifest.revision)
      assert.equal(cell.count,data.points.length+data.vegetation.reduce((sum,v)=>sum+v.count,0))
      for(const row of data.vegetation){
        assert.ok(Number.isInteger(row.count)&&row.count>0)
        assert.ok(row.x%64===0&&row.z%64===0)
        assert.ok(existsWithin(row.x,x*2048, Math.min(info.worldSize,(x+1)*2048)))
        assert.ok(existsWithin(row.z,z*2048, Math.min(info.worldSize,(z+1)*2048)))
        all.vegetation+=row.count
      }
      for(const point of data.points){
        assert.ok(['fruit','path','rail'].includes(point.kind))
        assert.ok(existsWithin(point.x,x*2048,Math.min(info.worldSize,(x+1)*2048)))
        assert.ok(existsWithin(point.z,z*2048,Math.min(info.worldSize,(z+1)*2048)))
        assert.equal(typeof point.name,'string')
        assert.ok(Number.isFinite(point.a))
        all[point.kind]++
        if(point.footprint){
          footprints++
          assert.equal(point.kind,'path')
          assert.equal(point.segment,undefined)
          assert.equal(point.footprint.length,1)
          const ring=point.footprint[0]
          const model=models.get(info.footprintModels[point.name])
          assert.ok(model&&/^[a-f0-9]{64}$/.test(model.sha256)&&/^[a-f0-9]{40}$/.test(model.gitBlobSha1))
          assert.equal(model.topology.resolution,0)
          assert.equal(ring.length,model.topology.boundaryVertexCount+1)
          assert.deepEqual(ring[0],ring.at(-1))
          assert.equal(new Set(ring.slice(0,-1).map(p=>JSON.stringify(p))).size,ring.length-1)
          const a=point.a*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
          for(let i=0;i<ring.length;i++){
            const [lx,lz]=model.localFootprint[0][i], [wx,wz]=ring[i]
            assert.ok(Math.hypot(wx-(point.x+lx*s+lz*c),wz-(point.z-lx*c+lz*s))<.025)
            assert.ok(wx>=0&&wx<=info.worldSize&&wz>=0&&wz<=info.worldSize)
          }
          // Compare area to source LOD face area, allowing only coordinate rounding.
          const localRing=ring.map(([wx,wz])=>[wx-point.x,wz-point.z])
          const area=Math.abs(localRing.slice(0,-1).reduce((sum,[x,z],i)=>sum+x*localRing[i+1][1]-z*localRing[i+1][0],0))/2
          const perimeter=localRing.slice(0,-1).reduce((sum,[x,z],i)=>sum+Math.hypot(x-localRing[i+1][0],z-localRing[i+1][1]),0)
          assert.ok(Math.abs(area-model.topology.areaM2)<=perimeter*.009+.001)
        }
        if(point.straightFootprint){
          straightFootprints++
          assert.equal(point.kind,'path')
          assert.ok(point.segment)
          assert.equal(point.footprint,undefined)
          const ring=point.straightFootprint,model=models.get(info.segmentModels[point.name])
          assert.equal(ring.length,5)
          assert.deepEqual(ring[0],ring[4])
          assert.equal(new Set(ring.slice(0,4).map(p=>JSON.stringify(p))).size,4)
          assert.equal(model.straightTopology.resolution,0)
          const a=point.a*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
          for(let i=0;i<ring.length;i++){
            const [lx,lz]=model.localStraightFootprint[i], [wx,wz]=ring[i]
            assert.ok(Math.hypot(wx-(point.x+lx*s+lz*c),wz-(point.z-lx*c+lz*s))<.025)
            assert.ok(wx>=0&&wx<=info.worldSize&&wz>=0&&wz<=info.worldSize)
          }
          const local=ring.map(([wx,wz])=>[wx-point.x,wz-point.z])
          const area=Math.abs(local.slice(0,-1).reduce((sum,[x,z],i)=>sum+x*local[i+1][1]-z*local[i+1][0],0))/2
          const perimeter=local.slice(0,-1).reduce((sum,[x,z],i)=>sum+Math.hypot(x-local[i+1][0],z-local[i+1][1]),0)
          assert.ok(Math.abs(area-model.straightTopology.areaM2)<=perimeter*.009+.001)
        }
        if(point.segment){
          segments++
          assert.equal(point.kind,'path')
          assert.equal(point.segment.length,2)
          const model=models.get(info.segmentModels[point.name])
          assert.ok(model&&/^[a-f0-9]{64}$/.test(model.sha256),'licensed matching model')
          const a=point.a*Math.PI/180
          const c=Math.cos(a),s=Math.sin(a)
          for(let i=0;i<2;i++){
            const [lx,lz]=model.localEndpoints[i]
            const expectedPoint=[point.x+lx*s+lz*c,point.z-lx*c+lz*s]
            const endpoint=point.segment[i]
            // Input positions, angles and endpoints have documented rounding only.
            assert.ok(Math.hypot(endpoint[0]-expectedPoint[0],endpoint[1]-expectedPoint[1])<.025)
            assert.ok(endpoint.every(v=>Number.isFinite(v)&&v>=0&&v<=info.worldSize))
          }
          const length=Math.hypot(point.segment[1][0]-point.segment[0][0],point.segment[1][1]-point.segment[0][1])
          const [a0,a1]=model.localEndpoints
          assert.ok(Math.abs(length-Math.hypot(a1[0]-a0[0],a1[1]-a0[1]))<.025)
        }
      }
    }
    assert.deepEqual(all,want.counts)
    assert.equal(segments,want.segments)
    assert.equal(footprints,want.footprints)
    assert.equal(straightFootprints,want.segments)
    if(region==='nasdara')assert.ok(info.sourceFiles.every(file=>!/(03|04|05)\.xml$/.test(file.path)))
  }
  assert.equal(grand,610393)
})

test('verified cache repairs edited output and rejects a corrupted compressed source even on cache hit',async()=>{
  const temp=await mkdtemp(path.join(os.tmpdir(),'dayz-cluster-test-'))
  try{
    await mkdir(path.join(temp,'scripts'),{recursive:true})
    await mkdir(path.join(temp,'data'),{recursive:true})
    await cp(builder,path.join(temp,'scripts/build-cluster-shards.mjs'))
    await cp(path.join(root,'data/cluster-packs'),path.join(temp,'data/cluster-packs'),{recursive:true})
    const local=path.join(temp,'scripts/build-cluster-shards.mjs')
    assert.equal(run(local).status,0)
    assert.match(run(local).stdout,/all packs and generated files verified/)
    const summary=path.join(temp,'public/maps/clusters/chernarus/summary.json')
    const original=await readFile(summary)
    await writeFile(summary,'{"bad":true}')
    const repair=run(local)
    assert.equal(repair.status,0,repair.stderr)
    assert.match(repair.stdout,/Generated/)
    assert.deepEqual(await readFile(summary),original)
    const pack=path.join(temp,'data/cluster-packs/chernarus.json.gz')
    const bytes=await readFile(pack)
    bytes[10]^=1
    await writeFile(pack,bytes)
    const corrupt=run(local)
    assert.notEqual(corrupt.status,0)
    assert.match(corrupt.stderr,/Cluster source hash mismatch/)
  }finally{await rm(temp,{recursive:true,force:true})}
})

test('straight-footprint validation rejects bad projected ring even with updated pack digest',async()=>{
  const temp=await mkdtemp(path.join(os.tmpdir(),'dayz-straight-model-test-'))
  try{
    await mkdir(path.join(temp,'scripts'),{recursive:true})
    await mkdir(path.join(temp,'data'),{recursive:true})
    await cp(builder,path.join(temp,'scripts/build-cluster-shards.mjs'))
    await cp(path.join(root,'data/cluster-packs'),path.join(temp,'data/cluster-packs'),{recursive:true})
    const local=path.join(temp,'scripts/build-cluster-shards.mjs')
    const packPath=path.join(temp,'data/cluster-packs/livonia.json.gz')
    const indexPath=path.join(temp,'data/cluster-packs/index.json')
    const pack=JSON.parse(gunzipSync(await readFile(packPath)))
    const point=Object.values(pack.shards).flatMap(s=>s.points).find(p=>p.straightFootprint)
    point.straightFootprint[1][0]+=1
    const modified=gzipSync(JSON.stringify(pack))
    const index=JSON.parse(await readFile(indexPath))
    index.packSha256.livonia=sha256(modified)
    await writeFile(packPath,modified)
    await writeFile(indexPath,JSON.stringify(index))
    const result=run(local)
    assert.notEqual(result.status,0)
    assert.match(result.stderr,/Straight footprint projection mismatch/)
  } finally {await rm(temp,{recursive:true,force:true})}
})
