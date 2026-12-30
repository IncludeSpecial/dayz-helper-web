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
  { id: 'chernarus', basemapPixels: 2048, size: 15360, basemap: '/maps/chernarus.webp', label: 'Чернарусь', url: 'https://dayz.xam.nu/' },
  { id: 'livonia', basemapPixels: 4096, size: 12800, basemap: '/maps/livonia.webp', label: 'Ливония', url: 'https://dayz.xam.nu/livonia' },
  { id: 'sakhal', basemapPixels: 2048, size: 15360, basemap: '/maps/sakhal.webp', label: 'Сахал · Frostline', url: 'https://dayz.xam.nu/sakhal' },
  { id: 'nasdara', basemapPixels: 2048, size: 16384, basemap: '/maps/nasdara.webp', label: 'Насдара · Badlands', url: 'https://dayz.xam.nu/nasdara' },
] as const
