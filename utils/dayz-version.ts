// Game version and map-provider URLs checked 2026-12-30.
export const dayzVersion = {
  major: '1.30',
  steamBuild: '1.30.164484',
  steamReleaseDate: '2026-12-15',
  steamPatchNotes: 'https://dayz.com/article/general/dayz-badlands-out-now/dayz-steam-patch-notes',
  badlandsOverview: 'https://dayz.com/article/general/dayz-badlands-out-now',
  yearOverview: 'https://dayz.com/article/general/dayz-year-in-review-2026',
} as const

export const dayzTerrains = [
  { id: 'chernarus', label: 'Чернарусь', url: 'https://dayz.xam.nu/' },
  { id: 'livonia', label: 'Ливония', url: 'https://dayz.xam.nu/livonia' },
  { id: 'sakhal', label: 'Сахал · Frostline', url: 'https://dayz.xam.nu/sakhal' },
  { id: 'nasdara', label: 'Насдара · Badlands', url: 'https://dayz.xam.nu/nasdara' },
] as const
