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
