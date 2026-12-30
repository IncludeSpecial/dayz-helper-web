<template>
  <div class="field-home">
    <!-- Atmospheric welcome, with fully local navigation. -->
    <section class="survival-hero">
      <img class="survival-hero__image" src="/images/dayz-field-hero.webp" alt="" fetchpriority="high" aria-hidden="true" />
      <div class="survival-hero__veil" aria-hidden="true"></div>
      <div class="survival-hero__content mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div class="max-w-2xl">
          <div class="field-eyebrow mb-5"><span class="field-signal"></span> НЕОФИЦИАЛЬНЫЙ ПОЛЕВОЙ СПРАВОЧНИК <span class="field-version">DAYZ {{ dayzVersion.major }}</span></div>
          <h1 class="survival-title">DAYZ<span>HELPER</span><span class="sr-only"> — помощник в игре DayZ</span></h1>
          <p class="mt-5 max-w-lg text-lg leading-relaxed text-stone-200 sm:text-xl">
            Каждый выход начинается с подготовки. Исследуй мир, собери снаряжение и сохрани важные данные.
          </p>
          <div class="mt-8 flex flex-wrap gap-3">
            <NuxtLink to="/map" class="field-action field-action--primary"><MapPin class="h-5 w-5" aria-hidden="true" /> Открыть карту <ArrowRight class="h-4 w-4" aria-hidden="true" /></NuxtLink>
            <a href="#tools-heading" class="field-action field-action--outline">Все инструменты <ArrowRight class="h-4 w-4" aria-hidden="true" /></a>
          </div>
          <p class="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-sm text-stone-300"><span class="flex items-center gap-2"><ShieldCheck class="h-4 w-4" aria-hidden="true" /> Без аккаунта</span><span class="flex items-center gap-2"><Smartphone class="h-4 w-4" aria-hidden="true" /> Удобно с телефона</span></p>
        </div>
        <div class="field-coordinates" aria-hidden="true">ПОЛЕВОЙ ЖУРНАЛ <span>// 01</span></div>
      </div>
    </section>
    <div class="field-statusbar">
      <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
        <div class="flex items-center gap-2 text-sm font-medium"><span class="field-signal"></span> DayZ {{ dayzVersion.major }} <span class="text-muted-foreground">· инструменты доступны</span></div>
        <span class="text-xs font-mono tracking-widest text-muted-foreground">{{ tools.length }} ИНСТРУМЕНТОВ / {{ dayzTerrains.length }} РЕГИОНА</span>
      </div>
    </div>

    <section class="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8 lg:py-14" aria-labelledby="tools-heading">
      <div class="mb-6 flex flex-wrap items-end justify-between gap-3 border-b border-border pb-5">
        <div><p class="field-kicker">01 / АРСЕНАЛ ИНСТРУМЕНТОВ</p><h2 id="tools-heading" tabindex="-1" class="mt-2 scroll-mt-24 text-3xl font-bold sm:text-4xl">Твоя подготовка</h2></div>
        <p class="max-w-xs text-sm text-muted-foreground">Всё необходимое между игровыми сессиями. Выбери раздел и приступай.</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2 lg:gap-6">
        <article v-for="group in groups" :key="group.id" class="field-card">
          <div class="field-card__image" aria-hidden="true">
            <div v-for="tool in group.tools" :key="tool.link" :class="['field-card__tile', 'field-card__tile--' + tool.link.slice(1)]"></div>
            <span>{{ group.index }}</span>
          </div>
          <div class="field-card__body">
            <h3 class="field-card__heading">{{ group.title }}</h3>
            <p class="mb-4 text-sm leading-relaxed text-muted-foreground">{{ group.description }}</p>
            <NuxtLink v-for="tool in group.tools" :key="tool.link" :to="tool.link" class="field-tool-link group">
              <component :is="tool.icon" class="h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
              <span class="min-w-0 flex-1"><strong class="block text-sm">{{ tool.title }}</strong><span class="block text-xs leading-relaxed text-muted-foreground">{{ tool.description }}</span></span>
              <ArrowRight class="h-4 w-4 shrink-0 text-primary transition-transform group-hover:translate-x-1" aria-hidden="true" />
            </NuxtLink>
          </div>
        </article>
      </div>
    </section>

    <section class="border-y border-border bg-card" aria-labelledby="about-heading">
      <div class="mx-auto max-w-7xl px-4 py-9 sm:px-6 lg:px-8">
        <p class="field-kicker">02 / СВЯЗЬ И ДАННЫЕ</p><h2 id="about-heading" class="mt-2 text-2xl font-bold">Твой личный журнал</h2>
        <div class="mt-6 grid gap-6 sm:grid-cols-3">
          <div class="flex gap-3"><ShieldCheck class="h-6 w-6 shrink-0 text-primary" aria-hidden="true" /><div><h3 class="font-semibold">Локально</h3><p class="mt-1 text-sm leading-relaxed text-muted-foreground">Коды, заметки и личные метки хранятся в этом браузере.</p></div></div>
          <div class="flex gap-3"><Clock class="h-6 w-6 shrink-0 text-primary" aria-hidden="true" /><div><h3 class="font-semibold">Без лишних шагов</h3><p class="mt-1 text-sm leading-relaxed text-muted-foreground">Открыл сайт — сразу используешь нужный инструмент.</p></div></div>
          <div class="flex gap-3"><Smartphone class="h-6 w-6 shrink-0 text-primary" aria-hidden="true" /><div><h3 class="font-semibold">Всегда под рукой</h3><p class="mt-1 text-sm leading-relaxed text-muted-foreground">Удобный интерфейс для телефона и компьютера.</p></div></div>
        </div>
      </div>
    </section>
    <section class="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:py-14" aria-labelledby="faq-heading">
      <div class="mb-6"><p class="field-kicker">03 / ВОПРОСЫ</p><h2 id="faq-heading" class="mt-2 text-2xl font-bold">Перед выходом</h2></div>
      <details v-for="(qa, i) in faq" :key="i" class="field-faq">
        <summary class="cursor-pointer py-4 font-semibold">{{ qa.q }}</summary>
        <p class="pb-4 text-sm leading-relaxed text-muted-foreground">{{ qa.a }}</p>
      </details>
      <div class="mt-8 flex flex-wrap items-center gap-3"><p class="mr-auto text-sm text-muted-foreground">Помоги развить DayZ Helper.</p><Button as-child variant="outline"><a href="https://github.com/IncludeSpecial/dayz-helper-web" target="_blank" rel="noopener noreferrer">GitHub</a></Button><Button as-child variant="outline"><a href="https://discord.gg/Ykfhf46sxB" target="_blank" rel="noopener noreferrer">Discord</a></Button></div>
    </section>
  </div>
</template>

<script setup lang="ts">
import {
  ArrowRight,
  BookOpen,
  Clock,
  Crosshair,
  History,
  KeyRound,
  ListChecks,
  MapPin,
  ShieldCheck,
  Smartphone,
  StickyNote,
  Timer
} from 'lucide-vue-next'
import { dayzVersion, dayzTerrains } from '~/utils/dayz-version'

useSeoMeta({
  title: 'DayZ Helper — инструменты для выживания',
  ogTitle: 'DayZ Helper — инструменты для выживания',
  description: 'Генератор паролей, калькулятор рейда и интерактивная карта для DayZ. Быстро, удобно, приватно.',
  ogDescription: 'Генератор паролей, калькулятор рейда и интерактивная карта для DayZ. Быстро, удобно, приватно.',
  ogImage: '/images/dayz-field-hero.webp',
  twitterCard: 'summary'
})

const tools = [
  { title: 'Генератор паролей', description: 'Цифровые пароли и экспорт в CSV/JSON/TXT.', link: '/generator', icon: KeyRound },
  { title: 'Калькулятор рейда', description: 'Ориентировочная оценка игровых ресурсов; данные требуют сверки с текущей версией.', link: '/raid', icon: Crosshair },
  { title: 'Карта', description: 'Четыре региона, включая Насдару.', link: '/map', icon: MapPin },
  { title: 'История паролей', description: 'Просмотр и экспорт за 7–30 дней.', link: '/history', icon: History },
  { title: 'Заметки', description: 'Координаты, коды, IP — в браузере.', link: '/notes', icon: StickyNote },
  { title: 'Таймер', description: 'Обратный отсчёт и секундомер.', link: '/timer', icon: Timer },
  { title: 'Чек-лист', description: 'Списки для вылазок и базы.', link: '/checklist', icon: ListChecks },
  { title: 'Полевой справочник', description: 'Насдара, Badlands и актуальная версия игры.', link: '/wiki', icon: BookOpen }
]

const groups = [
  { id: 'navigation', index: '01 / ОРИЕНТИРОВАНИЕ', title: 'На местности', description: 'Карта мира и справочные материалы.', paths: ['/map', '/wiki'] },
  { id: 'supplies', index: '02 / ПОДГОТОВКА', title: 'Собраться в путь', description: 'Списки и время для следующей игровой сессии.', paths: ['/checklist', '/timer'] },
  { id: 'journal', index: '03 / ПОЛЕВОЙ ЖУРНАЛ', title: 'Записать важное', description: 'Личные записи и сохранённые коды.', paths: ['/notes', '/history'] },
  { id: 'base', index: '04 / БАЗА', title: 'Работа с базой', description: 'Коды замков и игровые расчёты.', paths: ['/generator', '/raid'] }
].map(group => ({ ...group, tools: group.paths.map(path => tools.find(tool => tool.link === path)!).filter(Boolean) }))

const faq = [
  { q: 'Хранятся ли данные на сервере?', a: 'Коды, заметки и списки хранятся в этом браузере. Перед очисткой данных браузера экспортируйте то, что хотите сохранить.' },
  { q: 'Есть мобильная версия?', a: 'Да, сайт адаптирован под телефоны и планшеты.' },
  { q: 'Можно поделиться результатами?', a: 'Да — экспортируйте в CSV/JSON/TXT и отправьте файл.' },
  { q: 'Будут ли новые инструменты?', a: 'Да. Отдельный справочник уже доступен; новые функции будем добавлять постепенно.' }
]
</script>
