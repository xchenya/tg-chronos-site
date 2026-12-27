# TG Chronos 公开站

[产品介绍](https://xchenya.github.io/tg-chronos-site/) · [部署指南](https://xchenya.github.io/tg-chronos-site/deploy/) · [Wiki](https://xchenya.github.io/tg-chronos-site/wiki/) · [发行记录](https://xchenya.github.io/tg-chronos-site/releases.html)

使用 VitePress 默认主题和本地搜索，以简体中文提供用户文档。站点由此仓库的 GitHub Actions 发布至 GitHub Pages。应用源码保持私有。公开镜像包含运行所需的 Python 和前端文件。

## 构建和预览

使用 `.node-version` 指定的 Node.js 和对应的 npm，以及 Python 3.9 或以上。

```sh
npm ci
npm run build
npm run preview -- --host 127.0.0.1
```

打开预览命令显示的 `/tg-chronos-site/` 路径。直接编写 `docs/` 中的 Markdown。部署模板在 `tg-chronos-deploy/`。手动页面从 `compose.manual.yaml` 和发行清单生成 YAML，一键安装器与 ZIP 使用自己的宿主目录模板。首页、部署和发行页面使用同一份构建期版本摘要，最新发布按 `publishedAt` 选取，默认安装遵循 `releases.json.current`，手动 YAML 优先使用默认版本声明的滚动标签。

## 本地回归

在上述 `npm ci` 之后安装锁定版 Playwright 的 Chromium，准备 Docker Compose 插件。测试读取本地构建产物和临时夹具，Compose 只执行 `config`，无需连接守护进程。发行同步测试替换了远程镜像校验，不会访问真实发行接口。

```sh
./node_modules/.bin/playwright install chromium --only-shell
python3 scripts/prepare-site.py --verify-archives
npm run build
python3 -m unittest discover -s tests -v
python3 tests/check_site.py github
node tests/tokenizer.mjs
node tests/browser.mjs github
CF_PAGES=1 npm run build
python3 tests/check_site.py cloudflare
node tests/tokenizer.mjs
node tests/browser.mjs cloudflare
git diff --check
git diff --exit-code -- releases.json release-archives.json docs/public/deploy/
```

第二次构建会替换第一次的 `dist`。先完成 GitHub 产物检查，或复制后把目录作为检查脚本的第二个参数传入。普通 PR 通过 `check-site.yml` 执行只读检查，不需要发布凭据，也不部署站点。

浏览器回归会实际点击 Wiki 到升级章节及固定发行的链接，并检查落地标题没有被导航栏遮住。也可用 `./node_modules/.bin/playwright install webkit` 安装 WebKit，再对保留的产物执行 `node tests/browser.mjs github path/to/dist webkit` 或相应的 `cloudflare` 命令。

## 加载与搜索性能

使用 VitePress 的无内置字体主题和系统字体。站内跳转按需加载目标页面，避免在首次访问时预取整栏文档。Cloudflare 的长缓存只用于 `/assets/` 下带内容哈希的文件。永久下载入口、指针与配套校验文件仍须重新验证。

VitePress 1.6.4 按页面渲染完成的先后顺序分配本地搜索索引 ID。当前站点使用 `buildConcurrency: 1` 保持索引和引用它的脚本在相同输入下稳定。页面规模增长时，可比较同一目标连续构建的时间与 `assets/chunks/` 文件名后再调整。代码组选项卡的内部 ID 仍可能变化，整站 HTML 不适合用作发行包的字节校验依据。

比较同一平台的两份本地构建时，把以下示例路径换成实际目录。只使用可信的本地构建，分词测试会执行 VitePress 序列化的分词回调。`before/docs` 为用于两次分词的同一份 Markdown 语料。

```sh
node tests/tokenizer.mjs after/dist before/dist before/docs
node tests/measure.mjs github before/dist after/dist
```

分词微基准先逐行核对输出，再交替运行七轮，每轮重复两遍。浏览器测试用本地未压缩 HTTP，首页统计包括 HTML 和必需资源，排除可选预取。公共 JS 是 app、theme 和 framework 三个共享文件的合计。搜索预热后，五组查询各做五次，报告从输入到首条结果进入渲染帧的中位数，包含主题防抖时间。这些数据只用于本机对比。

## 同步新发行

主程序在完成 Docker Hub 发行和隔离验证后，调用公开仓库的可复用工作流。调用只传入无需脱敏即可公开的 JSON。使用专门的 GitHub App 安装令牌或 fine-grained PAT，限定到 `xchenya/tg-chronos-site`，权限只需仓库 **Contents: Read and write**。令牌由调用方通过 `WEBSITE_RELEASE_TOKEN` 传入。

```yaml
sync-website:
  needs: publish-dockerhub
  permissions: {}
  uses: xchenya/tg-chronos-site/.github/workflows/sync-release.yml@main
  with:
    release: ${{ needs.publish-dockerhub.outputs.website_release_json }}
  secrets:
    WEBSITE_RELEASE_TOKEN: ${{ secrets.WEBSITE_RELEASE_TOKEN }}
```

`release` 是 `releases.json` 中的单条公开发行记录。必填字段为 `version`、`channel`、`tag`、`digest`、`publishedAt`（UTC）、`platforms`、`changes` 和 `limitations`。后两个字段使用单行纯文本数组。Alpha 的 `rollingTag` 为 `alpha`，Stable 为 `latest`，Beta 和 RC 省略此字段。首次启用滚动标签可重送清单中现有的版本和摘要；同步会保留原有版本说明及部署包。

同步工作流匿名验证版本标签、固定摘要和适用的滚动标签是否返回同一个双架构索引，并预构建双平台。通过后提交更新后的发行清单、安装脚本、ZIP 和校验文件到公开仓库 `main`。GitHub Pages 和 Cloudflare Pages 均由该推送触发。已同步的发行重送时不会重复部署。Stable 发布后，后续 Alpha 只更新发行记录。若并发推送被拒绝，重新运行同步以使用最新的清单。

获准同步新发行时，维护者可以在隔离的站点 checkout 运行 `python3 scripts/sync-release.py /path/to/public-release.json`，再构建双平台并验收。脚本先核对历史归档，再联网验证发行，输出对应的版本化路径。新发行应有四个文件。审查 `releases.json`、`release-archives.json` 和这些文件（新版本化文件需按输出路径逐个 `git add -f`）。公共 `main` 上的推送会触发正式发布。

永久入口 `/install.sh` 每次运行都从所选站点读取当前安装器的 SHA-256 和版本化文件名。版本化安装器继续校验 ZIP 及固定镜像。`/deploy/tg-chronos-deploy.zip` 与当前推荐版本的 ZIP 内容一致，`/deploy/tg-chronos-deploy-alpha.zip` 使用 Docker Hub 的 `alpha` 滚动标签。构建自动生成两个 ZIP 入口和各自的校验文件。已发布的版本化安装脚本、ZIP 和校验文件随仓库保留，并由发行记录列出。

## 历史归档与新修订

`release-archives.json` 逐版记录已发布文件的 SHA-256。空数组代表该版本没有部署文件，数组按初版、修订 2、修订 3 依次排列。Alpha.13 与 Alpha.14 初版只有 `zip`，其余已有修订同时含 `zip` 和 `installer`。每个文件都必须有内容为“摘要、两个空格、原文件名、换行”的同名 `.sha256` 文件。

普通构建会核对清单、文件、镜像、安装器和校验文件，缺失或不一致时停止。请从可信发布提交找回原始字节，不能用当前模板补做、编辑历史哈希或移除链接来让构建通过。模板调整只影响滚动 ZIP 和今后显式生成的包。

只有批准创建新修订时，才在隔离分支将对应记录的 `bundleRevision` 加一（省略时为 1），运行 `python3 scripts/prepare-site.py --archive-version 版本号`。该命令只追加下一修订，已有修订只校验。保留所有旧文件，核对四个新路径、两份清单、固定镜像及双平台结果。尚未发布时如需放弃，撤回本次清单改动，仅移出本次新增且确认未发布的文件。

## 双平台发布

GitHub Pages 使用 `/tg-chronos-site/`。Cloudflare Pages 注入 `CF_PAGES=1` 时使用根路径，正式地址为 `https://tg-chronos.pages.dev/`。原项目 `https://tg-chronos-site.pages.dev/` 继续从同一公开仓库发布，并使用新地址作为 canonical。两个平台均在仓库根执行 `npm run build`，发布 `docs/.vitepress/dist`。Cloudflare 的生产分支为 `main`，Node.js 读取 `.node-version`，其自带 npm 版本以 `package.json` 的锁定版本为准。

预览时使用与构建相同的环境变量。切换目标后重新构建并执行对应的本地检查。
