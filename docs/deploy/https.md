# HTTPS 与 WebSocket

使用域名访问时，为域名安装受浏览器信任的 TLS 证书，并让反向代理转发到宿主回环端口。始终保留 Compose 的回环绑定。

## 应用设置

修改 `.env` 后运行 `docker compose up -d --wait --wait-timeout 90`。

```dotenv
TG_CHRONOS_PUBLIC_ORIGIN=https://chronos.example.com
# 如有需要，填写应用容器实际看到的反代源 IP。
# TG_CHRONOS_TRUSTED_PROXIES=127.0.0.1,::1
```

部署在 Docker 桥接网络时，容器看到的源地址可能是宿主的桥接网关。核对实际代理地址，只信任你控制的代理 IP 或最小必要网段。示例适用于代理也在宿主机上的情况，外部转发头由代理覆盖。

## Nginx 示例

在 Nginx 的 `http` 块配置 `map`，在该域名已配置证书的 HTTPS `server` 块加入 `location`。若已有用于 WebSocket 的同等映射，使用现有映射名。

```nginx
map $http_upgrade $chronos_connection {
    default upgrade;
    ""      close;
}
```

```nginx
location / {
    proxy_pass http://127.0.0.1:8765;
    proxy_http_version 1.1;
    proxy_set_header Host $http_host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $chronos_connection;
    proxy_read_timeout 75s;
    proxy_buffering off;
}
```

在宿主机用 `nginx -t` 验证后通过当前服务管理方式平滑重载。若前面还接入 CDN，按供应商说明配置 WebSocket，并在信任转发头前校验代理来源。

## 检查连接

从独立网络通过 HTTPS 打开站点，检查证书和管理员登录。连接 Telegram 账号后打开会话看连接状态。浏览器的网络面板可以核对 WebSocket 握手是否为 `101 Switching Protocols`。如果连接失败，自动模式会走 HTTP，可先按[常见问题](/wiki/faq#websocket-连接失败)排查。[Nginx WebSocket 代理说明](https://nginx.org/en/docs/http/websocket.html)
