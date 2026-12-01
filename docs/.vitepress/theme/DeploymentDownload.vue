<script setup lang="ts">
import { computed } from 'vue'
import { withBase } from 'vitepress'
import deployment from '../generated/deployment.json'

const labels = {
  installer: '下载安装脚本',
  bundle: '下载推荐版 ZIP',
  alpha: '下载 Alpha 滚动版 ZIP',
}
const props = defineProps<{ kind: keyof typeof labels }>()
const file = computed(() => {
  const path = deployment.downloads[props.kind]
  return path ? withBase(path) : undefined
})
</script>

<template>
  <div v-if="file" class="deployment-download">
    <a class="deployment-button" :href="file" download>{{ labels[kind] }}</a>
    <a :href="`${file}.sha256`" download>SHA-256 校验文件</a>
  </div>
</template>

<style scoped>
.deployment-download {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px 20px;
  margin: 20px 0 8px;
}

/* Keep the button colors in VitePress details and other custom blocks. */
a.deployment-button:any-link {
  display: inline-block;
  padding: 7px 16px;
  border-radius: 8px;
  color: var(--vp-button-brand-text);
  background-color: var(--vp-button-brand-bg);
  text-decoration: none;
  font-weight: 600;
}

a.deployment-button:any-link:hover {
  color: var(--vp-button-brand-hover-text);
  background-color: var(--vp-button-brand-hover-bg);
  opacity: 1;
}

a.deployment-button:any-link:active {
  color: var(--vp-button-brand-active-text);
  background-color: var(--vp-button-brand-active-bg);
}

a.deployment-button:any-link:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 3px;
}
</style>
