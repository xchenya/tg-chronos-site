# TG Chronos v0.9.5-alpha.13 新装包

需要 Linux AMD64 或 ARM64、Docker Engine 和 Docker Compose v2。镜像可匿名拉取。每位使用者单独部署一份实例，配置、Session、SQLite、备份和日志均保存在此目录。解压后进入 `tg-chronos-deploy`，仅在全新目录执行下列初始化。

```sh
umask 077
cp .env.example .env
cp config/config.env.example config/config.env
mkdir -p data/sessions data/database data/backups logs
openssl rand -hex 24 > config/webui-password
sudo chown -R 10001:10001 config data logs
sudo chmod 700 config data data/sessions data/database data/backups logs
sudo chmod 600 config/config.env config/webui-password
docker compose pull
docker compose up -d --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8765/healthz
```

若 Docker 使用 rootless 或 user namespace remap，按该主机的 UID 映射赋予容器 UID/GID 10001 相同读写权限。不要改成全员可读写。

同机访问 `http://127.0.0.1:8765/`。远程服务器先建立 SSH 隧道，在自己的电脑打开同一地址。

```sh
ssh -N -L 8765:127.0.0.1:8765 user@server
```

初始管理员为 `admin`。仅自己在宿主终端用 `sudo cat config/webui-password` 查看生成的独立密码。建议在系统设置中设置通行密钥或 TOTP。默认禁止业务派发并启用试运行。

访问 [Telegram API development tools](https://my.telegram.org/apps) 申请自己的 API ID 和 API Hash。在「API 管理」录入后，在「账号管理」绑定并扫码或按提示登录。每份 Session 只用于这一实例。

公网 HTTPS、WSS、备份、手动升级及回退见 [部署指南](https://xchenya.github.io/tg-chronos-site/deploy/)。这份包默认不安装宿主更新器或 Watchtower。保持回环绑定，避免直接把应用端口暴露到互联网。
