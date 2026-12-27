import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { tokenizeChinese } from '../docs/.vitepress/search.ts'

const [dist = 'docs/.vitepress/dist', baseline, docs = 'docs'] = process.argv.slice(2)

// Follow the VitePress 1.6.4 serialization path. A module-scoped cache could
// work during indexing but disappear when the browser revives the function.
function revive(folder, intl = Intl) {
  const html = readFileSync(join(folder, 'index.html'), 'utf8')
  const match = html.match(/__VP_SITE_DATA__=deserializeFunctions\(JSON\.parse\((.*?)\)\);/)
  assert.ok(match, 'VitePress site metadata not found')
  const site = JSON.parse(JSON.parse(match[1]))
  const serialized = site.themeConfig.search.options.miniSearch.options.tokenize
  assert.ok(serialized.startsWith('_vp-fn_'))
  return new Function('Intl', 'return ' + serialized.slice(7))(intl)
}

const files = readdirSync(docs, { recursive: true })
  .filter(name => name.endsWith('.md') && !name.startsWith('.vitepress')).sort()
const lines = files.flatMap(file => readFileSync(join(docs, file), 'utf8').split(/\r?\n/))
  .map(line => line.trim()).filter(Boolean)
const noSegmenter = revive(dist, {})
assert.deepEqual(noSegmenter('手动部署 Beta.6'), ['手动部署', '手动', '动部', '部署', 'Beta', '6'])
assert.deepEqual(noSegmenter('😊 !!!'), [])
assert.deepEqual(noSegmenter('𠮷野家'), ['𠮷野家', '𠮷野', '野家'])

let constructions = 0
const revived = revive(dist, {
  Segmenter: class extends Intl.Segmenter {
    constructor(...args) {
      super(...args)
      constructions++
    }
  }
})
assert.deepEqual(revived('WebSocket 8765'), ['WebSocket', '8765'])
assert.equal(constructions, 0)
for (const line of lines) assert.deepEqual(revived(line), tokenizeChinese(line), line)
assert.equal(constructions, 1)
console.log(`${files.length} pages, ${lines.length} lines: browser callback matches indexer, one segmenter, fallback OK`)

if (baseline) {
  const before = revive(baseline)
  const after = revive(dist)
  const oldFallback = revive(baseline, {})
  for (const line of lines) {
    assert.deepEqual(after(line), before(line), line)
    assert.deepEqual(noSegmenter(line), oldFallback(line), line)
  }
  const timings = { before: [], after: [] }
  const batch = [...lines, ...lines]
  for (let round = 0; round < 7; round++) {
    const runs = Object.entries({ before, after })
    for (const [name, tokenize] of round % 2 ? runs.reverse() : runs) {
      const start = performance.now()
      for (const line of batch) tokenize(line)
      timings[name].push(Number((performance.now() - start).toFixed(2)))
    }
  }
  for (const [name, values] of Object.entries(timings)) {
    console.log(name, 'median (ms)', values.toSorted((a, b) => a - b)[3], 'rounds', values.join(', '))
  }
}
