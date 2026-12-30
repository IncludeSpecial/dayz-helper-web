<template>
  <PageContainer>
    <PageHeader
      title="Справочник DayZ"
      description="Короткая памятка по стабильной версии 1.30 и дополнению Badlands."
      back-to="/"
      back-label="На главную"
    />

    <section class="grid gap-4 sm:grid-cols-2" aria-label="Изменения игры">
      <article
        v-for="topic in topics"
        :key="topic.title"
        class="rounded-xl border border-border bg-card p-5 text-card-foreground"
      >
        <h2 class="mb-2 text-lg font-semibold">{{ topic.title }}</h2>
        <p class="text-sm leading-relaxed text-muted-foreground">{{ topic.detail }}</p>
      </article>
    </section>

    <NuxtLink
      to="/map"
      class="mt-6 inline-flex min-h-11 items-center rounded-md bg-primary px-4 font-medium text-primary-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
    >
      Открыть карту регионов
    </NuxtLink>

    <aside class="mt-8 border-t border-border pt-4 text-sm text-muted-foreground" aria-label="Источники">
      <p>Steam Stable {{ dayzVersion.steamBuild }} от 15 декабря 2026 года. На консолях номера сборок могут отличаться.</p>
      <p class="mt-2 flex flex-wrap gap-x-4 gap-y-2">
        <a :href="dayzVersion.steamPatchNotes" class="underline underline-offset-4">Патчноуты Steam</a>
        <a :href="dayzVersion.badlandsOverview" class="underline underline-offset-4">Обзор Badlands</a>
        <a :href="dayzVersion.yearOverview" class="underline underline-offset-4">Итоги года Bohemia Interactive</a>
      </p>
    </aside>
  </PageContainer>
</template>

<script setup lang="ts">
import { dayzVersion } from '~/utils/dayz-version'

useSeoMeta({
  title: 'Справочник по DayZ 1.30',
  description: 'Насдара, жара, песчаные бури и восстановление построек в DayZ Badlands.',
})

const topics = [
  {
    title: 'Насдара · Badlands',
    detail: 'Пустынный регион площадью 267 км². В DayZ Helper можно переключаться между Насдарой, Чернарусью, Ливонией и Сахалом.',
  },
  {
    title: 'Жара и песчаные бури',
    detail: 'В Насдаре пригодится запас воды. В игре вода помогает охладиться и промыть глаза от песка. В Badlands появились тепловой удар, раздражение глаз и силикоз.',
  },
  {
    title: 'Восстановление построек',
    detail: 'В Насдаре можно восстанавливать отдельные здания и колодцы. Состояние объектов зависит от сервера, поэтому проверяйте их на месте.',
  },
  {
    title: 'Радио и навигация',
    detail: 'В Badlands по рации передают сообщения азбукой Морзе. В них могут быть игровые координаты и коды доступа к городским бункерам. Для записей можно использовать раздел «Заметки».',
  },
]
</script>
