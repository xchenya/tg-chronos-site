---
title: Docker Compose
pageClass: deployment-guide
---

<script setup>
import deployment from '../.vitepress/generated/deployment.json'
</script>

<style src="./anchors.css"></style>

# 手动部署 Docker Compose {#手动-docker-compose}

本页只需要一个 `compose.yaml`。在 Linux AMD64 或 ARM64 的 Docker 主机上准备 Docker Engine、支持 `up --wait --wait-timeout` 的 Compose 插件和 curl。若下载了完整 ZIP，请改用[部署包初始化步骤](./#zip)，两种布局不能混用。

## 安装

在本机创建只有管理员能访问的新目录（`0700`），以独立的 Compose 项目名命名，例如 `chronos-home`。把下面的内容保存为其中唯一的文件 `compose.yaml`。确认没有同名项目，`127.0.0.1:8765` 未占用。多个实例须使用不同的目录、项目名和宿主端口。

示例使用<span v-if="deployment.rollingTag">滚动标签</span><span v-else>版本标签</span> <code>{{ deployment.composeTag }}</code>。<span v-if="deployment.rollingTag">每次拉取时，实际镜像可能改变。</span>要复现指定版本，复制[发行记录](/releases)中的完整固定摘要替换 `image`。

<!--@include: ../.vitepress/generated/manual.md-->

## 准备绑定目录 {#prepare}

四处绑定都禁止自动建目录。**只在全新的普通 Linux Docker 项目中执行一次**。进入 `compose.yaml` 所在的真实目录，以 root 或有本机 Docker 和 sudo 权限的用户运行。请使用上方模板的相对路径和本机 Unix socket，不要带入其他项目的 Compose 环境变量。脚本不创建密码，不需要 `init.sh` 或 `.env`。遇到已有文件、链接、其他数据或执行中断时，保留现场核对，切勿清空目录重试。

```sh
sh -eu <<'SH'
umask 077
[ "$PWD" = "$(pwd -P)" ] && [ -f compose.yaml ] && [ -s compose.yaml ] && [ ! -L compose.yaml ] ||
  { echo '请进入仅含普通 compose.yaml 文件的新目录' >&2; exit 1; }
for path in ./* ./.[!.]* ./..?*; do
  [ "$path" = ./compose.yaml ] && continue
  if [ -e "$path" ] || [ -L "$path" ]; then
    echo "已有文件或数据，停止初始化：$path" >&2
    exit 1
  fi
done
[ -z "${COMPOSE_FILE:-}${COMPOSE_PROJECT_NAME:-}" ] ||
  { echo '请先核对并移除其他项目的 Compose 环境变量' >&2; exit 1; }
endpoint=${DOCKER_HOST:-}
if [ -n "${DOCKER_CONTEXT:-}" ] || [ -z "$endpoint" ]; then
  endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}')
fi
case "$endpoint" in
  unix://*) ;;
  *) echo '请在 Docker 宿主机使用本机 Unix socket' >&2; exit 1 ;;
esac
docker compose -f compose.yaml config -q
security=$(docker info --format '{{json .SecurityOptions}}')
case "$security" in
  *rootless*|*userns*) echo '请按宿主 UID/GID 映射准备目录' >&2; exit 1 ;;
esac
existing=$(docker compose -f compose.yaml ps -aq)
[ -z "$existing" ] || { echo '已有同名项目，请核对容器和目录' >&2; exit 1; }
if [ "$(id -u)" -ne 0 ]; then sudo -v; fi
mkdir config
mkdir data
mkdir data/runtime
mkdir logs
set -- chown 10001:10001 data/runtime config logs data
if [ "$(id -u)" -eq 0 ]; then "$@"; else sudo "$@"; fi
SH
```

rootless Docker 或启用了 user namespace 的主机，请管理员先[核对映射](./troubleshooting#容器无法读取配置)，按容器 `10001:10001` 对应的**宿主** UID/GID 创建上面四个 `0700` 目录，不要直接套用宿主 `10001`。

**宝塔、1Panel 或 Portainer（Docker Standalone）** 用户先保存项目，不要立即启动。让宿主机管理员确认面板实际解析的项目目录、绑定源路径和映射，在 Docker 主机上完成相同的建目录与授权。面板另存了项目文件时不要对它的管理目录执行上面的脚本。无法确认相对路径时，逐个填写已准备好的绝对源路径。

## 启动

确认上一步全部成功后，在同一目录运行。面板用户可在面板中拉取并启动，再由管理员核对状态和健康端点。更换过端口时，以下命令也要使用实际端口。

```sh
docker compose pull &&
docker compose up -d --wait --wait-timeout 90 &&
docker compose ps &&
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:8765/healthz
```

确认 `chronos` 健康且请求成功。失败时保留目录，检查 `docker compose logs --tail 100 chronos` 和[绑定路径与权限](./troubleshooting#容器无法读取配置)。首次启动由容器在没有初始密码文件且没有管理员数据库时生成密码。

## 管理员登录

在 Docker 宿主机打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)，用户名为 `admin`。请在受保护的终端读取初始密码。

```sh
docker compose exec -T chronos cat /config/webui-password
```

使用面板时，可打开 `chronos` 容器终端并执行 `cat /config/webui-password`。登录后按[账号接入](/wiki/accounts)添加自己的 Telegram 账号。

在另一台电脑登录时，尚未设置公开 HTTPS 来源的实例可走 [SSH 回环隧道](./https#ssh-tunnel)。已设置公开来源的实例使用对应的 HTTPS 地址。

## 参数说明

| 配置 | 用途 |
| --- | --- |
| `image` | 默认使用 <code>{{ deployment.composeTag }}</code>。需要固定版本时，可使用[发行记录](/releases)中的版本标签或摘要。 |
| `ports` | 默认只绑定宿主回环地址。更换端口时修改中间的 `8765`。 |
| `volumes` | `./config`、`./data`、`./data/runtime` 和 `./logs` 分别绑定到容器路径，保存配置、业务数据、在线更新运行时文件和日志。 |
| `ENABLED` / `DRY_RUN` | 默认 `false` / `true`，停用自动化派发并启用试运行。 |

更新时保留项目目录和其中的绑定数据路径。[高级配置、固定镜像摘要与权限](./configuration)

## 公网访问

`127.0.0.1:8765:8765` 只绑定宿主回环地址。改为 `8765:8765` 会发布宿主端口，WebUI 仍按原有 Host 允许列表校验请求。以服务器 IP 裸 HTTP 访问时，未经允许的 Host 会收到 `400 Invalid host header`。有域名时，保留回环绑定，在 `services.chronos.environment` 设置匹配证书和浏览器地址的 `TG_CHRONOS_PUBLIC_ORIGIN`，再配置 [HTTPS 反向代理](./https#public-origin)。[排查 Invalid host header](./troubleshooting#invalid-host-header)

## 更新

不要重跑新装步骤。先核对版本兼容性和挂载，记录实际镜像摘要，完成[停机备份](./backup#项目目录备份与恢复)，再按[升级与回退](./upgrade)切换。滚动标签可能已改变，回退须使用旧固定镜像与对应的完整快照。
