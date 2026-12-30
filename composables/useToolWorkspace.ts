import { addRecent, normalizeToolIds, toolForPath, type ToolPath } from '~/utils/tool-catalog'

const storageKey = 'dayz-tool-workspace-v1'
export function useToolWorkspace() {
  const favorites = useState<ToolPath[]>('tool-favorites', () => [])
  const recent = useState<ToolPath[]>('tool-recent', () => [])
  const initialized = useState<boolean>('tool-workspace-ready', () => false)
  const storageAvailable = useState<boolean>('tool-storage-available', () => true)
  const commandOpen = useState<boolean>('tool-command-open', () => false)
  const online = useState<boolean | null>('tool-online', () => null)
  const shellControlled = useState<boolean>('tool-shell-controlled', () => false)

  function save() {
    if (!import.meta.client) return
    try { localStorage.setItem(storageKey, JSON.stringify({ favorites: favorites.value, recent: recent.value })) }
    catch { storageAvailable.value = false }
  }
  function restore() {
    if (!import.meta.client || initialized.value) return
    try {
      const data = JSON.parse(localStorage.getItem(storageKey) ?? '{}')
      favorites.value = normalizeToolIds(data?.favorites)
      recent.value = normalizeToolIds(data?.recent).slice(0,6)
    } catch { storageAvailable.value = false }
    initialized.value = true
  }
  function toggleFavorite(path: string) {
    const tool = toolForPath(path)
    if (!tool) return
    restore()
    favorites.value = favorites.value.includes(tool.path) ? favorites.value.filter(item => item !== tool.path) : [...favorites.value, tool.path]
    save()
  }
  function visit(path: string) {
    if (!toolForPath(path)) return
    restore()
    recent.value = addRecent(recent.value,path)
    save()
  }
  function clearRecent() { recent.value = []; save() }
  function refreshStatus() {
    if (!import.meta.client) return
    online.value = navigator.onLine
    shellControlled.value = Boolean(navigator.serviceWorker?.controller)
  }
  function openSearch() { commandOpen.value = true }
  return { favorites, recent, initialized, storageAvailable, commandOpen, online, shellControlled, restore, toggleFavorite, visit, clearRecent, refreshStatus, openSearch }
}
