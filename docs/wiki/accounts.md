# Telegram API 与多账号

## 申请和绑定 API

前往 [Telegram API development tools](https://my.telegram.org/apps)，使用自己的 Telegram 账号登录并按提示申请 API ID 和 API Hash。只在自己的工作台「API 管理」录入。进入「Telegram 账号管理」，为要接入的账号选择 API，按提示授权。

扫码时，在已登录的手机 Telegram 打开「设置 → 设备 → 连接桌面设备」。也可用手机号登录，按工作台提示查收验证码。若 Telegram 要求两步验证密码，使用你在 Telegram 自己设置的密码。

## Telegram 出站代理 {#telegram-proxy}

Telegram 出站代理自 v0.9.5-alpha.18 起可用。

在「系统设置 → 网络代理」可选择「继承部署配置」「直连」或「自定义代理」。显式选择直连或自定义时，会覆盖[部署预设](/deploy/configuration#telegram-proxy)。自定义代理支持 SOCKS5 和 HTTP CONNECT，认证信息在实例内加密保存。

保存的变更在重启后生效。核对界面中的已生效与待生效配置，在维护窗口等待在途任务和登录操作结束，保留一致备份后重启实例。代理故障时，Telegram 连接保持停止，并保留代理策略，直至代理恢复。

连接测试只对固定 Telegram 地址建立 TCP 或代理隧道，最多等待五秒，每 30 秒最多测试一次。测试不会发送 Telegram RPC，也不会检验账号登录或消息收发。

## 切换和管理账号

顶部账号切换器决定当前会话视图和新建规则使用的账号。已有定时任务、监听和工作流仍由绑定的账号运行。关闭浏览器或切换页面后，后台会继续处理启用的规则。

每个账号保留独立 Session。转移实例前关闭原实例，妥善保护随账号持久化的 Session 与 API 密钥。需要核对失效或异常登录时，可在 Telegram 官方客户端的设备列表中查看并撤销授权。

## 连接状态与重新登录 {#connection-status}

Beta.4 将暂时中断、正在重连、等待连接和明确需要重新登录分别提示。先看顶部所选账号，再到「Telegram 账号管理」查看具体原因；不要仅因延迟退出账号、删除账号或反复申请验证码。步骤见[使用指南](./user-guide#connection)。Beta.3 的旧提示和验证码排障仍见[旧版说明](./help#connection)。
