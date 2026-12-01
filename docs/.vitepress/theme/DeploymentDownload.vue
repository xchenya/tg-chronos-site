<script setup lang="ts">
import { withBase } from 'vitepress'
import deployment from '../generated/deployment.json'

const file = withBase(`/deploy/${deployment.name}`)
</script>

<template>
  <div class="deployment-download">
    <a class="deployment-button" :href="file" download>下载部署 ZIP</a>
    <a :href="`${file}.sha256`" download>SHA-256 校验文件</a>
  </div>
  <p class="deployment-checksum"><code>{{ deployment.sha256 }}</code></p>
</template>
