<script setup>
import DeploymentDownload from '../.vitepress/theme/DeploymentDownload.vue'
</script>

# 部署指南

在 Linux AMD64 或 ARM64 上准备 Docker Engine、可使用 `up --wait` 的 Docker Compose v2、OpenSSL、curl 和解压工具。宿主机需要能访问 Docker Hub；接入账号后，应用还需要能访问 Telegram。每位管理员使用独立实例、端口、目录和凭据。

## Docker Compose 快速安装

<DeploymentDownload />

把两个下载文件放在同一目录，用 `sha256sum -c tg-chronos-deploy-*.zip.sha256` 校验。将 ZIP 解压到自己的空目录，进入解压得到的 `tg-chronos-deploy` 目录。

```sh
sh init.sh
docker compose pull
docker compose up -d --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8765/healthz
```

初始化会为本实例生成管理员密码，由普通用户执行时需要 sudo。脚本只用于新装，已有目录的实例按[升级与回退](./upgrade)处理。数据目录使用 `0700`，初始密码文件使用 `0600`，容器 UID/GID 为 `10001:10001`。使用 rootless Docker 或用户命名空间映射时，按[权限说明](./troubleshooting#容器无法读取配置)准备目录。

Compose 以非 root 用户运行，容器根文件系统只读，移除 Linux capabilities 并禁止提权。配置、数据库、Session、备份和日志通过独立目录持久化。部署包不挂载 Docker socket，默认没有宿主更新器。

## 配置文件

| 文件 | 设置 | 默认值与用途 |
| --- | --- | --- |
| `.env` | `TG_CHRONOS_IMAGE` | 当前版本的 Docker Hub 固定索引摘要 |
| `.env` | `TG_CHRONOS_UPDATE_SOURCE` | `dockerhub`，用于查询更新 |
| `.env` | `TG_CHRONOS_PORT` | `8765`，仅在宿主机回环地址监听 |
| `.env` | `COMPOSE_PROJECT_NAME` | 初始化自动生成，每份实例独立 |
| `.env` | `TG_CHRONOS_PUBLIC_ORIGIN` | 使用公网域名时填写完整 HTTPS 来源 |
| `.env` | `TG_CHRONOS_TRUSTED_PROXIES` | 可信反向代理的 IP 或最小必要网段 |
| `config/config.env` | `ENABLED` | `false`，停用自动化派发 |
| `config/config.env` | `DRY_RUN` | `true`，保留试运行 |

同一宿主部署多份实例时，为每份实例设置不同的 `TG_CHRONOS_PORT`。改动 Compose 环境变量后用 `docker compose up -d --wait --wait-timeout 90` 应用。修改运行策略文件后，在确认工作台空闲时重启容器并核对生效值。

## 首次管理员登录

同机打开 `http://127.0.0.1:8765/`。如果应用部署在远程服务器，在自己的电脑先建立 SSH 隧道，再打开同一地址。

```sh
ssh -N -L 8765:127.0.0.1:8765 user@server
```

初始用户名为 `admin`。在服务器受保护的终端用 `sudo cat config/webui-password` 查看生成的独立密码。使用 root 的终端可直接读取。登录后可在「系统设置 → 设备与安全」配置 [TOTP、通行密钥和设备管理](/wiki/security)。

## 申请 Telegram API 并接入账号

1. 登录 [Telegram API development tools](https://my.telegram.org/apps)，按提示取得 API ID 和 API Hash。
2. 在工作台「API 管理」新增 API，再到「Telegram 账号管理」绑定到默认账号，或创建一个账号并绑定。
3. 在已登录的 Telegram 客户端打开「设置 → 设备 → 连接桌面设备」扫描工作台上的二维码，也可按提示用手机号登录。开启 Telegram 两步验证时还需输入 Telegram 的两步验证密码。
4. 确认状态在线后，先打开「会话」查看连接，或按[首次使用](/wiki/first-use)试算一条规则。

域名访问参见 [HTTPS 与 WebSocket](./https)。迁移或更新前先[备份](./backup)。
