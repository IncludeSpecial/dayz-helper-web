<template><component :is="icons[name] || Wrench" aria-hidden="true" /></template>
<script setup lang="ts">
import { BookOpen, Crosshair, History, KeyRound, ListChecks, MapPin, Radio, StickyNote, Timer, Wrench } from 'lucide-vue-next'
defineProps<{ name: string }>()
const icons: Record<string, typeof Wrench> = { wiki:BookOpen, raid:Crosshair, history:History, generator:KeyRound, checklist:ListChecks, map:MapPin, radio:Radio, craft:Wrench, notes:StickyNote, timer:Timer }
</script>
