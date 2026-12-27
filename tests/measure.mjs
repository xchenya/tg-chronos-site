// Local, uncompressed transfer sizes and warm search UI latency. No remote requests.
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { gzipSync } from 'node:zlib'
import { chromium } from 'playwright'
import { preview } from './preview.mjs'

const [target, ...builds] = process.argv.slice(2)
const queries = ['手动部署', '备份恢复', 'Beta.6', 'WebSocket', 'Cron 签到']
const median = values => Number(values.toSorted((a, b) => a - b)[Math.floor(values.length / 2)].toFixed(2))

function sizes(dist) {
  const assets = join(dist, 'assets')
  const files = readdirSync(assets, { recursive: true, withFileTypes: true })
    .filter(entry => entry.isFile())
  const result = { assets: 0, commonJS: 0, commonGzip: 0, searchIndex: 0, indexGzip: 0 }
  for (const file of files) {
    const bytes = readFileSync(join(file.parentPath, file.name))
    result.assets += bytes.length
    if (/^(app|theme|framework)\.[\w-]+\.js$/.test(file.name)) {
      result.commonJS += bytes.length
      result.commonGzip += gzipSync(bytes, { level: 9 }).length
    }
    if (file.name.includes('localSearchIndex')) {
      result.searchIndex += bytes.length
      result.indexGzip += gzipSync(bytes, { level: 9 }).length
    }
  }
  return result
}

async function sample(browser, dist) {
  const server = await preview(target, dist)
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  page.setDefaultTimeout(10000)
  try {
    await page.goto(server.url, { waitUntil: 'networkidle' })
    // Exclude discretionary prefetches so idle scheduling doesn't bias comparisons.
    const home = await page.evaluate(() => {
      const prefetched = new Set([...document.querySelectorAll('link[rel=prefetch]')].map(link => link.href))
      const entries = ['navigation', 'resource'].flatMap(type => performance.getEntriesByType(type))
        .filter(item => !prefetched.has(item.name))
      return {
        homeRequests: entries.length,
        homeBytes: entries.reduce((sum, entry) => sum + entry.encodedBodySize, 0),
        prefetchHints: prefetched.size
      }
    })
    await page.keyboard.press('Control+k')
    const input = page.locator('#localsearch-input')
    const first = page.locator('.VPLocalSearchBox .result').first()
    await input.fill('备份')
    await first.waitFor()
    await input.evaluate(element => {
      element.addEventListener('input', () => {
        if (!element.value) return
        const start = performance.now()
        const observer = new MutationObserver(() => {
          if (!document.querySelector('.VPLocalSearchBox .result')) return
          observer.disconnect()
          requestAnimationFrame(() => performance.measure('first-result', { start, end: performance.now() }))
        })
        observer.observe(document.querySelector('.VPLocalSearchBox .results'), { childList: true, subtree: true })
      })
    })
    const rounds = []
    for (let round = 0; round < 5; round++) {
      for (const query of queries) {
        await input.fill('')
        await first.waitFor({ state: 'hidden' })
        await input.fill(query)
        await page.waitForFunction(count => performance.getEntriesByName('first-result').length > count, rounds.length)
        rounds.push(await page.evaluate(() => performance.getEntriesByName('first-result').at(-1).duration))
      }
    }
    return {
      target, dist, ...sizes(dist), ...home, warmMedianMs: median(rounds),
      perQueryMs: Object.fromEntries(queries.map((q, i) => [q, median(rounds.filter((_, n) => n % queries.length === i))]))
    }
  } finally {
    await page.close()
    server.close()
  }
}

const browser = await chromium.launch()
try {
  for (const dist of builds.length ? builds : ['docs/.vitepress/dist']) {
    console.log(JSON.stringify(await sample(browser, dist)))
  }
} finally {
  await browser.close()
}
