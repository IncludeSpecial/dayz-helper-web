import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {test} from 'node:test'
import {findObjectMatches,rankObjectMatches} from '../utils/map-object-search.ts'

const data=JSON.parse(readFileSync(new URL('../public/maps/data/chernarus.json',import.meta.url)))
const labels=new Map(data.categories.map(category=>[category.id,category.label]))
const center={x:13575,z:6480}
const oldMatches=(query,points=data.points)=>points.filter(point=>[point.label,point.displayLabel,point.eventGroup,point.detail,labels.get(point.category)].some(text=>text?.toLocaleLowerCase('ru-RU').includes(query.toLocaleLowerCase('ru-RU'))))

test('real pinned Chernarus: nearest exact motorbike appears before cap, raw class and Russian name equivalent',()=>{
 for(const query of ['мотоцикл','VehicleMotorbike']) {
  const matches=findObjectMatches(data.points,query,labels)
  assert.equal(matches.length,97)
  const hits=rankObjectMatches(matches,center)
  assert.equal(hits.length,35)
  assert.deepEqual([hits[0].point.x,hits[0].point.z],[11250.6,5434.4])
  assert.equal(Math.round(hits[0].distance),2549)
  assert.equal(hits.every((hit,i)=>i===0||hits[i-1].distance<=hit.distance),true)
  const moved=rankObjectMatches(matches,{x:399,z:5169})
  assert.deepEqual([moved[0].point.x,moved[0].point.z],[398.7,5169.2])
  assert.equal(Math.round(moved[0].distance),0)
  // Neither matching nor ranking changes source order/data or caps before ranking.
  assert.equal(matches[0].point.x,398.7)
  assert.deepEqual(new Set(matches.map(m=>m.point)),new Set(oldMatches(query)))
 }
})

test('original label, display label, event ID, detail and category matches retained',()=>{
 for(const query of ['Train_Accident_Solnichniy','Поезд · Солнечный','Водяная колонка','Транспорт: возможный спавн','Land_Misc_Well_Pump_Yellow','Медицина']){
  assert.deepEqual(findObjectMatches(data.points,` ${query} `,labels).map(hit=>hit.point),oldMatches(query))
 }
 assert.deepEqual(findObjectMatches(data.points,' ',labels),[])
 assert.deepEqual(findObjectMatches(data.points,'a',labels),[])
 assert.deepEqual(findObjectMatches(data.points,'no-match-xxx',labels),[])
})

test('text quality beats distance, concrete name wins equal specificity, and ties stay in source order',()=>{
 const points=[
  {label:'Станция Вода',category:'other',x:0,z:0}, // substring
  {label:'Вода',category:'other',x:90,z:0}, // exact
  {label:'Колонка',category:'water',x:0,z:0}, // exact category only
  {label:'Вода питьевая',category:'other',x:10,z:0}, // prefix
  {label:'Объект',displayLabel:'Вода',category:'other',x:90,z:0}, // exact, tie
  {label:'Объект',detail:'Вода',category:'other',x:2,z:0}, // exact class
  {label:'Объект',eventGroup:'Вода',category:'other',x:1,z:0}, // exact group
  {label:'Река',category:'prefix',x:0,z:0},
  {label:'Река',category:'substring',x:0,z:0},
 ]
 const matches=findObjectMatches(points,' ВОДА ',new Map([['water','Вода'],['prefix','Вода рядом'],['substring','Вся вода']]))
 const hits=rankObjectMatches(matches,{x:0,z:0},100)
 assert.deepEqual(hits.map(h=>h.sourceIndex),[6,5,1,4,2,3,7,0,8]);
 assert.deepEqual(rankObjectMatches(matches,{x:0,z:0},2).map(h=>h.sourceIndex),[6,5]);
 assert.deepEqual(matches.map(h=>h.sourceIndex),[0,1,2,3,4,5,6,7,8]);
})
