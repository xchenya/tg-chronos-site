<script setup lang="ts">
import { useStorage } from '@vueuse/core'

const mode = useStorage('vitepress-theme-appearance', 'auto', undefined, { writeDefaults: false })
</script>

<template>
  <select v-model="mode" class="theme-select" aria-label="外观主题">
    <option value="auto">跟随系统</option>
    <option value="light">浅色</option>
    <option value="dark">深色</option>
  </select>
</template>
