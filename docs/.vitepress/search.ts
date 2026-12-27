// VitePress serializes the callback, not its enclosing module. A named function
// keeps its own cache in both the Node indexer and the browser's revived copy.
export function tokenizeChinese(value: string): string[] {
  const cache = tokenizeChinese as typeof tokenizeChinese & { segmenter?: Intl.Segmenter }
  return (value.match(/\p{Script=Han}+|[a-z0-9]+/giu) ?? []).flatMap((word) => {
    if (!/\p{Script=Han}/u.test(word)) return [word]
    if (!cache.segmenter && typeof Intl.Segmenter === 'function') {
      cache.segmenter = new Intl.Segmenter('zh-CN', { granularity: 'word' })
    }
    const characters = Array.from(word)
    const pairs = characters.slice(1).map((letter, index) => characters[index] + letter)
    const segments = cache.segmenter
      ? Array.from(cache.segmenter.segment(word), part => part.segment)
      : []
    return [...new Set([word, ...segments, ...pairs])]
  })
}
