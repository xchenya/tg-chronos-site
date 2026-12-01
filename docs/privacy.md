# 隐私政策

**生效日期**　2026 年 12 月 1 日\
**最后更新**　2026 年 12 月 1 日

本页说明访问 TG Chronos 公开网站，以及使用自行部署的 TG Chronos 实例时，相关数据如何处理。

## 公开网站与反馈

官网提供产品介绍、文档和部署下载。主题偏好可保存在浏览器中，站内搜索在浏览器运行，关键词可保存在当前浏览会话。官网页面当前未接入由项目配置的第三方访问统计脚本。GitHub Pages 和 Cloudflare Pages 在托管及网络防护过程中可能处理 IP 地址、请求时间、访问路径等信息。相关处理参见 [GitHub 隐私声明](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)和 [Cloudflare 隐私政策](https://www.cloudflare.com/privacypolicy/)。

项目通过 GitHub Issues 接收[公开反馈](/feedback)。提交的内容及对应 GitHub 账号可能公开展示。请勿提交 Session、手机号、验证码、API Hash、密码、认证 Cookie、私人聊天、完整数据库或备份。

安全漏洞可通过[反馈页的私密报告入口](/feedback#安全漏洞报告)提交。GitHub 处理报告和提交账号信息，获授权的维护者可查看报告。

## 自托管实例处理的数据

配置、数据库、Session、日志和备份存放在实例管理员配置的宿主机目录或持久化卷中。浏览器保存登录所需的 Cookie，以及账号选择、界面偏好和部分规则草稿。公开官网与自托管实例分别运行，官网不代管实例的账号、消息或数据库。

| 数据 | 用途与处理 |
| --- | --- |
| 管理员认证与审计 | 处理管理员用户名、密码校验记录、登录与可信设备状态、可选两步验证或通行密钥。安全审计可能记录登录来源、时间和结果。 |
| Telegram 授权 | 登录时处理授权所需的手机号、验证码或扫码信息，以及 Telegram 要求的两步验证信息。实例保留账号资料、API 配置和 Telegram Session，以管理已接入的账号。 |
| 消息、媒体与自动化 | 实例按使用功能读取会话和消息，处理规则、任务和执行记录。按配置，聊天或图片可能缓存，部分媒体可在进程内暂存，监听命中或消息保护可能保存原文、快照和相关元数据。 |
| 运行与备份 | 实例记录运行状态、错误、规则执行或投递结果供排查。管理员可生成应用内加密备份，宿主机还可另行保留部署快照。 |

管理员密码使用 Argon2id 校验。部署生成的初始密码文件可能以明文保存在持久化目录，应由实例管理员单独保护。Telegram API Hash 和通知连接凭据在实例内加密保存。数据库、Session、缓存、日志和宿主机备份的保护程度取决于部署配置和访问权限。Telegram Session 与规则按账号分别保存，实例管理员可访问其管理范围内的数据。

## 与第三方通信

接入 Telegram 及收发消息时，实例会与 Telegram 通信。启用钉钉、Bark 或自定义 Webhook 通知后，实例会把配置允许的数据发送到所选渠道，例如事件摘要或经明确配置允许发送的原文。启用入站 Webhook 时，实例会接收调用方提交的请求数据。

检查更新或拉取镜像时，实例或 Docker 会访问配置的镜像仓库，例如 Docker Hub 或 GitHub Container Registry。第三方按各自的条款和政策处理收到的信息。[Telegram 隐私政策](https://telegram.org/privacy) · [Docker 隐私政策](https://www.docker.com/legal/privacy/) · [GitHub 隐私声明](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)

## 可选的访问保护与反向代理

实例管理员可在 TG Chronos 管理员登录前启用 Cloudflare Access，并选择第三方身份提供商。按启用的认证方式，Cloudflare 和身份提供商可能处理邮箱、身份标识、群组属性、来源 IP、登录时间及结果，用于身份验证、访问控制和审计。该访问层、TG Chronos 管理员登录和 Telegram 账号授权各自验证。[Cloudflare Access 审计日志](https://developers.cloudflare.com/cloudflare-one/insights/logs/dashboard-logs/access-authentication-logs/)

反向代理会转发实例请求，并可能按配置记录来源 IP、访问路径、时间和响应状态。由代理终止 HTTPS 时，代理会解密请求，因而可接触请求头及请求正文。实例管理员负责选择代理和认证服务，并设定日志内容、访问权限及保留期限。[HTTPS 反向代理](/deploy/https)

## 保留、删除与联系

实例管理员可按功能设置查看和清理记录、导出支持的数据，并管理缓存和备份。保留范围取决于数据类别、清理周期和备份策略。卸载实例时，持久化数据和另存的备份需要分别处理。删除实例内的记录不会同步删除 Telegram、通知服务或历史备份中的副本。[存储与备份](/wiki/storage) · [凭据保护](/wiki/credentials)

项目维护者通过公开网站提供文档和项目反馈入口。各自托管实例的访问权限、数据保留和处理请求由该实例管理员负责。项目公开渠道用于提交脱敏的一般反馈。
