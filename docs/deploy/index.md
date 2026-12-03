<script setup>
import DeploymentDownload from '../.vitepress/theme/DeploymentDownload.vue'
import deployment from '../.vitepress/generated/deployment.json'
</script>

# 部署指南

需要 Linux AMD64 或 ARM64、Docker Engine 与支持 `up --wait` 的 Compose 插件。当前推荐版本为 <code>{{ deployment.tag }}</code>。新装默认停用自动化派发并开启试运行。

## 一键安装（推荐）

在 Linux Docker 主机上下载、校验后运行。每次执行时，安装脚本读取官网当前发行信息，校验版本化安装器和 ZIP，并按固定镜像摘要安装。Debian / Ubuntu 所需工具为 curl、unzip、OpenSSL、iproute2 与 coreutils。

<!--@include: ../.vitepress/generated/install.md-->

默认安装到 `/opt/tg-chronos`，端口为 `8765`。可在脚本命令后加 `--dir /绝对路径 --port 其他端口`。请选择一个尚不存在的目录。同一宿主的多份实例须使用不同端口。以 root 登录时可省略命令中的 sudo。安装器会检查依赖、空间和端口，生成独立管理员密码，并在启动后检查健康状态。已有安装请走[升级流程](./upgrade)。

Beta.1 提供独立的[固定部署 ZIP](https://tg-chronos.pages.dev/deploy/tg-chronos-deploy-v0.9.5-beta.1.zip)和 [SHA-256 校验文件](https://tg-chronos.pages.dev/deploy/tg-chronos-deploy-v0.9.5-beta.1.zip.sha256)。已有实例切往 Beta 请先核对[已验收的升级路径](./upgrade#beta1-data-format)及[渠道切换方法](./upgrade#release-channels)。

<DeploymentDownload kind="installer" />

[查看永久安装脚本源码](https://github.com/xchenya/tg-chronos-site/blob/main/tg-chronos-deploy/install-current.sh)

## 手动 Docker Compose

从 [Docker Compose](./manual) 复制 YAML，首次启动会生成管理员密码和持久化卷。

::: details 部署 ZIP（宿主机目录）

推荐版使用当前推荐发行的固定镜像摘要。

<DeploymentDownload kind="bundle" />

<p v-if="deployment.downloads.alpha">Alpha 滚动版使用 <code>xchenya/tg-chronos:alpha</code>，每次手动拉取时获取标签当时指向的镜像。</p>

<DeploymentDownload kind="alpha" />

指定旧版本或回退时，可从[发行记录](/releases)下载对应版本。

把 ZIP 与校验文件放在一起，使用 `sha256sum -c` 加校验文件名核对。进入解压后的 `tg-chronos-deploy` 目录后运行：

```sh
sh init.sh
docker compose pull
docker compose up -d --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8765/healthz
```

:::

## 登录与接入 Telegram

默认只在宿主机的 `127.0.0.1:8765` 监听。同机可直接打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。远程实例未配置公开 HTTPS 来源时，使用 [SSH 回环隧道](./https#ssh-tunnel)。有域名时，保持回环绑定并配置 [HTTPS 反向代理与 WebSocket](./https#public-origin)。如果直接打开服务器 IP 收到 400，见 [Invalid host header](./troubleshooting#invalid-host-header)。

初始用户名为 `admin`。一键安装和 ZIP 部署可在安装目录用 `sudo cat config/webui-password` 读取初始密码。命名卷安装按 [Docker Compose 登录步骤](./manual#管理员登录)读取。登录后到[账号接入](../wiki/accounts)申请并添加 Telegram API，随后扫码或通过手机号登录。
