---
pageClass: deployment-guide
---

<script setup>
import DeploymentDownload from '../.vitepress/theme/DeploymentDownload.vue'
import VersionLinks from '../.vitepress/theme/VersionLinks.vue'
import deployment from '../.vitepress/generated/deployment.json'
</script>

<style src="./anchors.css"></style>

# 部署指南

<VersionLinks />

在 Linux AMD64 或 ARM64 上准备 Docker Engine 和支持 `up --wait --wait-timeout` 的 Compose 插件。新装默认停用自动化派发并开启试运行。选择一种安装方式即可。

- [一键安装](#一键安装-推荐)和[推荐 ZIP](#zip)使用 <code>{{ deployment.tag }}</code> 对应的[固定镜像摘要](./configuration#固定镜像)。
- [仅复制 YAML](./manual)使用 <code>{{ deployment.composeTag }}</code>。<span v-if="deployment.rollingTag">这是滚动标签，拉取时可能指向不同的镜像。</span><span v-else>这是版本标签，严格复现时请使用固定摘要。</span>启动前须准备绑定目录。
- [指定版本或旧版](/releases)请到对应发行记录下载固定包和 SHA-256。从 Alpha.21 升级可参考[分段升级示例](./upgrade#alpha21-staged)。切换到 Beta.6 前先核对[运行目录](./upgrade#beta6-bootstrap)。

## 一键安装（推荐）

适用于本机普通 Linux Docker。每次执行时，安装脚本读取官网当前发行信息，校验版本化安装器和 ZIP，并按固定镜像摘要安装。Debian / Ubuntu 所需工具为 curl、unzip、OpenSSL、iproute2、coreutils 与 diffutils（提供 `cmp`）。rootless 或启用用户命名空间映射的主机请用[手动方式](./manual#prepare)。

<!--@include: ../.vitepress/generated/install.md-->

默认安装到 `/opt/tg-chronos`，端口为 `8765`。如需自定义，请在上面 `sudo sh ./install.sh` **这一行**末尾添加 `--dir /绝对路径 --port 其他端口`。目录须尚不存在，端口须空闲。以 root 登录时可省略 sudo。加 `--source github` 或 `--source cloudflare` 可切换后续发行信息、版本化安装器和 ZIP 的来源，最初两次下载仍使用命令中的地址。

安装器会检查依赖、空间和端口，生成独立管理员密码，并在启动后检查健康状态。Alpha.21 初版和修订 2 都在初始化后、拉取镜像前检查同名项目，包括已停止的容器。若发生冲突，请保留新目录并核对原实例，勿在新目录直接启动。已有安装请走[升级流程](./upgrade)。

<DeploymentDownload kind="installer" />

[查看永久安装脚本源码](https://github.com/xchenya/tg-chronos-site/blob/main/tg-chronos-deploy/install-current.sh)

## 部署 ZIP {#zip}

推荐版与上方默认安装的固定 ZIP 字节一致。请同时下载对应的校验文件。

<DeploymentDownload kind="bundle" />

<p v-if="deployment.downloads.alpha">Alpha 滚动版使用 <code>xchenya/tg-chronos:alpha</code>，每次手动拉取时获取标签当时指向的镜像。</p>

<DeploymentDownload kind="alpha" />

::: details 旧版下载与渠道切换
指定版本时，从[发行记录](/releases)查找对应版本下的下载与校验文件，例如 [Beta.1 固定包](/releases#v0-9-5-beta-1)。已有实例请按来源版本核对[升级与回退](./upgrade)，另见 [Beta.1 升级路径](./upgrade#beta1-data-format)和[渠道切换方法](./upgrade#release-channels)。
:::

在普通 Linux Docker 主机上准备 unzip、OpenSSL、curl、coreutils 和 sudo。将 ZIP 与对应校验文件放在同一个受保护的新目录中。下面以推荐版为例，使用其他版本时将第一行换成实际文件名。仅在新解压的完整包内运行一次 `init.sh`，它依赖 `.env.example` 和 `config/config.env.example`。

[Alpha.21 修订 2](/releases#v0-9-5-alpha-21) 会在写入前核对 `compose.yaml` 和两个示例文件。若模板缺失、内容异常或 `config` 中有额外文件或目录，初始化会停止。请保留原目录，重新校验并解压到新目录。手动安装时请在初始化后修改 `.env`，不要预先改写模板。

::: warning 使用初版包时请特别注意
Alpha.21 和 Beta.6 初版会检查已有的 `.env`、`config/config.env`、`config/webui-password`、`data` 和 `logs`。但缺少 `compose.yaml` 时仍可能提示初始化完成，`config` 中混入的其他文件也会被递归更改属主。请勿合并旧配置、覆盖解压或在失败目录重试。滚动 ZIP 的额外模板和目录检查不会补到已发布的固定包中。
:::

```sh
bundle=tg-chronos-deploy.zip
(
  set -eu
  umask 077
  sha256sum -c "$bundle.sha256"
  target=$(mktemp -d ./chronos-XXXXXXXX)
  unzip -q "$bundle" -d "$target"
  cd "$target/tg-chronos-deploy"
  pwd -P
  sh init.sh
)
```

初始化成功后，进入上一步输出的项目目录。检查 `.env` 中的 `COMPOSE_PROJECT_NAME` 和 `TG_CHRONOS_PORT`。Alpha.13 的历史包没有自动生成项目名，请先在 `.env` 中增加独立项目名，例如 `COMPOSE_PROJECT_NAME=chronos-alpha13`。每个实例须使用不同的项目名和空闲回环端口，修改端口后也要更新下方的健康检查命令。

先在受保护终端查看 `docker compose config`，确认当前环境没有覆盖包内的镜像、端口和路径。ZIP 内的 `init.sh` 不检查 Docker 中的同名项目。运行 `docker compose ps -a`，如列出任何容器（包括已停止的），请停止操作并核对项目。仅在确认是新项目后执行以下命令。

```sh
docker compose config -q &&
docker compose pull &&
docker compose up -d --wait --wait-timeout 90 &&
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:8765/healthz
```

## 手动 Docker Compose

[只复制 YAML 或使用面板部署](./manual)时，没有 ZIP 的模板和 `init.sh`。请先让宿主机管理员准备四个绑定目录，再拉取镜像并验证健康。不要在已有实例上重复初始化。

## 登录与接入 Telegram

默认只在宿主机的 `127.0.0.1:8765` 监听。同机可直接打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。远程实例未配置公开 HTTPS 来源时，使用 [SSH 回环隧道](./https#ssh-tunnel)。有域名时，保持回环绑定并配置 [HTTPS 反向代理与 WebSocket](./https#public-origin)。如果直接打开服务器 IP 收到 400，见 [Invalid host header](./troubleshooting#invalid-host-header)。

初始用户名为 `admin`。一键安装默认目录是 `/opt/tg-chronos`，ZIP 使用上面输出的路径。在项目目录的受保护终端执行 `sudo cat config/webui-password`。一键安装若由 root 执行，需先以 root 进入目录。手动方式见[管理员登录](./manual#管理员登录)。登录后到[账号接入](../wiki/accounts)申请并添加 Telegram API，随后扫码或通过手机号登录。
