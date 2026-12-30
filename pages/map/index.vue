<template>
  <div class="map-workspace-page">
    <NativeGameMap />
  </div>
</template>

<script setup lang="ts">
useSeoMeta({
  title: 'Карта',
  description: 'Интерактивная карта Чернаруси, Ливонии, Сахала и Насдары с игровыми координатами и личными метками.'
})
</script>

<style scoped>
.map-workspace-page{height:100%;min-height:0;max-width:1800px;margin:0 auto;padding:6px;box-sizing:border-box;}
@media (max-width:879px){.map-workspace-page{padding:0;}}
</style>
