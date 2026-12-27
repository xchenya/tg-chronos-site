# 配置与镜像摘要

[仅复制 YAML](./manual#参数说明)时，直接编辑 `compose.yaml`，默认没有 `.env`。一键安装与部署 ZIP 使用下面的文件。请以解压得到的模板和实际挂载为准。

| 文件 | 设置 | 默认值与用途 |
| --- | --- | --- |
| `.env` | `TG_CHRONOS_IMAGE` | 推荐版和版本化 ZIP 用固定摘要，Alpha 滚动 ZIP 用 `:alpha` |
| `.env` | `TG_CHRONOS_UPDATE_SOURCE` | `dockerhub`，用于查询更新 |
| `.env` | `TG_CHRONOS_BIND` / `TG_CHRONOS_PORT` | `127.0.0.1` / `8765`，仅宿主回环可达 |
| `.env` | `TG_CHRONOS_PUBLIC_ORIGIN` | 使用域名时填写匹配证书和浏览器地址的完整 HTTPS 来源 |
| `.env` | `TG_CHRONOS_TRUSTED_PROXIES` | 应用实际看到的可信代理 IP 或最小必要网段 |
| `.env` | `COMPOSE_PROJECT_NAME` | 初始化生成的独立项目名，Alpha.13 需[自行指定](./#zip) |
| `config/config.env` | `ENABLED` / `DRY_RUN` | `false` / `true`，停用自动化派发并开启试运行 |

改动 `.env` 后，运行 `docker compose up -d --wait --wait-timeout 90` 使配置生效。修改运行策略文件后，在工作台空闲时重启容器并核对生效值。

## Telegram 出站代理 {#telegram-proxy}

Telegram 出站代理自 v0.9.5-alpha.18 起可用。

没有部署预设且 WebUI 选择继承时，Telegram 默认直连。需要预设代理时，在 Compose 的 `services.chronos.environment` 将 `TG_CHRONOS_PROXY_URL` 或 `TG_CHRONOS_PROXY_URL_FILE` 传入容器，两者互斥。同时设置会使继承该预设的 Telegram 连接停止。在宿主 `.env` 中填写时，也要通过 Compose 将对应变量传入容器。

| 设置 | 用法 |
| --- | --- |
| `TG_CHRONOS_PROXY_URL` | 代理地址，例如 `socks5://proxy.example.com:1080` 或 `http://proxy.example.com:3128`。后者使用 HTTP CONNECT。 |
| `TG_CHRONOS_PROXY_URL_FILE` | 容器内的代理 URL 文件路径，例如 `/config/telegram-proxy-url`。文件仅供部署者和容器运行用户读取，供容器读取时使用只读挂载。 |

代理地址须从容器可达。容器内的 `127.0.0.1` 指向容器自身；同一 Docker 网络的代理可用服务名，宿主代理使用容器实际可达的网关。用户名与密码须成对提供，其中的 URL 保留字符需百分号编码。含凭据的 URL 优先通过文件传入。拥有 Docker 检查权限的人员可读取容器环境。

预设只用于 Telegram MTProto。WebUI 的 HTTPS 反代、Docker Hub、更新查询及通知出口分别配置。[工作台代理设置](/wiki/accounts#telegram-proxy)

## 固定镜像

短标签便于阅读和安装。固定摘要指定具体的多架构镜像索引，适合新装复现、升级和回退。当前安装包使用：

<!--@include: ../.vitepress/generated/image.md-->

ZIP 的 SHA-256 校验的是下载文件，镜像 digest 校验的是 Docker Hub 上的镜像索引。历史版本的完整摘要见[发行记录](/releases)。

## 目录与权限

手动模板绑定 `config`、整个 `data`、`data/runtime` 和 `logs`。ZIP 和一键安装分别绑定 `data/sessions`、`data/database`、`data/backups` 等子目录。Beta.6 固定包还把 `data/runtime` 绑定到 `/var/lib/tg-chronos/runtime`，早期固定包可能没有这个挂载。备份须以实际布局为准，保留整个 `data`。

容器以 UID/GID `10001:10001` 运行，根文件系统只读、移除 capabilities 并禁止提权。它无需 Docker socket 或宿主机权限。绑定目录权限为 `0700`，凭据为 `0600`。在受保护的终端检查 `docker compose config` 解析的路径与镜像，输出可能含敏感配置，不要公开粘贴。

一键安装需要普通 Linux Docker 的 UID 映射。使用 rootless Docker 或 user namespace 时，请[按映射设置权限](./troubleshooting#容器无法读取配置)后再手动启动。
