# 配置与镜像摘要

[手动 Compose](./manual#参数说明)直接编辑 `compose.yaml`，使用 Docker 命名卷。一键安装与部署 ZIP 使用下面的 `.env` 与宿主机目录。

| 文件 | 设置 | 默认值与用途 |
| --- | --- | --- |
| `.env` | `TG_CHRONOS_IMAGE` | 已验证的固定镜像摘要 |
| `.env` | `TG_CHRONOS_UPDATE_SOURCE` | `dockerhub`，用于查询更新 |
| `.env` | `TG_CHRONOS_BIND` / `TG_CHRONOS_PORT` | `127.0.0.1` / `8765`，仅宿主回环可达 |
| `.env` | `TG_CHRONOS_PUBLIC_ORIGIN` | 使用域名时填写匹配证书和浏览器地址的完整 HTTPS 来源 |
| `.env` | `TG_CHRONOS_TRUSTED_PROXIES` | 应用实际看到的可信代理 IP 或最小必要网段 |
| `.env` | `COMPOSE_PROJECT_NAME` | 初始化生成的独立 Compose 项目名 |
| `config/config.env` | `ENABLED` / `DRY_RUN` | `false` / `true`，停用自动化派发并开启试运行 |

改动 `.env` 后，运行 `docker compose up -d --wait --wait-timeout 90` 使配置生效。修改运行策略文件后，在工作台空闲时重启容器并核对生效值。

## 固定镜像

短标签便于阅读和安装。固定摘要指定具体的多架构镜像索引，适合新装复现、升级和回退。当前安装包使用：

<!--@include: ../.vitepress/generated/image.md-->

ZIP 的 SHA-256 校验的是下载文件，镜像 digest 校验的是 Docker Hub 上的镜像索引。历史版本的完整摘要见[发行记录](/releases)。

## 目录与权限

配置、数据库、Session、备份和日志持久化在命名卷或独立的宿主机目录。业务目录权限为 `0700`，凭据为 `0600`。容器以 UID/GID `10001:10001` 运行，根文件系统只读、移除 capabilities 并禁止提权。无需 Docker socket 或自动更新器。

一键安装需要普通 Linux Docker 的 UID 映射。使用 rootless Docker 或 user namespace 时，请[按映射设置权限](./troubleshooting#容器无法读取配置)后再手动启动。
