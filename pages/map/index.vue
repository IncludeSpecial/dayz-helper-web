<template>
  <PageContainer>
    <PageHeader
      title="Интерактивная карта"
      description="Четыре региона DayZ с реальными игровыми координатами, личными метками и измерением расстояний."
      back-to="/"
      back-label="На главную"
    />

    <NativeGameMap />
  </PageContainer>
</template>

<script setup lang="ts">
useSeoMeta({
  title: 'Карта',
  description: 'Интерактивная карта Чернаруси, Ливонии, Сахала и Насдары с игровыми координатами и личными метками.'
})
</script>
