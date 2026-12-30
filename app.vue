<template>
  <VitePwaManifest />
  <NuxtLoadingIndicator />
  <NuxtLayout>
    <PwaInstallPrompt />
    <NuxtPage />
  </NuxtLayout>
</template>

<script setup lang="ts">
onMounted(() => {
  // Existing Vercel Web Analytics intake, without the Router 4-only adapter.
  // The documented browser script tracks page views/SPA transitions itself.
  const analyticsWindow = window as Window & { va?: (...args: unknown[]) => void; vaq?: unknown[][] }
  analyticsWindow.va ||= (...args: unknown[]) => { (analyticsWindow.vaq ||= []).push(args) }
  if (!document.querySelector('script[src="/_vercel/insights/script.js"]')) {
    const script = document.createElement('script')
    script.defer = true
    script.src = '/_vercel/insights/script.js'
    document.head.appendChild(script)
  }
})
</script>