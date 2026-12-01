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

打开预览命令显示的 `/tg-chronos-site/` 路径。直接编写 `docs/` 中的 Markdown。部署模板在 `tg-chronos-deploy/`。手动页面从 `compose.manual.yaml` 和发行清单生成 YAML，一键安装器与 ZIP 使用自己的宿主目录模板。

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

网站维护者可以在隔离的站点 checkout 运行 `python3 scripts/sync-release.py /path/to/public-release.json`，再构建双平台并验收。该脚本输出本次要保留的四个版本化文件路径。提交 `releases.json` 和这些文件（生成目录下的版本化文件需用 `git add -f`），将公共 `main` 推送后即触发发布。

永久入口 `/install.sh` 每次运行都从所选站点读取当前安装器的 SHA-256 和版本化文件名。版本化安装器继续校验 ZIP 及固定镜像。`/deploy/tg-chronos-deploy.zip` 与当前推荐版本的 ZIP 内容一致，`/deploy/tg-chronos-deploy-alpha.zip` 使用 Docker Hub 的 `alpha` 滚动标签。构建自动生成两个 ZIP 入口和各自的校验文件。已发布的版本化安装脚本、ZIP 和校验文件随仓库保留，并由发行记录列出。

## 双平台发布

GitHub Pages 使用 `/tg-chronos-site/`。Cloudflare Pages 注入 `CF_PAGES=1` 时使用根路径，正式地址为 `https://tg-chronos.pages.dev/`。原项目 `https://tg-chronos-site.pages.dev/` 继续从同一公开仓库发布，并使用新地址作为 canonical。两个平台均在仓库根执行 `npm run build`，发布 `docs/.vitepress/dist`。Cloudflare 的生产分支为 `main`，Node.js 读取 `.node-version`，其自带 npm 版本以 `package.json` 的锁定版本为准。

干净目录运行 `npm ci`，分别用 `npm run build` 和 `CF_PAGES=1 npm run build` 验证。预览时使用同样的环境变量。改变现有版本安装文件的内容时，提高该版本的 `bundleRevision`，已发出的 ZIP 与校验文件保留原路径和字节。
