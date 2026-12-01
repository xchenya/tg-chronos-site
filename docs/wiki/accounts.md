# Telegram API 与多账号

## 申请和绑定 API

前往 [Telegram API development tools](https://my.telegram.org/apps)，使用自己的 Telegram 账号登录并按提示申请 API ID 和 API Hash。只在自己的工作台「API 管理」录入。进入「Telegram 账号管理」，为要接入的账号选择 API，按提示授权。

扫码时，在已登录的手机 Telegram 打开「设置 → 设备 → 连接桌面设备」。也可用手机号登录，按工作台提示查收验证码。若 Telegram 要求两步验证密码，使用你在 Telegram 自己设置的密码。

## 切换和管理账号

顶部账号切换器决定当前会话视图和新建规则使用的账号。已有定时任务、监听和工作流仍由绑定的账号运行。关闭浏览器或切换页面后，后台会继续处理启用的规则。

每个账号保留独立 Session。转移实例前关闭原实例，妥善保护随账号持久化的 Session 与 API 密钥。需要核对失效或异常登录时，可在 Telegram 官方客户端的设备列表中查看并撤销授权。
