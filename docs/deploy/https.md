# HTTPS 与 WebSocket

## 回环、反代与直接端口访问 {#连接方式}

| 方式 | 对外可达性 |
| --- | --- |
| 回环（默认） | `127.0.0.1:8765:8765` 只接受宿主回环流量。异地访问可用 SSH 隧道。 |
| HTTPS 反代（推荐） | 客户端连 HTTPS 站点，代理把请求转发给应用。应用端口继续绑定回环，或仅通过专用 Docker 网络提供给代理。 |
| 直接发布端口 | 在手动 Compose 中将 `ports` 改为 `"8765:8765"`，或在 ZIP 的 `.env` 设置 `TG_CHRONOS_BIND=0.0.0.0`，会对外发布端口。也可绑定到指定 LAN 或 VPN 地址。仅在可信、隔离的网络中考虑此方式。 |

直接发布端口只改变网络可达性。Docker 发布端口可能绕过部分宿主防火墙规则，需在上游防火墙或 Docker 的过滤链中实际验证允许范围。[Docker 防火墙文档](https://docs.docker.com/engine/network/packet-filtering-firewalls/)

TG Chronos 默认只接受本机 Host 和已配置 HTTPS Origin 的主机名。直接访问 LAN IP 的明文 HTTP 可能被拒绝；设置公开来源后，登录 Cookie 需要 HTTPS，通行密钥也与配置的 HTTPS 来源绑定。对外登录请使用 HTTPS 反代或保留回环并使用 SSH 隧道。

## 应用设置

一键安装和 ZIP 用户在 `.env` 设置下面的变量。手动 Compose 用户将同名变量加到 `services.chronos.environment`。改完后用 `docker compose up -d --wait --wait-timeout 90` 应用。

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

## Cloudflare Access（可选） {#cloudflare-access}

公网管理后台可在 WebUI 前启用 Cloudflare Access，按具体邮箱或身份设置允许名单，并要求多因素认证。邮箱一次性 PIN 只验证邮箱，独立第二因素可用 Cloudflare Access 的 Independent MFA。通过 Access 后仍须登录 TG Chronos 管理员账户，继续保留 WebUI 的 TOTP 或通行密钥。Telegram 账号授权独立管理。[自托管应用](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) · [邮箱一次性 PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/) · [多因素认证](https://developers.cloudflare.com/cloudflare-one/access-controls/policies/mfa-requirements/)

保护管理域名下的全部路径，并限制对源站 IP 和其他反代入口的直接访问。按 Cloudflare 官方说明验证 Access JWT，或使用 Cloudflare Tunnel 的 Protect with Access。CDN 和 Docker 回环绑定本身无法阻止对公开源站 HTTPS 的直接访问。

入站 Webhook、健康探测和 Prometheus 等非浏览器调用也可能被 Access 拦截。优先使用受保护的内部访问，或在调用方支持时采用最小范围的 Service Auth 和服务令牌。保留应用原有认证，避免给整个站点或 API 设置 `Bypass Everyone`。[服务令牌](https://developers.cloudflare.com/cloudflare-one/access-controls/service-credentials/service-tokens/)

## 检查连接

从独立网络通过 HTTPS 打开站点，检查证书和管理员登录。连接 Telegram 账号后打开会话看连接状态。浏览器的网络面板可以核对 WebSocket 握手是否为 `101 Switching Protocols`。如果连接失败，自动模式会走 HTTP，可先按[常见问题](/wiki/faq#websocket-连接失败)排查。[Nginx WebSocket 代理说明](https://nginx.org/en/docs/http/websocket.html)

## 反向代理也在 Docker 容器中

为两个服务建立专用网络，例如 `docker network create chronos-proxy`。在两个 Compose 文件中声明同一个外部网络，并分别把应用服务和代理服务接入。应用保留默认网络，供其访问必要的外部服务。

在应用侧追加以下内容。代理侧也声明 `chronos-proxy` 为外部网络，并将代理服务加入该网络。

```yaml
services:
  chronos:
    networks:
      - default
      - chronos-proxy

networks:
  chronos-proxy:
    external: true
```

将代理上游改为 `http://chronos:8765`，其余 Host、转发头与 WebSocket 设置沿用上例。代理容器自己的 `127.0.0.1` 只指向代理容器。应用侧将 `TG_CHRONOS_TRUSTED_PROXIES` 设为这个网络中代理的实际 IP，若固定 IP 不便管理，可使用限制成员的最小专用网段。
