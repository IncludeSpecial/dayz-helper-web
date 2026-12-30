export const referenceKinds = ['reference','underground'] as const
export type ReferenceKind = typeof referenceKinds[number]
export type ReferencePoint = { id: string; label: string; x: number; y: number; z: number; kind: ReferenceKind }
export type ReferenceManifest = {regions: Record<string,Partial<Record<ReferenceKind,string>>>}
const isObject = (value:unknown):value is Record<string,unknown> => !!value && typeof value === 'object' && !Array.isArray(value)
const finite = (value:unknown):value is number => typeof value === 'number' && Number.isFinite(value)
export function parseReferenceManifest(value:unknown,regionIds:readonly string[]):ReferenceManifest {
  if (!isObject(value) || value.schema!==1 || !isObject(value.regions)) throw new Error('Invalid map reference manifest')
  const regions:ReferenceManifest['regions']={}
  for (const id of regionIds) {
    const raw=value.regions[id]
    if (raw===undefined) continue
    if (!isObject(raw)) throw new Error('Invalid map reference region')
    const entry:Partial<Record<ReferenceKind,string>>={}
    for (const kind of referenceKinds) {
      if (raw[kind]===undefined || raw[kind]===null) continue
      if (raw[kind]!== '/maps/references/'+id+'-'+kind+'.json') throw new Error('Invalid map reference path')
      entry[kind]=raw[kind]
    }
    regions[id]=entry
  }
  return {regions}
}
export function parseReferencePoints(value:unknown,region:string,kind:ReferenceKind,world:number):ReferencePoint[] {
  if (!isObject(value) || value.schema!==1 || value.region!==region || value.kind!==kind || !Array.isArray(value.points) || value.points.length>5000) throw new Error('Invalid map reference points')
  const ids=new Set<string>()
  return value.points.map(point=>{
    if (!isObject(point) || typeof point.id !== 'string' || !point.id || point.id.length>200 || ids.has(point.id) ||
      typeof point.label!=='string' || !point.label.trim() || point.label.length>200 ||
      !finite(point.x) || !finite(point.z) || !finite(point.y) || point.x<0 || point.z<0 || point.x>world || point.z>world) throw new Error('Invalid map reference point')
    ids.add(point.id)
    return {id:point.id,label:point.label,x:point.x,y:point.y,z:point.z,kind}
  })
}
