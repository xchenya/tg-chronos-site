---
pageClass: deployment-guide
---

<script setup>
import VersionLinks from './.vitepress/theme/VersionLinks.vue'
</script>

<style src="./deploy/anchors.css"></style>

# 发行记录

<VersionLinks />

新装可用[默认安装包](/deploy/)。指定版本请核对渠道、固定摘要和已知限制，下载配套的文件和 SHA-256。旧版仅列出实际发布过的文件。已有实例请先看[升级与回退](/deploy/upgrade)。

::: details 如何使用固定版本下载
选择同一版本、同一修订的文件和校验文件。使用[部署 ZIP](/deploy/#zip)时，将示例中的文件名换为实际下载名。使用版本化安装脚本时，先核对[一键安装的前提条件](/deploy/#一键安装-推荐)，在下载目录将 `脚本名` 替换为实际文件名（含 `.sh`），执行 `sha256sum -c 脚本名.sha256 && sudo sh ./脚本名`。永久入口 `install.sh` 始终跟随默认版本。

单独运行版本化脚本默认从 GitHub Pages 获取 ZIP，可用 `--source cloudflare` 切换。Alpha.14 修订 2 保留旧域名 `tg-chronos-site.pages.dev`，如不可用请选择 GitHub 来源或直接下载对应 ZIP。
:::

<!--@include: .vitepress/generated/releases.md-->

TG Chronos 是独立开发的自托管工具，与 Telegram 官方无隶属关系。应用源码仓库保持私有。公开镜像包含运行所需的 Python 与前端文件，接收者可以查看已分发的文件。
