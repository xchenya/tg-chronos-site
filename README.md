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

1. 确认正式发行记录和发布日期，从无登录凭据的环境验证 Docker Hub 标签、固定索引摘要和架构。
2. 在 `releases.json` 首条添加版本、正式发布时间、渠道、镜像、架构、用户可读的变更和限制，再更新 `current`。仅在已验证镜像和部署包时更新首页推荐版本。
3. 如有需要更新部署模板。运行构建并从本地预览下载生成的 ZIP，用同一文件进行隔离新装、健康和持久化验收。
4. 审查公开文案和安装包，通过后提交到 `main`。Pages 构建完成后，以匿名访问复核页面、下载与哈希。

本仓库的工作流只读取公开站点仓库。公开内容不应包含真实账号、授权会话、私有运维信息或未发布版本。

## 双平台发布

GitHub Pages 使用 `/tg-chronos-site/`。Cloudflare Pages 注入 `CF_PAGES=1` 时使用根路径，正式地址为 `https://tg-chronos.pages.dev/`。原项目 `https://tg-chronos-site.pages.dev/` 继续从同一公开仓库发布，并使用新地址作为 canonical。两个平台均在仓库根执行 `npm run build`，发布 `docs/.vitepress/dist`。Cloudflare 的生产分支为 `main`，Node.js 读取 `.node-version`，其自带 npm 版本以 `package.json` 的锁定版本为准。

干净目录运行 `npm ci`，分别用 `npm run build` 和 `CF_PAGES=1 npm run build` 验证。预览时使用同样的环境变量。改变现有版本安装文件的内容时，提高该版本的 `bundleRevision`，已发出的 ZIP 与校验文件保留原路径和字节。
