import { defineConfig } from 'vitepress'

import targets from '../../site-targets.json'

const cloudflare = process.env.CF_PAGES === '1'
const hostname = targets[cloudflare ? 'cloudflare' : 'github']
const base = new URL(hostname).pathname
const pageExtension = cloudflare ? '' : '.html'
const footerLinks = [
  ['免责声明', 'disclaimer' + pageExtension],
  ['使用条款', 'terms' + pageExtension],
  ['隐私政策', 'privacy' + pageExtension]
].map(([label, path]) => `<a href="${base}${path}">${label}</a>`).join('<span aria-hidden="true">·</span>')

export default defineConfig({
  lang: 'zh-CN',
  title: 'TG Chronos',
  description: '准点 · 自托管的 Telegram 个人账号工作台',
  base,
  cleanUrls: cloudflare,
  head: [
    ['link', { rel: 'icon', type: 'image/x-icon', sizes: '16x16 32x32 48x48', href: base + 'favicon.ico' }],
    ['link', { rel: 'icon', type: 'image/png', sizes: '32x32', href: base + 'favicon-32.png' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', sizes: 'any', href: base + 'chronos.svg?v=2' }],
    ['link', { rel: 'apple-touch-icon', sizes: '180x180', href: base + 'apple-touch-icon.png' }]
  ],
  sitemap: { hostname },
  transformPageData(page) {
    if (page.relativePath === '404.md') return
    const path = page.relativePath.replace(/(^|\/)index\.md$/, '$1').replace(/\.md$/, pageExtension)
    page.frontmatter.head ??= []
    page.frontmatter.head.push(['link', { rel: 'canonical', href: new URL(path, hostname).href }])
  },
  markdown: { languages: ['bash', 'sh', 'text', 'dotenv', 'nginx', 'yaml'] },
  themeConfig: {
    logo: '/chronos.svg',
    nav: [
      { text: '首页', link: '/' },
      { text: '部署指南', link: '/deploy/', activeMatch: '^/deploy(?:/|$)' },
      { text: 'Wiki', link: '/wiki/', activeMatch: '^/wiki(?:/|$)' },
      { text: '发行记录', link: '/releases' },
      { text: '问题反馈', link: '/feedback' }
    ],
    sidebar: {
      '/deploy/': [
        {
          text: '部署指南',
          items: [
            { text: '快速安装', link: '/deploy/' },
            { text: '手动 Compose', link: '/deploy/manual' },
            { text: '配置与镜像摘要', link: '/deploy/configuration' },
            { text: 'HTTPS 与 WebSocket', link: '/deploy/https' },
            { text: '备份与恢复', link: '/deploy/backup' },
            { text: '升级与回退', link: '/deploy/upgrade' },
            { text: '部署问题', link: '/deploy/troubleshooting' }
          ]
        }
      ],
      '/wiki/': [
        {
          text: '快速入门',
          items: [
            { text: '项目简介与基本概念', link: '/wiki/' },
            { text: '首次使用', link: '/wiki/first-use' },
            { text: '使用指南', link: '/wiki/user-guide' },
            { text: 'Beta.3 使用中遇到问题', link: '/wiki/help' }
          ]
        },
        {
          text: '账号与会话',
          items: [
            { text: 'Telegram API 与多账号', link: '/wiki/accounts' },
            { text: '普通会话与机器人', link: '/wiki/conversations' },
            { text: '图片、贴纸与媒体缓存', link: '/wiki/media' },
            { text: 'WebSocket 与 HTTP', link: '/wiki/transport' }
          ]
        },
        {
          text: '自动化',
          items: [
            { text: '定时任务', link: '/wiki/schedules' },
            { text: '群监听', link: '/wiki/monitor' },
            { text: '自动化工作流', link: '/wiki/workflows' },
            { text: '红包与抽奖规则', link: '/wiki/rules' },
            { text: '结果识别与统计', link: '/wiki/results' }
          ]
        },
        {
          text: '运行维护',
          items: [
            { text: '运行监控与日志', link: '/wiki/operations' },
            { text: '通知配置', link: '/wiki/notifications' },
            { text: '存储与备份', link: '/wiki/storage' },
            { text: '版本更新', link: '/wiki/updates' }
          ]
        },
        {
          text: '安全',
          items: [
            { text: '管理员账户与登录安全', link: '/wiki/security' },
            { text: '凭据保护', link: '/wiki/credentials' }
          ]
        },
        { text: '常见问题', link: '/wiki/faq' }
      ]
    },
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: {
            tokenize: (value: string) => {
              const segmenter = typeof Intl.Segmenter === 'function'
                ? new Intl.Segmenter('zh-CN', { granularity: 'word' })
                : undefined
              return (value.match(/\p{Script=Han}+|[a-z0-9]+/giu) ?? []).flatMap((word) => {
                if (!/\p{Script=Han}/u.test(word)) return [word]
                const characters = Array.from(word)
                const pairs = characters.slice(1).map((letter, index) => characters[index] + letter)
                const segments = segmenter ? Array.from(segmenter.segment(word), (part) => part.segment) : []
                return [...new Set([word, ...segments, ...pairs])]
              })
            }
          },
          searchOptions: { combineWith: 'OR' }
        },
        locales: {
          root: {
            translations: {
              button: { buttonText: '搜索', buttonAriaLabel: '搜索文档' },
              modal: {
                displayDetails: '显示匹配内容',
                resetButtonTitle: '清空搜索',
                backButtonTitle: '关闭搜索',
                noResultsText: '没有结果',
                footer: {
                  selectText: '打开',
                  selectKeyAriaLabel: '回车',
                  navigateText: '移动',
                  navigateUpKeyAriaLabel: '向上',
                  navigateDownKeyAriaLabel: '向下',
                  closeText: '关闭',
                  closeKeyAriaLabel: '退出'
                }
              }
            }
          }
        }
      }
    },
    appearanceSwitchLabel: '主题',
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换为浅色模式',
    darkModeSwitchTitle: '切换为深色模式',
    sidebarMenuLabel: '文档菜单',
    returnToTopLabel: '回到顶部',
    outline: { label: '本页目录', level: [2, 3] },
    docFooter: { prev: '上一篇', next: '下一篇' },
    externalLinkIcon: true,
    footer: {
      message: `准点 · 独立开发的自托管工具，与 Telegram 官方无隶属关系。 <a href="${base}third-party-notices.txt">第三方许可</a>`,
      copyright: `<span class="site-footer-links" role="navigation" aria-label="页脚链接">${footerLinks}</span>`
    },
    notFound: { title: '页面未找到', quote: '请从导航查找文档。', linkLabel: '返回首页', linkText: '返回首页' }
  }
})
