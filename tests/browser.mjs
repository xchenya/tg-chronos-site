import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { chromium, webkit } from 'playwright'
import manifest from '../releases.json' with { type: 'json' }
import { preview } from './preview.mjs'

const [target, dist = 'docs/.vitepress/dist', engine = 'chromium'] = process.argv.slice(2)
assert.ok(['chromium', 'webkit'].includes(engine))
const server = await preview(target, dist)
const suffix = target === 'github' ? '.html' : ''
const current = manifest.releases.find(r => r.version === manifest.current)
const latest = manifest.releases.toSorted((a, b) => Date.parse(b.publishedAt) - Date.parse(a.publishedAt))[0]
const versions = [...new Set([latest, current])]
const browser = await ({ chromium, webkit })[engine].launch()
console.log(engine, browser.version())
const errors = []

function anchor(record) {
  return record.anchor ?? record.version.replaceAll('.', '-')
}

function monitor(page) {
  page.setDefaultTimeout(8000)
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (message.type() === 'error' || /hydration/i.test(message.text())) errors.push(message.text())
  })
  page.on('response', response => {
    if (response.status() >= 400) errors.push(`${response.status()} ${response.url()}`)
  })
}

async function fits(page) {
  const outside = await page.evaluate(async () => {
    await document.fonts.ready
    const width = document.documentElement.clientWidth
    const failures = []
    if (document.documentElement.scrollWidth > width) failures.push('document')
    const selector = '.VPNavBarTitle, .VPNavBarMenu a, .VPHero .action, .version-links a, ' +
      '.deployment-download a, .archive-row a, .vp-doc pre, .vp-doc :not(pre) > code, .site-footer-links a'
    for (const el of document.querySelectorAll(selector)) {
      const box = el.getBoundingClientRect()
      if (!box.width || el.closest('table')) continue
      if (box.left < -1 || box.right > width + 1) failures.push(el.textContent.slice(0, 50))
    }
    for (const code of document.querySelectorAll('.vp-doc pre')) {
      if (code.clientWidth && code.scrollWidth > code.clientWidth &&
          !['auto', 'scroll'].includes(getComputedStyle(code).overflowX)) failures.push('clipped code')
    }
    return failures
  })
  assert.deepEqual(outside, [], `${page.url()} at ${page.viewportSize().width}px`)
}

async function theme(page, mode, dark) {
  const mobile = page.viewportSize().width < 768
  const menu = page.locator('.VPNavBarHamburger')
  if (mobile) await menu.click()
  const nav = page.locator(mobile ? '.VPNavScreen' : '.VPNavBarMenu')
  assert.equal(await nav.locator('a:visible').count(), 5)
  const select = page.locator('.theme-select:visible')
  await select.selectOption(mode)
  await page.waitForFunction(dark => document.documentElement.classList.contains('dark') === dark, dark)
  if (mobile) {
    await menu.click()
    await page.locator('.VPNavScreen').waitFor({ state: 'hidden' })
  }
}

async function contrast(button) {
  const ratio = await button.evaluate(async el => {
    await Promise.all(el.getAnimations().map(animation => animation.finished))
    const luminance = rgb => {
      const [r, g, b] = rgb.match(/\d+/g).map(n => Number(n) / 255)
        .map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }
    const style = getComputedStyle(el)
    const a = luminance(style.color)
    const b = luminance(style.backgroundColor)
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
  })
  assert.ok(ratio >= 4.5, `download contrast ${ratio}`)
}

async function download(page, link) {
  const href = await link.evaluate(el => el.href)
  assert.ok(href.startsWith(server.url))
  const filename = href.slice(server.url.length)
  const [file] = await Promise.all([page.waitForEvent('download'), link.click()])
  assert.equal(file.suggestedFilename(), filename.split('/').pop())
  const bytes = await readFile(await file.path())
  assert.deepEqual(bytes, await readFile(resolve(dist, filename)))
  await file.delete()
}

async function landing(page, id) {
  // Use the first line of text, excluding the heading's padding above it.
  // Hit-testing also catches a sticky nav bar covering an in-view heading.
  await page.waitForFunction(id => {
    const heading = document.getElementById(id)
    if (!heading || !heading.firstChild) return false
    const range = document.createRange()
    range.selectNodeContents(heading.firstChild)
    const rect = range.getClientRects()[0]
    return rect && rect.top >= 0 && rect.bottom <= innerHeight &&
      heading.contains(document.elementFromPoint(rect.left + 2, rect.top + rect.height / 2))
  }, id)
}

async function visibleDownloads(page, version) {
  // The newest ZIP and installer should be reachable without another scroll.
  await page.waitForFunction(version => {
    const group = document.querySelector('.release-downloads[aria-label="' + version + ' 固定版本下载"]')
    const files = group?.querySelectorAll('a[download]')
    return files?.length && [...files].slice(0, 4).every(file => {
      const rect = file.getBoundingClientRect()
      return rect.height >= 44 && rect.top >= 0 && rect.bottom <= innerHeight
    })
  }, version)
}

async function upgradeLinks(width) {
  const page = await browser.newPage({ viewport: { width, height: 800 } })
  monitor(page)
  try {
    const guide = server.url + 'deploy/upgrade' + suffix + '#'
    const follow = async (links, slug) => {
      await links.locator('a[href$="#' + slug + '"]').click()
      await page.waitForURL(guide + slug)
      await landing(page, slug)
    }
    const main = page.locator('main')
    await page.goto(server.url)
    await page.getByRole('link', { name: '开始部署', exact: true }).click()
    await follow(main, 'alpha21-staged')
    for (const slug of ['beta2-data-format', 'beta3-data-format', 'beta4-adoption', 'beta6-runtime']) {
      await follow(main.locator('table'), slug)
    }
    await page.goto(server.url + 'deploy/')
    await main.getByText('旧版下载与渠道切换', { exact: true }).click()
    await follow(main, 'beta1-data-format')
    await page.goto(server.url)
    await page.locator('.VPHero .actions a').filter({ hasText: '发行记录' }).click()
    await follow(main, 'alpha21-staged')
    console.log(`${target} ${width}px: Home → deploy/releases → Alpha.21 stages and legacy Beta.1 link OK`)

    // Editing only the fragment in an open document bypasses VitePress's click handler.
    for (const [path, from, to] of [
      ['deploy/', 'zip', '手动-docker-compose'],
      ['deploy/manual' + suffix, '安装', 'prepare'],
      ['deploy/backup' + suffix, '项目目录备份与恢复', '恢复'],
      ['deploy/upgrade' + suffix, 'beta2-data-format', 'beta6-runtime'],
      ['releases' + suffix, 'v0-9-5-beta-6', 'v0-9-5-alpha-21']
    ]) {
      const url = server.url + path + '#'
      // Let the router finish its initial scroll before changing only the hash.
      await page.goto(url + from, { waitUntil: 'networkidle' })
      await landing(page, from)
      await page.goto(url + to)
      await page.waitForURL(location => decodeURIComponent(location.hash) === '#' + to)
      await landing(page, to)
    }
    console.log(`${target} ${width}px: native deployment and release fragments clear the navigation bar`)

    for (const [path, number] of [['wiki/updates', 6], ['wiki/user-guide', 6], ['wiki/user-guide', 4]]) {
      const slug = number === 6 ? 'beta6-bootstrap' : 'beta4-adoption'
      const version = 'v0.9.5-beta.' + number
      const destination = anchor(manifest.releases.find(r => r.version === version))
      await page.goto(server.url + path + suffix)
      await page.locator('main a[href$="#' + slug + '"]').click()
      await page.waitForURL(server.url + 'deploy/upgrade' + suffix + '#' + slug)
      await landing(page, slug)
      const heading = page.locator('main h2#' + slug)
      assert.ok((await heading.innerText()).includes('Beta.' + number))
      await heading.locator('xpath=following-sibling::p[1]').locator('a[href$="#' + destination + '"]').click()
      await page.waitForURL(server.url + 'releases' + suffix + '#' + destination)
      await landing(page, destination)
      assert.ok((await page.locator('main h2#' + destination).innerText()).includes(version))
      if (versions.some(record => record.version === version)) await visibleDownloads(page, version)
    }
    console.log(`${target} ${width}px: Wiki → upgrade → fixed Beta.6 and Beta.4 releases OK`)
  } finally {
    await page.close()
  }
}

async function layout(width) {
  const page = await browser.newPage({ viewport: { width, height: width === 320 ? 640 : 900 }, colorScheme: 'light' })
  monitor(page)
  try {
    await page.goto(server.url)
    await fits(page)
    const choices = page.locator('.VPHero .version-links a')
    assert.equal(await choices.count(), versions.length)
    const actions = page.locator('.VPHero .actions a')
    assert.deepEqual(await actions.allTextContents(), ['开始部署', '功能文档', '发行记录'])
    for (const action of await actions.all()) {
      const box = await action.boundingBox()
      assert.ok(box.height >= 44 && box.y + box.height <= page.viewportSize().height, await action.innerText())
    }
    for (const [index, record] of versions.entries()) {
      const choice = choices.nth(index)
      assert.ok((await choice.innerText()).includes(record.version))
      assert.equal(await choice.evaluate(el => el.href), server.url + 'releases' + suffix + '#' + anchor(record))
    }
    await theme(page, 'dark', true)
    await fits(page)
    await theme(page, 'light', false)
    await page.emulateMedia({ colorScheme: 'dark' })
    await theme(page, 'auto', true)
    await choices.last().click()
    await page.locator('main h2[id="' + anchor(current) + '"]').waitFor()
    await page.waitForFunction(id => location.hash === '#' + id, anchor(current))
    await landing(page, anchor(current))
    await visibleDownloads(page, current.version)
    await fits(page)
    await page.locator('main details summary').filter({ hasText: '固定镜像摘要' }).first().click()
    const history = page.locator('main details').filter({ has: page.locator('.archive-row') }).first()
    await history.locator('summary').click()
    await fits(page)
    if (width === 1440) await download(page, history.locator('a[download]').first())

    await page.goto(server.url + 'deploy/')
    const buttons = page.locator('a.deployment-button')
    const hasAlpha = manifest.releases.some(r => r.rollingTag === 'alpha')
    assert.equal(await buttons.count(), hasAlpha ? 3 : 2)
    for (const mode of ['dark', 'light']) {
      await theme(page, mode, mode === 'dark')
      await fits(page)
      const button = buttons.first()
      await page.mouse.move(0, 0)
      await contrast(button)
      await button.hover()
      await contrast(button)
      await page.mouse.down()
      await contrast(button)
      await page.mouse.move(0, 0)
      await page.mouse.up()
      await button.focus()
      // macOS WebKit uses Option+Tab to include links in keyboard navigation.
      await page.keyboard.press(engine === 'webkit' && process.platform === 'darwin' ? 'Alt+Tab' : 'Tab')
      const focused = page.locator('.deployment-download a:focus-visible')
      assert.equal(await focused.count(), 1)
      assert.notEqual(await focused.evaluate(el => getComputedStyle(el).outlineStyle), 'none')
    }
    if (width === 390 || width === 1440) {
      for (const link of await page.locator('.deployment-download a[download]').all()) {
        await download(page, link)
      }
    }
    for (const path of ['manual', 'backup', 'upgrade', 'configuration']) {
      await page.goto(server.url + 'deploy/' + path + suffix)
      await fits(page)
    }
    console.log(`${target} ${width}px: navigation, themes, release links, downloads and layout OK`)
  } finally {
    await page.close()
  }
}

async function search(width, fallback = false) {
  const mobile = width < 768
  const page = await browser.newPage({
    viewport: { width, height: mobile ? 780 : 900 }, isMobile: mobile, hasTouch: mobile
  })
  if (fallback) {
    await page.addInitScript(() => { Object.defineProperty(Intl, 'Segmenter', { value: undefined }) })
  }
  monitor(page)
  const queries = [
    ['手动部署', 'deploy/manual', '手动-docker-compose'],
    ['备份恢复', 'deploy/backup', '项目目录备份与恢复'],
    ['Beta.6', 'releases', 'v0-9-5-beta-6'],
    ['WebSocket', 'wiki/transport', 'websocket-与-http'],
    ['Cron 签到', 'wiki/workflows', '设置签到计划']
  ]
  try {
    await page.goto(server.url)
    assert.equal(await page.locator('link[rel="prefetch"]').count(), 0)
    assert.equal(await page.evaluate(() => performance.getEntriesByType('resource')
      .some(entry => entry.name.includes('localSearchIndex') || entry.name.endsWith('.woff2'))), false)
    const input = page.locator('#localsearch-input')
    const result = page.locator('.VPLocalSearchBox .result').first()
    const open = async () => {
      if (mobile) await page.getByRole('button', { name: '搜索文档' }).tap()
      else await page.keyboard.press('Control+k')
      await input.waitFor()
    }
    await open()
    await input.fill('备份')
    await result.waitFor()
    await page.getByTitle('清空搜索').click()
    await result.waitFor({ state: 'hidden' })
    assert.equal(await input.inputValue(), '')
    await page.keyboard.press('Escape')
    await input.waitFor({ state: 'hidden' })
    for (const [text, route, hash] of queries) {
      await open()
      await input.fill(text)
      await result.waitFor()
      const href = new URL(await result.getAttribute('href'), server.url)
      const expected = new URL(route + suffix + '#' + hash, server.url)
      assert.equal(href.href, expected.href, `${text}: ${href} instead of ${expected}`)
      const box = await result.boundingBox()
      assert.ok(box.y >= 0 && box.y + box.height <= page.viewportSize().height, text)
      if (mobile) await result.tap()
      else {
        await page.keyboard.press('ArrowDown')
        await page.keyboard.press('ArrowUp')
        await page.keyboard.press('Enter')
      }
      await input.waitFor({ state: 'hidden' })
      await page.waitForURL(expected.href)
      await landing(page, hash)
    }
    console.log(`${target} ${width}px: all five searches and landing headings OK (fallback=${fallback})`)
  } finally {
    await page.close()
  }
}

try {
  for (const width of [320, 390, 768, 1440]) await layout(width)
  for (const width of [390, 1440]) await upgradeLinks(width)
  await search(1440)
  await search(390)
  await search(320, true)
  assert.deepEqual(errors, [])
} finally {
  await browser.close()
  server.close()
}
