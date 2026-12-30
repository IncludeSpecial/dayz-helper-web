<template>
  <div class="min-h-screen">
    <section class="field-hero relative overflow-hidden border-b border-border bg-card">
      <div class="relative mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 sm:py-14 lg:grid-cols-[1.25fr_0.75fr] lg:items-end lg:py-20">
        <div>
          <div class="mb-5 flex flex-wrap items-center gap-2 font-mono text-xs font-semibold tracking-widest">
            <span class="rounded border border-primary/40 bg-primary/10 px-2.5 py-1 text-primary">DAYZ {{ dayzVersion.major }}</span>
            <span class="text-muted-foreground">ПОЛЕВОЙ КОМПЛЕКТ</span>
          </div>
          <h1 class="text-5xl font-black uppercase leading-[0.94] tracking-tight sm:text-6xl lg:text-7xl">
            DayZ <span class="text-primary">Helper</span>
          </h1>
          <p class="mt-4 max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            Открой карту местности, подготовь комплект и сохрани заметки для следующего выхода. Без аккаунта.
          </p>
          <div class="mt-7 flex flex-wrap gap-3">
            <Button as-child size="lg" class="min-h-11 gap-2 font-semibold">
              <NuxtLink to="/map"><MapPin class="h-5 w-5" aria-hidden="true" /> Открыть карту</NuxtLink>
            </Button>
            <Button as-child size="lg" variant="outline" class="min-h-11">
              <a href="#tools-heading">Все инструменты <ArrowRight class="ml-2 h-4 w-4" aria-hidden="true" /></a>
            </Button>
          </div>
        </div>
        <aside class="rounded-lg border border-border bg-background/80 p-4 sm:p-5" aria-label="Быстрый доступ">
          <p class="mb-2 font-mono text-xs font-semibold tracking-widest text-muted-foreground">БЫСТРЫЙ ДОСТУП</p>
          <NuxtLink v-for="tool in shortcuts" :key="tool.link" :to="tool.link" class="flex min-h-11 items-center gap-3 rounded px-2 text-sm font-medium hover:bg-muted">
            <component :is="tool.icon" class="h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
            <span class="flex-1">{{ tool.title }}</span>
            <ArrowRight class="h-4 w-4 text-muted-foreground" aria-hidden="true" />
          </NuxtLink>
        </aside>
      </div>
    </section>

    <!-- Инструменты — основной блок -->
    <section class="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-12" aria-labelledby="tools-heading">
      <h2 id="tools-heading" tabindex="-1" class="mb-4 scroll-mt-24 text-2xl font-bold">Инструменты</h2>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <NuxtLink
          v-for="tool in tools"
          :key="tool.link"
          :to="tool.link"
          class="group flex flex-col rounded-lg border border-border bg-card p-5 transition-all hover:border-primary/40 hover:shadow-glow dark:border-primary/15 dark:hover:border-primary/35 dark:hover:shadow-glow focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <span class="flex h-11 w-11 items-center justify-center rounded-lg border border-primary/30 bg-primary/10 text-primary group-hover:bg-primary group-hover:text-primary-foreground transition-colors" aria-hidden="true">
            <component :is="tool.icon" class="w-5 h-5" />
          </span>
          <h3 class="mt-3 font-semibold text-foreground">{{ tool.title }}</h3>
          <p class="mt-1 text-sm text-muted-foreground flex-1">{{ tool.description }}</p>
          <span class="mt-3 inline-flex items-center text-sm font-medium text-primary group-hover:underline">
            Открыть
            <ArrowRight class="ml-1 w-4 h-4" aria-hidden="true" />
          </span>
        </NuxtLink>
      </div>
    </section>

    <!-- Кратко о сервисе -->
    <section class="border-t border-border bg-muted/30 dark:bg-card/50" aria-labelledby="about-heading">
      <div class="container mx-auto px-4 py-12 md:py-14 max-w-5xl">
        <h2 id="about-heading" class="text-xl font-bold text-foreground mb-8 text-center">Почему удобно</h2>
        <div class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <div class="flex gap-4">
            <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary" aria-hidden="true">
              <ShieldCheck class="w-5 h-5" />
            </span>
            <div>
              <h3 class="font-semibold text-foreground">Всё в браузере</h3>
              <p class="text-sm text-muted-foreground mt-0.5">Пароли, заметки и личные метки сохраняются в этом браузере. Карта открывается прямо в DayZ Helper.</p>
            </div>
          </div>
          <div class="flex gap-4">
            <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary" aria-hidden="true">
              <Clock class="w-5 h-5" />
            </span>
            <div>
              <h3 class="font-semibold text-foreground">Быстро и просто</h3>
              <p class="text-sm text-muted-foreground mt-0.5">Открыли — сразу пользуетесь. Никаких установок и аккаунтов.</p>
            </div>
          </div>
          <div class="flex gap-4">
            <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary" aria-hidden="true">
              <Smartphone class="w-5 h-5" />
            </span>
            <div>
              <h3 class="font-semibold text-foreground">Удобно с телефона</h3>
              <p class="text-sm text-muted-foreground mt-0.5">Интерфейс адаптирован под мобильные. Можно пользоваться в игре с телефона.</p>
            </div>
          </div>
        </div>
        <div class="mt-10 flex flex-wrap items-center justify-center gap-6 text-sm text-muted-foreground">
          <span class="inline-flex items-center gap-1.5">
            <span class="font-mono font-semibold text-primary">{{ tools.length }}</span> инструментов
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="font-mono font-semibold text-primary">CSV · JSON · TXT</span> экспорт
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="font-mono font-semibold text-primary">Без аккаунта</span>
          </span>
        </div>
      </div>
    </section>

    <!-- FAQ -->
    <section class="container mx-auto px-4 py-12 md:py-16 max-w-3xl" aria-labelledby="faq-heading">
      <h2 id="faq-heading" class="text-xl font-bold text-foreground mb-6 text-center">Частые вопросы</h2>
      <dl class="space-y-4">
        <div v-for="(qa, i) in faq" :key="i" class="rounded-xl border border-border bg-card p-4 dark:border-primary/15">
          <dt class="font-semibold text-foreground">{{ qa.q }}</dt>
          <dd class="mt-1 text-sm text-muted-foreground">{{ qa.a }}</dd>
        </div>
      </dl>
    </section>

    <!-- Сообщество -->
    <section class="border-t border-border bg-card/50">
      <div class="container mx-auto px-4 py-10 max-w-3xl text-center">
        <p class="text-sm text-muted-foreground">Идеи и помощь в развитии проекта</p>
        <div class="mt-4 flex flex-wrap gap-3 justify-center">
          <Button as-child size="sm" class="font-medium">
            <a href="https://github.com/IncludeSpecial/dayz-helper-web" target="_blank" rel="noopener noreferrer" aria-label="Репозиторий на GitHub">GitHub</a>
          </Button>
          <Button as-child variant="outline" size="sm" class="font-medium">
            <a href="https://discord.gg/Ykfhf46sxB" target="_blank" rel="noopener noreferrer" aria-label="Discord сервер">Discord</a>
          </Button>
        </div>
      </div>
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
import { dayzVersion } from '~/utils/dayz-version'

useSeoMeta({
  title: 'DayZ Helper — инструменты для выживания',
  ogTitle: 'DayZ Helper — инструменты для выживания',
  description: 'Генератор паролей, калькулятор рейда и интерактивная карта для DayZ. Быстро, удобно, приватно.',
  ogDescription: 'Генератор паролей, калькулятор рейда и интерактивная карта для DayZ. Быстро, удобно, приватно.',
  ogImage: '/icon-512.png',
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

const shortcuts = tools.filter(tool => ['/generator', '/notes', '/checklist'].includes(tool.link))

const faq = [
  { q: 'Хранятся ли данные на сервере?', a: 'Коды, заметки и списки хранятся в этом браузере. Перед очисткой данных браузера экспортируйте то, что хотите сохранить.' },
  { q: 'Есть мобильная версия?', a: 'Да, сайт адаптирован под телефоны и планшеты.' },
  { q: 'Можно поделиться результатами?', a: 'Да — экспортируйте в CSV/JSON/TXT и отправьте файл.' },
  { q: 'Будут ли новые инструменты?', a: 'Да. Отдельный справочник уже доступен; новые функции будем добавлять постепенно.' }
]
</script>
