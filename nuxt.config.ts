// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  srcDir: '.',
  dir: { app: 'app' },
  devtools: { enabled: false },
  modules: ['@nuxtjs/tailwindcss', 'shadcn-nuxt', '@nuxtjs/sitemap', '@vite-pwa/nuxt', '@vercel/speed-insights/nuxt'],
  tailwindcss: { viewer: false },
  speedInsights: { softNavs: false, scriptSrc: '/_vercel/speed-insights/script.js', endpoint: '/_vercel/speed-insights/vitals' },
  pwa: {
    registerWebManifestInRouteRules: true,
    manifest: {
      name: 'DayZ Helper',
      short_name: 'DayZ Helper',
      description: 'Пароли, рейд, карта и заметки для DayZ. Всё в браузере.',
      theme_color: '#b7c28e',
      background_color: '#171712',
      display: 'standalone',
      orientation: 'portrait',
      scope: '/',
      start_url: '/',
      id: '/',
      icons: [
        { src: '/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' },
        { src: '/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
        { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
        { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
      ]
    },
    generateSW: {
      globPatterns: ['**/*.{js,css,html,png,svg,ico,woff2}', '**/_payload.json', 'images/dayz-*.webp'],
      // All application pages are prerendered. Match shared map/raid links to
      // their own cached HTML (the client still reads their original query).
      // Do not respond to an arbitrary tool navigation with the home HTML.
      navigateFallback: '/',
      navigateFallbackAllowlist: [/^\/(?:\?.*)?$/],
      ignoreURLParametersMatching: [/^utm_/, /^fbclid$/, /^(region|mode|x|z|zoom|layers|single|multi)$/],
      globIgnores: ['**/maps/**'],
      cleanupOutdatedCaches: true,
      runtimeCaching: [
        { urlPattern: /^https:\/\/fonts\.googleapis\.com\/.*/i, handler: 'CacheFirst', options: { cacheName: 'google-fonts-cache', expiration: { maxEntries: 10, maxAgeSeconds: 60 * 60 * 24 * 365 } } },
        { urlPattern: /^https:\/\/fonts\.gstatic\.com\/.*/i, handler: 'CacheFirst', options: { cacheName: 'gstatic-fonts-cache', expiration: { maxEntries: 10, maxAgeSeconds: 60 * 60 * 24 * 365 } } }
      ]
    },
    client: {
      installPrompt: true,
      registerPlugin: true
    }
  },
  shadcn: {
    /**
     * Prefix for all the imported component
     */
    prefix: '',
    /**
     * Directory that the component lives in.
     * @default "./components/ui"
     */
    componentDir: './components/ui'
  },
  app: {
    head: {
      htmlAttrs: { lang: 'ru' },
      charset: 'utf-8',
      viewport: 'width=device-width,initial-scale=1',
      title: 'DayZ Helper',
      titleTemplate: '%s - Ваш новый лучший помощник по игре DayZ',
      link: [
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        { rel: 'stylesheet', href: 'https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700&family=Rajdhani:wght@400;500;600;700&family=Share+Tech+Mono&display=swap' },
        { rel: 'manifest', href: '/manifest.webmanifest' },
        { rel: 'icon', href: '/icon.svg', type: 'image/svg+xml' },
        { rel: 'apple-touch-icon', href: '/icon-192.png' }
      ],
      meta: [
        { name: 'theme-color', content: '#b7c28e' },
        { name: 'apple-mobile-web-app-capable', content: 'yes' },
        { name: 'apple-mobile-web-app-status-bar-style', content: 'black-translucent' },
        { name: 'apple-mobile-web-app-title', content: 'DayZ Helper' }
      ]
    },
    pageTransition: {
      name: 'page',
      mode: 'out-in',
    },
    layoutTransition: {
      name: 'layout',
      mode: 'out-in',
    },
  },
  site: {
    url: process.env.NUXT_PUBLIC_SITE_URL || 'https://team.ne-nas.ru',
    name: 'DayZ Helper'
  },
  sitemap: {
    defaults: {
      priority: 0.7,
      changefreq: 'weekly'
    }
  },
  routeRules: {
    '/': { prerender: true },
    '/map': { prerender: true },
    '/timer': { prerender: true },
    '/radio': { prerender: true },
    '/craft': { prerender: true },
    '/generator': { prerender: true },
    '/history': { prerender: true },
    '/notes': { prerender: true },
    '/raid': { prerender: true },
    '/checklist': { prerender: true },
    '/wiki': { prerender: true }
  },
})