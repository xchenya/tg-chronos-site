import { h } from 'vue'
import { withBase } from 'vitepress'
import DefaultTheme from 'vitepress/theme'
import releases from '../../../releases.json'
import ThemeSelect from './ThemeSelect.vue'
import './style.css'

const { version, channel } = releases.releases[0]
const releaseLabel = channel === 'Alpha' ? 'Alpha 体验版' : channel

export default {
  extends: DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, {
    'nav-bar-content-after': () => h(ThemeSelect, { class: 'theme-select-desktop' }),
    'nav-screen-content-after': () => h(ThemeSelect, { class: 'theme-select-mobile' }),
    'home-hero-info-before': () => h('a', {
      class: 'home-release',
      href: withBase('/releases.html')
    }, `${version} · ${releaseLabel}`)
  })
}
