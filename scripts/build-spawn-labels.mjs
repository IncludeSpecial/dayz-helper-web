import {readFileSync,writeFileSync} from 'node:fs'
import {namedSpawnAnchors} from '../utils/map-place-labels.ts'
const base=new URL('../public/maps/data/',import.meta.url)
const data=JSON.parse(readFileSync(new URL('chernarus.json',base)))
const anchors=namedSpawnAnchors(data.points)
writeFileSync(new URL('chernarus-spawn-labels.json',base),JSON.stringify({schema:'dayz-ce-spawn-labels-v1',region:'chernarus',revision:data.revision,anchors}))
console.log('Chernarus named CE spawn anchors:',anchors.length)
