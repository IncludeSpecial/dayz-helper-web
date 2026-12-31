import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {namedSpawnAnchors,parseSpawnAnchors,placeLabelRect} from '../utils/map-place-labels.ts'
const base=new URL('../public/maps/data/',import.meta.url)
test('published CE anchors are deterministic actual medoids and not the known East Coast outlier',()=>{
 const source=JSON.parse(readFileSync(new URL('chernarus.json',base)))
 const manifest=JSON.parse(readFileSync(new URL('chernarus-spawn-labels.json',base)))
 const anchors=parseSpawnAnchors(manifest,'chernarus',15360)
 assert.deepEqual(anchors,namedSpawnAnchors(source.points))
 assert.equal(anchors.length,17)
 const west=anchors.find(a=>a.id==='ce:WestCherno')
 assert.equal(west.x,6199.8)
 assert.equal(anchors.find(a=>a.id==='ce:Solnechny').name,'Солнечный')
 assert.ok(anchors.every(a=>source.points.some(p=>p.x===a.x&&p.z===a.z&&p.label===a.point.label)))
 assert.throws(()=>parseSpawnAnchors({...manifest,region:'livonia'},'chernarus',15360))
})
test('label rectangles never cover occupied icons, leave the map or overlap',()=>{
 const occupied=[{left:60,top:40,right:110,bottom:65}]
 const a=placeLabelRect(50,50,45,20,{width:200,height:100},occupied)
 assert.deepEqual(a,{left:27.5,top:18,right:72.5,bottom:38})
 assert.equal(placeLabelRect(2,2,500,40,{width:200,height:100},[]),null)
})
test('larger schematic icons get adequate label separation; controls remain reserved',()=>{
 const occupied=[{left:34,top:34,right:66,bottom:66},{left:0,top:0,right:30,bottom:110}]
 const view={width:200,height:100}
 assert.equal(placeLabelRect(50,50,60,23,view,occupied),null)
 assert.deepEqual(placeLabelRect(50,50,60,23,view,occupied,18),{left:68,top:38.5,right:128,bottom:61.5})
})
