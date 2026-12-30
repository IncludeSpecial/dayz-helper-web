import { toolCatalog } from './tool-catalog'
export interface NavLink { path: string; label: string }
const order = ['/generator','/raid','/map','/history','/notes','/timer','/checklist','/wiki','/radio','/craft']
export const headerNavItems: NavLink[] = order.flatMap(path => {
  const tool = toolCatalog.find(item => item.path === path)
  return tool ? [{ path: tool.path, label: tool.label }] : []
})
export const footerNavItems: NavLink[] = [{ path: '/', label: 'Главная' }, ...headerNavItems]
