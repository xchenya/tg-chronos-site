# 常见部署问题

## 镜像拉取失败

确认宿主能访问 Docker Hub 的认证与镜像端点。核对 `compose.yaml` 中的镜像标签或 `.env` 中的固定摘要，以及 Linux 架构。出现镜像不存在、限流或下载超时时，确认[发行记录](/releases)中的标签与摘要，稍后重试或使用你信任的网络代理。已经拉取的固定镜像可用 `docker image inspect` 核对。

## 容器无法读取配置

1. `bind source path does not exist` 表示宿主绑定源缺失。用 `docker compose config` 在本机核对解析后的源路径，确认面板、Docker 主机和项目目录一致。配置校验成功不代表目录已经创建。新项目根据[仅 YAML](./manual#prepare)或[完整 ZIP](./#zip)分别准备。原有项目先查挂载和备份，避免在错误目录创建空数据。
2. `Permission denied` 时，用 `docker compose ps -a` 和 `docker compose logs --tail 100 chronos` 核对报错路径。用 `sudo ls -ldn` 加上实际目录逐项检查属主和父目录访问权限。普通 Linux 的容器用户为 `10001:10001`，业务目录应为 `0700`，凭据为 `0600`。不要递归改整个项目、开放 `777` 或改用特权容器。
3. `docker info` 的 `Security Options` 含 `rootless` 或 `userns` 时，由管理员按当前守护进程的 UID、GID 映射分别换算容器 ID 10001，核实宿主路径可遍历，再授权并在隔离目录确认可读写。参见 Docker 官方的 [Rootless 模式](https://docs.docker.com/engine/security/rootless/)和[用户命名空间映射](https://docs.docker.com/engine/security/userns-remap/)。不能确认映射时先停止操作。

## 端口占用

在手动 Compose 的 `ports` 或 ZIP 的 `.env` 中选一个未占用的宿主端口，重新应用 Compose，同时更新 SSH 转发目标、反代上游和健康检查命令中的宿主端口。

## 登录或 HTTPS 异常

检查证书域名、地址协议、`TG_CHRONOS_PUBLIC_ORIGIN` 和实际代理地址。故障出现于配置 HTTPS 后时，参见 [HTTPS 与 WebSocket](./https)；首次登录失败时回到[初始凭据](./#登录与接入-telegram)检查。

## Invalid host header {#invalid-host-header}

用服务器 IP 打开页面收到 `400 Invalid host header`，表示请求到达了 WebUI，但浏览器发送的 Host 不在应用的允许列表内。开放 Docker 端口不会改变这项校验。

1. 在宿主机执行 `docker compose ps` 和 `curl -fsS http://127.0.0.1:8765/healthz`，确认容器和回环端口正常。改过宿主端口时，用实际端口。
2. 未配置公开 HTTPS 来源时，保持回环绑定，使用 [SSH 隧道](./https#ssh-tunnel)。有域名或已配置公开来源时，从匹配证书和 `TG_CHRONOS_PUBLIC_ORIGIN` 的 [HTTPS 入口](./https#public-origin)访问。
3. HTTPS 页面能打开但登录或实时会话异常时，核对完整来源、登录 Cookie 与反代转发的 Host、Proto、Upgrade、Connection。用访问者的浏览器确认登录和 WebSocket 握手 `101 Switching Protocols`。保留原有 Host、Cookie 和同源校验。

## 如何反馈

查看 [Wiki 常见问题](/wiki/faq)，或通过[公开反馈入口](/feedback)提供已脱敏的版本、环境与错误信息。
