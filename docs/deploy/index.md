<script setup>
import DeploymentDownload from '../.vitepress/theme/DeploymentDownload.vue'
import deployment from '../.vitepress/generated/deployment.json'
</script>

# 部署指南

需要 Linux AMD64 或 ARM64、Docker Engine 与支持 `up --wait --wait-timeout` 的 Compose 插件。当前推荐版本为 <code>{{ deployment.tag }}</code>。新装默认停用自动化派发并开启试运行。

新装任选一种方式。[一键安装](#一键安装-推荐)自动准备并启动，[部署 ZIP](#zip)解压后运行包内初始化脚本，[仅复制 YAML](#手动-docker-compose)须先在宿主机准备绑定目录。已有实例请按[升级与回退](./upgrade)操作。

计划切换到 Beta.6 时，先核对[镜像过渡与运行目录](./upgrade#beta6-bootstrap)。

## 一键安装（推荐）

适用于本机普通 Linux Docker。每次执行时，安装脚本读取官网当前发行信息，校验版本化安装器和 ZIP，并按固定镜像摘要安装。Debian / Ubuntu 所需工具为 curl、unzip、OpenSSL、iproute2 与 coreutils。rootless 或启用用户命名空间映射的主机请用[手动方式](./manual#prepare)。

<!--@include: ../.vitepress/generated/install.md-->

默认安装到 `/opt/tg-chronos`，端口为 `8765`。可在脚本命令后加 `--dir /绝对路径 --port 其他端口`。请选择一个尚不存在的目录。同一宿主的多份实例须使用不同端口。以 root 登录时可省略命令中的 sudo。安装器会检查依赖、空间和端口，生成独立管理员密码，并在启动后检查健康状态。已有安装请走[升级流程](./upgrade)。

Beta.1 提供独立的[固定部署 ZIP](https://tg-chronos.pages.dev/deploy/tg-chronos-deploy-v0.9.5-beta.1.zip)和 [SHA-256 校验文件](https://tg-chronos.pages.dev/deploy/tg-chronos-deploy-v0.9.5-beta.1.zip.sha256)。已有实例切往 Beta 请先核对[已验收的升级路径](./upgrade#beta1-data-format)及[渠道切换方法](./upgrade#release-channels)。

<DeploymentDownload kind="installer" />

[查看永久安装脚本源码](https://github.com/xchenya/tg-chronos-site/blob/main/tg-chronos-deploy/install-current.sh)

## 部署 ZIP {#zip}

推荐版使用当前推荐发行的固定镜像摘要。

<DeploymentDownload kind="bundle" />

<p v-if="deployment.downloads.alpha">Alpha 滚动版使用 <code>xchenya/tg-chronos:alpha</code>，每次手动拉取时获取标签当时指向的镜像。</p>

<DeploymentDownload kind="alpha" />

指定旧版本或回退时，可从[发行记录](/releases)下载对应版本。

在普通 Linux Docker 主机上准备 unzip、OpenSSL、curl、coreutils 和 sudo。将 ZIP 与对应校验文件放在同一个受保护的新目录中。下面以推荐版为例，使用其他版本时将第一行换成实际文件名。仅在新解压的完整包内运行一次 `init.sh`，它依赖 `.env.example` 和 `config/config.env.example`。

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

记录上一步输出的绝对路径，进入该项目目录。初始化脚本已经生成 `.env`、项目名和初始凭据，先确认回环端口空闲。多实例请编辑 `.env` 中的 `TG_CHRONOS_PORT` 并同步修改健康检查端口。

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
