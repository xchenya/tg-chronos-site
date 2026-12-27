<script setup lang="ts">
import { withBase } from 'vitepress'
import { versions } from '../generated/deployment.json'
</script>

<template>
  <nav class="version-links" aria-label="版本与发行记录">
    <a v-for="entry in versions" :key="entry.version" :href="withBase(entry.link)">
      <span>{{ entry.label }}</span>
      <strong>{{ entry.version }}</strong>
    </a>
  </nav>
</template>

<style scoped>
.version-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 24px;
  margin: 20px 0;
}

.version-links a {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0 8px;
  min-height: 36px;
  color: var(--vp-c-brand-1);
  font-size: 14px;
  line-height: 22px;
  text-decoration: none;
  border-radius: 4px;
}

.version-links span {
  font-size: 13px;
  color: var(--vp-c-text-2);
}

.version-links strong {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.version-links a:hover strong,
.version-links a:focus-visible strong {
  text-decoration: underline;
  text-underline-offset: 4px;
}

.VPHero .version-links {
  margin-bottom: 0;
}

@media (max-width: 959px) {
  .VPHero .version-links {
    justify-content: center;
  }
}

@media (max-width: 539px) {
  .version-links {
    gap: 6px 16px;
  }

  .version-links a {
    align-items: flex-start;
    flex-direction: column;
    font-size: 13px;
  }

  .VPHero .version-links a {
    align-items: center;
  }
}
</style>
