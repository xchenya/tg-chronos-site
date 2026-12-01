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
