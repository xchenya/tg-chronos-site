import { h } from 'vue'
import DefaultTheme from 'vitepress/theme-without-fonts'
import VersionLinks from './VersionLinks.vue'
import ThemeSelect from './ThemeSelect.vue'
import './style.css'

export default {
  extends: DefaultTheme,
  Layout: {
    setup() {
      return () => h(DefaultTheme.Layout, null, {
        'nav-bar-content-after': () => h(ThemeSelect, { class: 'theme-select-desktop' }),
        'nav-screen-content-after': () => h(ThemeSelect, { class: 'theme-select-mobile' }),
        'home-hero-info-after': () => h(VersionLinks)
      })
    }
  }
}
