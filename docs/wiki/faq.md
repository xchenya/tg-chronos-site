# 常见问题

只使用网页的用户，可先查看[使用中遇到问题](./help)，按页面提示处理验证码、连接、更新和结果未确认。下面的部署检查可交给实例管理员。

## Telegram 验证码未收到

先检查已登录 Telegram 客户端内的系统消息，再按登录页提示查看其他渠道。验证码由 Telegram 决定送达方式。避免连续请求验证码，也可以用已登录的 Telegram 手机客户端扫码。

## WebSocket 连接失败

核对代理是否转发 HTTP/1.1 Upgrade 和 Connection 头，检查证书、域名和连接超时。自动模式可以回退 HTTP，也可暂时固定 HTTP 排查。见 [HTTPS 与 WebSocket](/deploy/https)。

## 镜像拉取失败

检查宿主访问 Docker Hub、镜像摘要及架构。见[部署问题](/deploy/troubleshooting#镜像拉取失败)。

## 登录及 HTTPS 问题

核对浏览器地址、证书和公开来源配置。首次登录使用实例生成的密码。若 TOTP 丢失，使用备存的一次性恢复码。

## Invalid host header {#invalid-host-header}

开放 Docker 端口后，WebUI 仍校验浏览器的 Host。尚未配置公开 HTTPS 来源时可用 SSH 隧道；有域名时可配置 HTTPS 反代。见[排查与验证步骤](/deploy/troubleshooting#invalid-host-header)。

## 更新检查与升级限制

部署包使用 Docker Hub 查询更新。当前公开版采用[手动升级](/deploy/upgrade)。克隆或恢复旧数据前，先核对对应镜像版本和升级前快照。
