# 手动 Docker Compose

以下命令适用于 Linux 新装。把 `install_dir` 改成一个尚不存在的目录；如需改用其他端口，同时修改 `TG_CHRONOS_PORT` 和末尾健康检查地址。普通用户需要 Docker 权限和 sudo。已有实例请走[升级流程](./upgrade)。

<!--@include: ../.vitepress/generated/manual.md-->

初始化脚本与 ZIP 共用同一实现，创建持久化目录、独立项目名和随机密码，并将容器使用的目录交给 UID/GID `10001:10001`。

手动示例使用短版本标签。标签可被重新指向，要求固定镜像时，请在拉取前把 `.env` 中的值换成[完整镜像摘要](./configuration#固定镜像)。完成后按[首次管理员登录](./#登录与接入-telegram)继续。
