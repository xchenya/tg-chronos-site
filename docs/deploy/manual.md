---
title: Docker Compose
---

<script setup>
import deployment from '../.vitepress/generated/deployment.json'
</script>

# Docker Compose {#手动-docker-compose}

## 安装

在空目录新建 `compose.yaml`，或在宝塔、1Panel、Portainer（Docker Standalone）的 Compose 项目中粘贴以下 YAML。每个实例使用独立的项目名和宿主端口。保留示例中的回环绑定，远程访问请按下方步骤选择 SSH 隧道或 HTTPS。

<!--@include: ../.vitepress/generated/manual.md-->

## 启动

在文件所在目录执行，面板用户可直接启动项目。

```sh
docker compose pull
docker compose up -d
docker compose ps
```

Compose 会使用项目目录下的绑定路径保存配置、业务数据、运行时文件和日志。TG Chronos 首次启动时自动生成独立的管理员密码。服务显示 `healthy` 后即可登录。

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

先[备份项目目录](./backup#项目目录备份与恢复)，并查阅目标版本的[发行记录](/releases)。使用滚动标签时，保留 `image` 后执行拉取。使用版本标签或固定摘要时，先修改 `image`。

```sh
docker compose pull
docker compose up -d
docker compose ps
```

升级前检查发行记录中的兼容性。需要回退时，使用旧镜像和对应的数据快照。[升级与回退](./upgrade)
