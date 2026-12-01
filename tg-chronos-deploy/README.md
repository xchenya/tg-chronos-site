# TG Chronos @VERSION@ 部署包

在 Linux AMD64 或 ARM64 上准备 Docker Engine、Docker Compose v2、OpenSSL、curl 和解压工具。镜像由 Docker Hub 匿名分发。每位管理员使用独立实例、持久化目录和凭据。

将 ZIP 解压到只有管理员可访问的空目录。进入 `tg-chronos-deploy` 后执行：

```sh
sh init.sh
docker compose pull
docker compose up -d --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8765/healthz
```

初始化脚本生成独立管理员密码，并将容器使用的目录交给 UID/GID `10001:10001`。普通用户运行脚本需要 sudo。若使用 rootless Docker 或用户命名空间映射，请按宿主映射为容器 UID/GID 10001 手工创建并授权目录。

初始化生成独立 Compose 项目名。同一宿主部署多份实例时，请在启动前用 `.env` 中的 `TG_CHRONOS_PORT` 分配不同的回环端口。

同机打开 `http://127.0.0.1:8765/`。远程服务器先在自己的电脑运行：

```sh
ssh -N -L 8765:127.0.0.1:8765 user@server
```

用户名为 `admin`，在服务器受保护终端用 `sudo cat config/webui-password` 查看初始密码。默认停用自动化执行并开启试运行。登录后可在「设备与安全」配置两步验证或通行密钥。

在 [Telegram API development tools](https://my.telegram.org/apps) 申请自己的 API ID 和 API Hash，在工作台「API 管理」中添加，再到「Telegram 账号管理」绑定并扫码或按提示登录。

默认只发布到宿主回环地址。对外 HTTPS 与 WebSocket、备份、升级和镜像摘要见[部署指南](https://xchenya.github.io/tg-chronos-site/deploy/)。此安装包通过回环访问，自动更新器和外部 Webhook 默认不启用。
