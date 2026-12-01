---
layout: home
title: 自托管的 Telegram 个人账号工作台
hero:
  name: TG Chronos
  text: 自托管的 Telegram 个人账号工作台
  tagline: 集实时会话、定时任务、群监听、自动化工作流和多账号管理于一体的轻量化 Telegram 工作台。
  image:
    src: /chronos.svg
    alt: 准点时钟标识
  actions:
    - theme: brand
      text: 开始部署
      link: /deploy/
    - theme: alt
      text: 功能文档
      link: /wiki/
    - theme: alt
      text: 发行记录
      link: /releases
features:
  - title: 定时任务
    details: 设置单次或周期任务，查看计划时间、触发偏差与执行记录。
    link: /wiki/schedules
  - title: 实时会话
    details: 浏览普通会话与机器人消息，使用 WebSocket 同步，连接异常时回退 HTTP。
    link: /wiki/conversations
  - title: 多账号管理
    details: 在同一个工作台切换多个 Telegram 个人账号，各自使用独立的登录会话和规则。
    link: /wiki/accounts
  - title: 自动化工作流
    details: 用消息、时间或手动触发串联步骤，配置条件并先试运行。
    link: /wiki/workflows
  - title: 安全管理
    details: 支持管理员认证、通行密钥、两步验证、设备管理与加密备份。
    link: /wiki/security
  - title: 自托管部署
    details: 使用 Docker Compose 部署，提供 Linux AMD64 和 ARM64 镜像。
    link: /deploy/
---
