import { test } from 'node:test'
import assert from 'node:assert/strict'
import { blankRoutes, parseRoutes, routeDistance, moveRoutePoint, routePointValid, maxRoutePoints } from '../utils/map-routes.ts'
test('distance is direct X/Z sum and point ordering is immutable',()=>{
 const points=[{x:0,z:0},{x:3,z:4},{x:3,z:12}]
 assert.equal(routeDistance(points),13)
 assert.deepEqual(moveRoutePoint(points,1,-1),[points[1],points[0],points[2]])
 assert.deepEqual(moveRoutePoint(points,0,-1),points)
 assert.deepEqual(points,[{x:0,z:0},{x:3,z:4},{x:3,z:12}])
})
test('restores named routes and independent draft while rejecting invalid and oversized records',()=>{
 const points=[{x:100,z:200},{x:101,z:202}]
 const route={id:'a',name:' Camp ',points}
 const draft={id:'a',name:'Camp',points:[...points,{x:300,z:400}]}
 const value=parseRoutes(JSON.stringify({routes:[route,route,{id:'b',name:'bad',points:[{x:20000,z:3},points[0]]},{id:'c',name:'long',points:Array(maxRoutePoints+1).fill(points[0])}],draft}),15360)
 assert.deepEqual(value.routes,[{...route,name:'Camp'}])
 assert.deepEqual(value.draft,draft)
 value.draft.points[0].x=0
 assert.equal(value.routes[0].points[0].x,100)
 assert.deepEqual(parseRoutes('{',15360),blankRoutes())
 assert.equal(routePointValid({x:NaN,z:0},15360),false)
 assert.equal(routePointValid({x:15360,z:0},15360),true)
 assert.equal(parseRoutes(JSON.stringify({routes:[],draft}),15360).draft.id,null)
})
import { encodeRouteFile, decodeRouteFile, planRouteImport, mergeRouteImport, routeFileLimit } from '../utils/map-routes.ts'
test('versioned backup validates region and bounds atomically, strips IDs and preserves draft',()=>{
 const points=[{x:0,z:100},{x:500,z:200}]
 const existing=[{id:'current',name:'A',points}]
 const incoming=[...existing,{id:'current',name:'B',points},{id:'extra',name:'B',points}]
 const raw=encodeRouteFile('chernarus',incoming)
 const decoded=decodeRouteFile(raw,'chernarus',15360)
 assert.ok(!raw.includes('current'))
 assert.throws(()=>decodeRouteFile(raw,'livonia',12800),/другого региона/)
 assert.throws(()=>decodeRouteFile(raw,'chernarus',99),/координатами/)
 assert.throws(()=>decodeRouteFile(' '.repeat(routeFileLimit+1),'chernarus',15360),/1 МБ/)
 assert.throws(()=>decodeRouteFile(raw.replace('"version":1','"version":2'),'chernarus',15360),/версии 1/)
 assert.deepEqual(planRouteImport(existing,decoded),{additions:[{name:'B',points}],duplicates:2,overLimit:false})
 let ids=['current','fresh']
 const merged=mergeRouteImport(existing,decoded,()=>ids.shift())
 assert.deepEqual(merged,[existing[0],{id:'fresh',name:'B',points}])
 assert.equal(existing.length,1)
 assert.throws(()=>mergeRouteImport(existing,decoded,()=>'current'),/идентификатор/)
 const full=Array.from({length:50},(_,i)=>({id:String(i),name:'Route'+i,points}))
 assert.equal(planRouteImport(full,decoded).overLimit,true)
 assert.throws(()=>mergeRouteImport(full,decoded,()=>'x'),/предел/)
})
