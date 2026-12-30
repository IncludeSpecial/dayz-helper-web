export const toolCatalog = [
  { path: '/map', label: 'Карта', title: 'Карта', description: 'Четыре региона, включая Насдару.', icon: 'map', keywords: 'координаты метки чернарусь ливония сахал насдара маршрут map x z' },
  { path: '/wiki', label: 'Справка', title: 'Полевой справочник', description: 'Насдара, Badlands и актуальная версия игры.', icon: 'wiki', keywords: 'вики wiki гайд руководство обновление справка' },
  { path: '/radio', label: 'Радио', title: 'Декодер Морзе', description: 'Игровые радиосообщения: код Морзе.', icon: 'radio', keywords: 'радио рация морзе азбука сигнал badlands bunker код morse radio' },
  { path: '/craft', label: 'Крафт', title: 'Рецепты и ремонт', description: 'Проверенные бытовые рецепты и ремонт экипировки DayZ.', icon: 'craft', keywords: 'крафт рецепт ремонт экипировка готовка пища игровая медицина ингредиент craft recipe repair' },
  { path: '/checklist', label: 'Чек-лист', title: 'Чек-лист', description: 'Списки для вылазок и базы.', icon: 'checklist', keywords: 'чеклист список подготовка инвентарь checklist' },
  { path: '/timer', label: 'Таймер', title: 'Таймер', description: 'Обратный отсчёт и секундомер.', icon: 'timer', keywords: 'время секундомер отсчёт timer часы' },
  { path: '/notes', label: 'Заметки', title: 'Заметки', description: 'Координаты, коды, IP — в браузере.', icon: 'notes', keywords: 'записи журнал блокнот заметка notes' },
  { path: '/history', label: 'История', title: 'История паролей', description: 'Просмотр и экспорт сохранённых кодов.', icon: 'history', keywords: 'история пароли архив history' },
  { path: '/generator', label: 'Генератор', title: 'Генератор паролей', description: 'Цифровые пароли и экспорт в CSV/JSON/TXT.', icon: 'generator', keywords: 'пароль коды замок случайный генератор password generator' },
  { path: '/raid', label: 'Рейд', title: 'Калькулятор рейда', description: 'Ориентировочная оценка игровых ресурсов; данные требуют сверки с текущей версией.', icon: 'raid', keywords: 'калькулятор рейд расчёт raid calculator' },
] as const
export type ToolPath = typeof toolCatalog[number]['path']
export type ToolInfo = typeof toolCatalog[number]
export const toolForPath = (path: string) => toolCatalog.find(tool => tool.path === path)
export function normalizeToolIds(value: unknown): ToolPath[] {
  return Array.isArray(value) ? [...new Set(value.filter((entry): entry is ToolPath => typeof entry === 'string' && !!toolForPath(entry)))] : []
}
function normalized(value: string) { return value.toLocaleLowerCase('ru-RU').replaceAll('ё', 'е').trim() }
export function searchTools(query: string): ToolInfo[] {
  const tokens = normalized(query).split(/[\s-]+/).filter(Boolean)
  if (!tokens.length) return [...toolCatalog]
  return toolCatalog.map(tool => {
    const title = normalized(tool.title + ' ' + tool.label)
    const haystack = normalized(title + ' ' + tool.description + ' ' + tool.keywords + ' ' + tool.path)
    if (!tokens.every(token => haystack.includes(token))) return { tool, score: -1 }
    return { tool, score: tokens.reduce((score, token) => score + (title.startsWith(token) ? 5 : title.includes(token) ? 3 : 1), 0) }
  }).filter(item => item.score >= 0).sort((a,b) => b.score - a.score).map(item=>item.tool)
}
export function addRecent(value: unknown, path: string): ToolPath[] {
  const recent = normalizeToolIds(value)
  const tool = toolForPath(path)
  return tool ? [tool.path, ...recent.filter(item => item !== tool.path)].slice(0, 6) : recent.slice(0,6)
}
