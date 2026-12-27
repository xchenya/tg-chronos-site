# TG Chronos @VERSION@ 部署包

在 Linux AMD64 或 ARM64 上准备 Docker Engine、Docker Compose v2、OpenSSL、curl 和解压工具。镜像由 Docker Hub 匿名分发。每位管理员使用独立实例、持久化目录和凭据。

在普通 Linux Docker 主机上核对配套 SHA-256，将 ZIP 解压到只有管理员可访问的空目录。进入新解压的 `tg-chronos-deploy` 目录，只运行一次 `sh init.sh`。失败时保留现场，不要继续启动或在旧目录重试。rootless 或用户命名空间映射环境请先查看[手动部署与授权](https://xchenya.github.io/tg-chronos-site/deploy/manual.html#prepare)。

初始化需要 OpenSSL 和 sudo 或 root 权限。它生成独立的管理员密码和 Compose 项目名，将容器使用的目录交给 UID/GID `10001:10001`。在受保护终端用 `docker compose config` 核对镜像、项目名、挂载和端口。同一宿主部署多份实例时，在 `.env` 中为 `TG_CHRONOS_PORT` 分配不同的空闲回环端口，并相应修改下方命令。确认没有同名项目后启动。

```sh
docker compose pull &&
docker compose up -d --wait --wait-timeout 90 &&
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:8765/healthz
```

同机打开 `http://127.0.0.1:8765/`。远程服务器先在自己的电脑运行：

```sh
ssh -N -L 8765:127.0.0.1:8765 user@server
```

用户名为 `admin`，在服务器受保护终端用 `sudo cat config/webui-password` 查看初始密码。默认停用自动化执行并开启试运行。登录后可在「设备与安全」配置两步验证或通行密钥。

在 [Telegram API development tools](https://my.telegram.org/apps) 申请自己的 API ID 和 API Hash，在工作台「API 管理」中添加，再到「Telegram 账号管理」绑定并扫码或按提示登录。

默认只发布到宿主回环地址。对外 HTTPS 与 WebSocket、备份、升级和镜像摘要见[部署指南](https://xchenya.github.io/tg-chronos-site/deploy/)。此安装包通过回环访问，自动更新器和外部 Webhook 默认不启用。
