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

import { routeLegs } from '../utils/map-routes.ts'
test('route leg bearings use each previous exact point, north-up clockwise, and omit coincident direction',()=>{
 const o={x:12345.5,z:6789.25}
 const directions=[[[0,1],0],[[1,1],45],[[1,0],90],[[1,-1],135],[[0,-1],180],[[-1,-1],225],[[-1,0],270],[[-1,1],315],[[0,0],null],[[-0.001,1],0]]
 for(const [[dx,dz],b] of directions) {
  const target={x:o.x+dx,z:o.z+dz}
  const [leg]=routeLegs([o,target])
  assert.equal(leg.bearing,b)
  assert.ok(Math.abs(leg.distance-Math.hypot(dx,dz))<1e-10)
 }
 assert.deepEqual(routeLegs([]),[])
 assert.deepEqual(routeLegs([o]),[])
 assert.deepEqual(routeLegs([o,{x:o.x+.25,z:o.z}]),[{distance:.25,bearing:90}])
})
test('order, point edit/removal and route backup recalculate leg sequence without mutating points',()=>{
 const points=[{x:1000.25,z:2000.5},{x:1100.25,z:2000.5},{x:1100.25,z:2100.5},{x:1100.25,z:2100.5}]
 const route={id:'seg',name:'Segments',points}
 const raw=JSON.stringify(points)
 const expected=[{distance:100,bearing:90},{distance:100,bearing:0},{distance:0,bearing:null}]
 assert.deepEqual(routeLegs(points),expected)
 const reordered=moveRoutePoint(points,1,1)
 assert.deepEqual(routeLegs(reordered),[{distance:Math.SQRT2*100,bearing:45},{distance:100,bearing:180},{distance:100,bearing:0}])
 const edited=reordered.map((p,i)=>i===1?{x:p.x,z:p.z-100}:p)
 assert.deepEqual(routeLegs(edited),[{distance:100,bearing:90},{distance:0,bearing:null},{distance:100,bearing:0}])
 assert.deepEqual(routeLegs(edited.filter((_,i)=>i!==2)),[{distance:100,bearing:90},{distance:100,bearing:0}])
 const backup=encodeRouteFile('chernarus',[route])
 assert.deepEqual(routeLegs(decodeRouteFile(backup,'chernarus',15360)[0].points),expected)
 assert.equal(JSON.stringify(points),raw)
 assert.equal(Object.keys(JSON.parse(backup).routes[0]).sort().join(','),'name,points')
})

import { formatRouteLeg, routeDraftText } from '../utils/map-routes.ts'
test('current draft text references exact ordered points and map-north legs without leaking saved IDs',()=>{
 const points=[{x:1000.25,z:2000.5},{x:1100.25,z:2000.5},{x:1100.5,z:2000.5},{x:1100.5,z:2000.5}]
 const draft={id:'private-route-id',name:'Черновик\nQA',points}
 const before=JSON.stringify(draft)
 assert.equal(routeDraftText('Чернарусь',draft),[
  'DayZ Helper — текущий черновик маршрута',
  'Регион: Чернарусь',
  'Название: "Черновик\\nQA"',
  'Точек: 4 · Общая длина по прямым отрезкам: 100 м',
  'Направления от предыдущей точки по часовой стрелке от севера карты; не показания компаса игрока. Не маршрут по дорогам.',
  '1. X 1000.25 · Z 2000.5 — Начало',
  '2. X 1100.25 · Z 2000.5 — 100 м от предыдущей по прямой · 90° от севера карты',
  '3. X 1100.5 · Z 2000.5 — <1 м от предыдущей по прямой · 90° от севера карты',
  '4. X 1100.5 · Z 2000.5 — 0 м от предыдущей по прямой · нет направления',
 ].join('\n'))
 assert.equal(JSON.stringify(draft),before)
 assert.ok(!routeDraftText('Чернарусь',draft).includes(draft.id))
 const reordered=moveRoutePoint(points,1,1)
 assert.match(routeDraftText('Ливония',{...draft,points:reordered}),/2\. X 1100\.5 · Z 2000\.5 — 100 м от предыдущей по прямой · 90°/)
 assert.match(routeDraftText('Ливония',{...draft,points:reordered}),/3\. X 1100\.25 · Z 2000\.5 — <1 м от предыдущей по прямой · 270°/)
})
test('unnamed and one-point draft, sub-metre total, and kilometre labels',()=>{
 const point={x:1.75,z:0.25}
 const draft={name:'  ',points:[point]}
 assert.match(routeDraftText('Насдара',draft),/Название: без названия\nТочек: 1 · Общая длина по прямым отрезкам: 0 м/)
 assert.match(routeDraftText('Насдара',draft),/1\. X 1\.75 · Z 0\.25 — Начало$/)
 assert.match(routeDraftText('Насдара',{...draft,points:[point,{x:2,z:.25}]}),/Общая длина по прямым отрезкам: <1 м/)
 assert.equal(formatRouteLeg({distance:1234.56,bearing:0}),'1,23 км от предыдущей по прямой · 0° от севера карты')
 assert.equal(formatRouteLeg({distance:0,bearing:null}),'0 м от предыдущей по прямой · нет направления')
})
