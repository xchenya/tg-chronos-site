# 备份与恢复

## 停机备份

完整的部署快照用于实例迁移和版本回退。记录当前固定镜像摘要，在维护窗口暂停入口和自动化、等在途业务结束，再停止容器。命名卷部署请按[命名卷备份与恢复](#命名卷备份与恢复)操作。一键安装和 ZIP 部署归档以下宿主机配置和目录。

```sh
docker compose stop
umask 077
sudo tar -czpf "../tg-chronos-backup-$(date -u +%Y%m%dT%H%M%SZ).tar.gz" \
  .env compose.yaml config data logs
```

仅备份时，归档完成后用 `docker compose up -d --wait --wait-timeout 90` 恢复服务。

在受保护的目录中创建归档，尽快转存至加密备份介质并核验完整性。该归档包含管理员认证资料、API 凭据相关密钥、Telegram Session 和数据库。独立保存一份经验证的回退快照及对应镜像摘要。

## 命名卷备份与恢复 {#命名卷备份与恢复}

在手动 Compose 项目目录中停止容器，并导出其三个命名卷。随备份另存当前 `compose.yaml` 与镜像摘要。

```sh
docker compose stop
umask 077
docker compose run --rm --no-deps -T chronos tar -czf - -C / \
  config data/sessions data/database data/backups logs \
  > "../tg-chronos-volumes-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"
```

恢复时使用同版本镜像、独立的新项目名和空闲端口。在首次启动应用前，将自己核验过的备份还原到新项目的空卷。

```sh
docker compose run --rm --no-deps -T chronos \
  tar -xzf - --no-same-owner --no-overwrite-dir -C / < /path/to/tg-chronos-volumes.tar.gz
```

启动后核对健康、管理员登录和数据。迁移时需先让原实例停止使用同一份 Telegram Session。

## 应用内加密备份

在「系统设置 → 备份」创建、验证或下载加密备份，按需设置定时保留。首次成功备份生成的 `config/backup-encryption.key` 需与归档分开离线保存。丢失密钥就无法解密。

应用备份覆盖账号、Session 和支持的配置及业务数据库。日志、缓存和部分独立数据库需要通过完整的部署快照保护。WebUI 会话及可信设备凭据也不属于应用加密备份的迁移范围。

## 宿主机目录恢复 {#恢复}

1. 在隔离位置验证归档，记录匹配的版本，保留故障实例的现状快照。
2. 停止目标容器。将完整快照还原至独立空目录，保留数字 UID/GID、目录结构和权限，检查 `.env` 的固定镜像是否与快照匹配。隔离验证时使用另一个 `COMPOSE_PROJECT_NAME` 和空闲端口，避免操作原容器。
3. 禁用真实派发并保留试运行。在与原实例隔离的情况下启动，先检查健康、管理员权限、设置和数据库。需要接入 Telegram 前，先确保旧实例已停止，避免同一份 Session 并行使用。
4. 确认原版本能够读取数据，核对待处理任务与结果未知的操作，再恢复入口和必要的运行策略。

若只持有应用内加密备份，先在同版本的「系统设置 → 备份」使用试恢复验证，并从对应部署快照补齐未纳入备份的文件。
