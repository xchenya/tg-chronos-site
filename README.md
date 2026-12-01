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

打开预览命令显示的 `/tg-chronos-site/` 路径。直接编写 `docs/` 中的 Markdown。部署包模板在 `tg-chronos-deploy/`，ZIP 和校验文件由构建生成。

## 同步新发行

1. 确认正式发行记录和发布日期，从无登录凭据的环境验证 Docker Hub 标签、固定索引摘要和架构。
2. 在 `releases.json` 首条添加版本、正式发布时间、渠道、镜像、架构、用户可读的变更和限制，再更新 `current`。仅在已验证镜像和部署包时更新首页推荐版本。
3. 如有需要更新部署模板。运行构建并从本地预览下载生成的 ZIP，用同一文件进行隔离新装、健康和持久化验收。
4. 审查公开文案和安装包，通过后提交到 `main`。Pages 构建完成后，以匿名访问复核页面、下载与哈希。

本仓库的工作流只读取公开站点仓库。公开内容不应包含真实账号、授权会话、私有运维信息或未发布版本。
