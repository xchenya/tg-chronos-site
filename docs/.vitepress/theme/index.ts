import { h } from 'vue'
import { useData, withBase } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import releases from '../../../releases.json'
import ThemeSelect from './ThemeSelect.vue'
import './style.css'

const latestRelease = [...releases.releases].sort(
  (first, second) => Date.parse(second.publishedAt) - Date.parse(first.publishedAt)
)[0]
const { version, channel } = latestRelease
const releaseLabel = channel === 'Alpha' ? 'Alpha 体验版' : channel

export default {
  extends: DefaultTheme,
  Layout: {
    setup() {
      const { site } = useData()
      return () => h(DefaultTheme.Layout, null, {
        'nav-bar-content-after': () => h(ThemeSelect, { class: 'theme-select-desktop' }),
        'nav-screen-content-after': () => h(ThemeSelect, { class: 'theme-select-mobile' }),
        'home-hero-info-before': () => h('a', {
          class: 'home-release',
          href: withBase(site.value.cleanUrls ? '/releases' : '/releases.html')
        }, `${version} · ${releaseLabel}`)
      })
    }
  }
}
