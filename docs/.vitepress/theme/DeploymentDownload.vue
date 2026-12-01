<script setup lang="ts">
import { withBase } from 'vitepress'
import deployment from '../generated/deployment.json'

const props = defineProps<{ kind: 'bundle' | 'installer' }>()
const file = withBase(`/deploy/${deployment[props.kind]}`)
</script>

<template>
  <div class="deployment-download">
    <a class="deployment-button" :href="file" download>{{ kind === 'bundle' ? '下载部署 ZIP' : '下载安装脚本' }}</a>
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
