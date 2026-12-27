import { readFile } from 'node:fs/promises'
import { createServer } from 'node:http'
import { extname, resolve, sep } from 'node:path'
import targets from '../site-targets.json' with { type: 'json' }

const types = {
  '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html; charset=utf-8',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.ico': 'image/x-icon'
}

// Serve only files that would exist on the selected Pages host. No SPA fallback.
export async function preview(target, directory = 'docs/.vitepress/dist') {
  const base = new URL(targets[target]).pathname
  const root = resolve(directory)
  const server = createServer(async (req, res) => {
    try {
      const path = decodeURIComponent(new URL(req.url, 'http://localhost').pathname)
      if (!path.startsWith(base)) throw new Error('wrong base')
      let route = path.slice(base.length)
      if (path.endsWith('/')) route += 'index.html'
      else if (target === 'cloudflare' && !extname(route)) route += '.html'
      const file = resolve(root, route)
      if (!file.startsWith(root + sep)) throw new Error('outside dist')
      const body = await readFile(file)
      res.writeHead(200, {
        'Content-Type': types[extname(file)] ?? 'application/octet-stream',
        'Content-Length': body.length
      })
      res.end(body)
    } catch {
      res.writeHead(404).end()
    }
  })
  await new Promise((ok, reject) => server.on('error', reject).listen(0, '127.0.0.1', ok))
  const origin = `http://127.0.0.1:${server.address().port}`
  return { url: origin + base, close: () => server.close() }
}
