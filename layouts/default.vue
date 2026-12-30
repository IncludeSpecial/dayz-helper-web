<template>
  <div class="min-h-screen flex flex-col bg-background" :class="{'map-workspace-layout':isMapWorkspace}">
    <a
      href="#main-content"
      class="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-[100] focus:px-4 focus:py-3 focus:bg-primary focus:text-primary-foreground focus:rounded-md focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
    >
      Перейти к содержимому
    </a>
    <AppHeader />
    <ClientOnly><ToolSearchDialog /></ClientOnly>
    <main id="main-content" class="flex-1 w-full pb-16 md:pb-12 pt-0" :class="{'map-workspace-main':isMapWorkspace}" tabindex="-1">
      <slot />
    </main>
    <AppFooter v-if="!isMapWorkspace" />
    <BackToTop v-if="!isMapWorkspace" />
  </div>
</template>
<script setup lang="ts">
const route=useRoute()
const isMapWorkspace=computed(()=>route.path.replace(/\/$/,'')==='/map')
const { restore, visit, refreshStatus } = useToolWorkspace()
onMounted(() => {
  restore(); visit(route.path); refreshStatus()
  window.addEventListener('online', refreshStatus)
  window.addEventListener('offline', refreshStatus)
  navigator.serviceWorker?.addEventListener('controllerchange', refreshStatus)
})
watch(() => route.path, path => { if (import.meta.client) visit(path) })
onBeforeUnmount(() => {
  window.removeEventListener('online', refreshStatus)
  window.removeEventListener('offline', refreshStatus)
  navigator.serviceWorker?.removeEventListener('controllerchange', refreshStatus)
})
</script>

<style scoped>
.map-workspace-layout{height:100dvh;min-height:0;overflow:hidden;}
.map-workspace-layout :deep(.field-site-header){flex-shrink:0;}
.map-workspace-main{flex:1;min-height:0;padding:0!important;overflow:hidden;}
</style>
