import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mkdtemp, rm } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import sharp from 'sharp'
import { generateLayer, levelGeometry, zoomRange } from './build-native-tiles.mjs'

test('signed CRS.Simple ranges agree with bounds and no TMS', () => {
  const chernarus = levelGeometry(15360, -2)
  assert.deepEqual(chernarus, { z:-2, worldPixels:3840, tilePixelSize:256, rasterPixels:3840,minX:0,maxX:14,minY:-15,maxY:-1,tileCount:225 })
  const livonia = levelGeometry(12800, -1)
  assert.equal(livonia.minY, -25)
  assert.equal(livonia.maxX, 24)
  const tiny = levelGeometry(15360, -12)
  assert.equal(tiny.worldPixels, 3.75)
  assert.equal(tiny.rasterPixels, 4)
  assert.equal(tiny.minY, -1)
})

test('highest display zoom and resolution are source-driven, not oversampled', () => {
  const range = zoomRange(4096, 12800)
  assert.equal(range.maxNativeZoom,-2)
  assert.equal(range.maxDisplayZoom,-1.75)
  const c = zoomRange(2048, 15360)
  assert.equal(c.maxNativeZoom,-3)
  assert.equal(c.maxDisplayZoom,-3)
  const livoniaMax = levelGeometry(12800, -2, Math.floor(256*4096/3200))
  assert.equal(livoniaMax.tilePixelSize,327)
  assert.equal(livoniaMax.rasterPixels,4088)
  const chernarusMax = levelGeometry(15360,-3,Math.floor(256*2048/1920))
  assert.equal(chernarusMax.tilePixelSize,273)
  assert.equal(chernarusMax.rasterPixels,2048)
})

test('tiles preserve north/south, east/west and transparent partial-edge padding', async () => {
  const temp = await mkdtemp(path.join(os.tmpdir(), 'dayz-tiles-test-'))
  try {
    const source = path.join(temp, 'fixture.webp')
    // Four fictional colored quadrants. No actual DayZ data.
    const raw = Buffer.alloc(512 * 512 * 3)
    const colors = [[255,0,0],[0,255,0],[0,0,255],[255,255,0]]
    for (let y=0;y<512;y++) for(let x=0;x<512;x++) {
      const color=colors[(y>=256?2:0)+(x>=256?1:0)]
      raw.set(color,(y*512+x)*3)
    }
    await sharp(raw,{raw:{width:512,height:512,channels:3}}).webp({lossless:true}).toFile(source)
    const manifest = await generateLayer({region:'fixture',layer:'synthetic',worldSize:600,sourcePixels:512,filename:'fixture.webp'},
      source,temp,{quiet:true,webpOptions:{lossless:true}})
    const finest=manifest.levels.at(-1)
    assert.equal(finest.z,0)
    assert.equal(manifest.urlTemplate, '/maps/tiles/fixture/synthetic/z{z}/x{x}/y{y}.webp')
    assert.equal(finest.minY,-3)
    assert.equal(finest.maxX,2)
    async function pixel(x,y,px,py) {
      const data=await sharp(path.join(temp,'fixture','synthetic','z0','x'+x,'y'+y+'.webp')).ensureAlpha().raw().toBuffer()
      return [...data.subarray((py*256+px)*4,(py*256+px)*4+4)]
    }
    // Top-left of source appears in -3; south edge touches bottom of -1.
    assert.deepEqual(await pixel(0,-3,40,230),[255,0,0,255])
    assert.deepEqual(await pixel(0,-1,40,200),[0,0,255,255])
    assert.deepEqual(await pixel(2,-3,40,230),[0,255,0,255])
    assert.deepEqual(await pixel(2,-1,40,200),[255,255,0,255])
    assert.equal((await pixel(0,-3,40,100))[3],0,'north padding transparent')
    assert.equal((await pixel(2,-1,100,200))[3],0,'east padding transparent')
    // A denser native level is carried in 273px files with 256px CSS cells.
    const dense = await generateLayer({region:'fixture',layer:'dense',worldSize:960,sourcePixels:512,filename:'fixture.webp'},
      source,temp,{quiet:true,webpOptions:{lossless:true}})
    const high = dense.levels.at(-1)
    assert.equal(high.z,-1)
    assert.equal(high.worldPixels,480)
    assert.equal(high.tilePixelSize,273)
    assert.equal(high.rasterPixels,512)
    const tilePath=path.join(temp,'fixture','dense','z-1','x1','y-2.webp')
    const { data: denseTile, info }=await sharp(tilePath).ensureAlpha().raw().toBuffer({resolveWithObject:true})
    assert.equal(info.width,273)
    assert.equal(info.height,273)
    const densePixel=(x,y)=>[...denseTile.subarray((y*273+x)*4,(y*273+x)*4+4)]
    assert.deepEqual(densePixel(100,100),[0,255,0,255])
    assert.equal(densePixel(100,10)[3],0,'physical north pad transparent')
    assert.equal(densePixel(260,100)[3],0,'physical east pad transparent')

  } finally { await rm(temp,{recursive:true,force:true}) }
})
