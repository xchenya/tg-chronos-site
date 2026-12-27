---
pageClass: deployment-guide
---

<style src="./anchors.css"></style>

# 备份与恢复

迁移、升级和回退都需要**完整停机快照和配套的固定镜像**。先记录「关于与更新」中的实际运行版本、应用载荷状态、项目名、端口及挂载。使用滚动标签时，不能用事后再次拉取的镜像代替原镜像。

## 停机备份

以下步骤适用于官网的普通 Linux 本地绑定模板。用原部署用户进入实际项目目录。一键安装的目录若为 root 所有，先用 `sudo -i` 再进入，例如 `cd /opt/tg-chronos`，以 root 操作时可省略下文的 `sudo`。rootless 或用户命名空间环境请管理员按原映射操作，不能切换到另一台守护进程。

关闭入口，暂停真实派发，等在途任务结束。核对下面输出的镜像 ID、仓库摘要和挂载，将匹配的 `仓库@sha256:…` 与快照编号一起保管。若有额外挂载、命名卷、外部环境文件、面板注入的参数或 Compose 覆盖文件，先补齐它们的备份和恢复方案，再继续。

```sh
(
  set -eu
  cid=$(docker compose ps -aq chronos)
  [ -n "$cid" ] || { echo '未找到原容器，请核对项目名和目录' >&2; exit 1; }
  docker inspect --format '{{.Config.Image}} {{.Image}} {{json .Mounts}}' "$cid"
  image=$(docker inspect --format '{{.Image}}' "$cid")
  docker image inspect --format '{{json .RepoDigests}}' "$image"
)
```

## 项目目录备份与恢复 {#项目目录备份与恢复}

| 部署方式 | 必须保存的内容 |
| --- | --- |
| 仅复制 YAML | `compose.yaml`、`config`、`data`、`logs`。默认没有 `.env`，存在时一并保存 |
| 一键安装或 ZIP | 同上，另须有 `.env`、`config/config.env` 以及数据库、Session 和备份目录 |
| 使用运行目录的版本 | 连同整个 `data` 保存 `data/runtime`。旧包未配置此绑定时，按其原布局恢复 |

若有应用内加密备份，另记每份备份的创建时间、应用版本和验证状态，随快照清单保管。

确认上一步匹配后，在同一项目目录执行。上级目录要受信任且有足够空间。脚本在独立目录中写入归档与校验文件，连同密钥、管理员认证资料、Telegram Session、数据库和当时存在的 SQLite WAL / SHM 一并保存。不要把失败命令留下的半成品当作快照。

```sh
(
  set -eu
  if [ "$(id -u)" -ne 0 ]; then sudo -v; fi
  docker compose stop
  running=$(docker compose ps -q)
  [ -z "$running" ] || { echo '项目仍在运行' >&2; exit 1; }
  sudo sh -eu <<'SH'
umask 077
fail() { echo "停止备份，检查路径：$1" >&2; exit 1; }
file() { [ -f "$1" ] && [ -s "$1" ] && [ ! -L "$1" ] || fail "$1"; }
directory() { [ -d "$1" ] && [ ! -L "$1" ] || fail "$1"; }
file compose.yaml
for path in config data logs; do directory "$path"; done
set -- compose.yaml config data logs
if grep -q 'TG_CHRONOS_IMAGE' compose.yaml || [ -e init.sh ]; then
  file .env
  file config/config.env
  for path in data/database data/sessions data/backups; do directory "$path"; done
fi
if [ -e .env ] || [ -L .env ]; then
  [ -f .env ] && [ ! -L .env ] || fail .env
  set -- "$@" .env
fi
if grep -q 'TG_CHRONOS_RUNTIME_DIR' compose.yaml; then directory data/runtime; fi
link=$(find config data logs -type l -print -quit)
[ -z "$link" ] || fail "$link"
snapshot=$(mktemp -d ../tg-chronos-backup-XXXXXXXX)
tar --numeric-owner -czpf "$snapshot/project.tar.gz" "$@"
cd "$snapshot"
tar -tzf project.tar.gz >/dev/null
sha256sum project.tar.gz > project.tar.gz.sha256
sha256sum -c project.tar.gz.sha256
pwd -P
SH
)
```

记录最后输出的目录，尽快将快照和配套镜像信息保存到加密介质，另存校验值。错误时保持停机，查明缺失项或读取失败的原因，勿创建空文件凑齐清单。仅做备份时，核验和回读通过后，在**原项目**执行 `docker compose start` 恢复已有容器，检查健康再开放入口。继续升级时保持停机。

## 宿主机目录恢复 {#恢复}

1. 先停止候选实例，另存当前状态。如有新增有效写入或结果不明，保留现场交由维护人员核对，不能用旧快照覆盖。只解包自己创建且已与独立校验值核对的归档。
2. 普通 Linux 由管理员在受保护终端用 `sudo -i`，进入上面输出的备份目录或它的受信任副本。运行以下命令，在同级**新空目录**恢复并保留数字属主和权限。不要重跑安装器或 `init.sh`。

```sh
(
  set -eu
  umask 077
  sha256sum -c project.tar.gz.sha256
  target=$(mktemp -d ../chronos-restore-XXXXXXXX)
  tar --numeric-owner -xzpf project.tar.gz -C "$target"
  cd "$target"
  pwd -P
  ls -ldn compose.yaml config data logs
  if [ -e .env ]; then ls -ln .env; fi
  if [ -d data/runtime ]; then ls -ldn data/runtime; fi
)
```

3. 进入输出的新目录。核对 `config`、`data`、`logs`、已配置的 `data/runtime` 及子挂载与快照一致。普通 Linux 绑定目录应为 `10001:10001`、`0700`，凭据 `0600`。`.env` 由部署用户保管。异机或映射变化时先[核对 UID/GID](./troubleshooting#容器无法读取配置)。恢复演练必须隔离外部网络、Webhook 和 Telegram，禁用派发并保留试运行。
4. 仅在恢复副本修改配置。给 `.env` 中的 `COMPOSE_PROJECT_NAME` 换一个未占用的项目名，纯 YAML 使用新目录名。检查没有旧的环境变量覆盖。将 `TG_CHRONOS_IMAGE` 或 YAML 的 `image` 固定为快照对应摘要，宿主端口改为独立空闲回环端口。用 `docker compose config` 核对项目名、镜像、端口和所有挂载均指向副本。确认无误后，在该目录按原权限启动，例如使用 `18765` 时执行以下命令。

```sh
docker compose up -d --wait --wait-timeout 90 &&
docker compose ps &&
curl --noproxy '*' -fsS --max-time 10 http://127.0.0.1:18765/healthz
```

5. 核对应用版本、运行目录、管理员登录、设置、账号、数据库、待处理任务和结果未知的操作。逐项检查计划时间、时区、启停与试运行状态，抽查历史记录。若有[应用内加密备份](#应用内加密备份)，按下文复验后再决定是否切换。接入 Telegram 前必须确保原实例保持停止，严禁同一份 Session 并行使用。

## 应用内加密备份

在「系统设置 → 备份」创建、验证或下载加密备份，按需设置定时保留。首次成功备份生成的 `config/backup-encryption.key` 需与应用备份分开离线保存。丢失密钥就无法解密。

应用备份覆盖账号、Session 和支持的配置及业务数据库。日志、缓存和部分独立数据库需要通过完整的部署快照保护。WebUI 会话及可信设备凭据也不属于应用加密备份的迁移范围。

**目录恢复后还要复验。** 即使 `project.tar.gz` 校验通过，恢复副本中的加密备份仍可能显示「待验证」。在隔离副本的「系统设置 → 备份」找到对应记录，点「验证」并按提示重新认证，确认「完整性和试恢复通过」。Alpha.21 复验后，应用版本一栏仍可能显示「—」，请以备份时单独记录的版本为准。若复验失败，保留原件，核对配套密钥和快照，暂停切换。

若只有应用内加密备份和配套密钥，先在同版本的隔离环境验证可恢复范围。未纳入的文件需要从部署快照或其他独立副本找回。
