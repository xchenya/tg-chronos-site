#!/bin/sh
set -eu
umask 077

install_dir=/opt/tg-chronos
port=8765
source=github

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --help|-h)
            printf '%s\n' '用法：sh install.sh [--dir /opt/tg-chronos] [--port 8765] [--source github|cloudflare]'
            exit 0
            ;;
        --dir|--port|--source)
            [ "$#" -ge 2 ] || fail "$1 需要一个值。"
            case "$1" in
                --dir) install_dir=$2 ;;
                --port) port=$2 ;;
                --source) source=$2 ;;
            esac
            shift 2
            ;;
        *) fail "未知参数：$1。使用 --help 查看用法。" ;;
    esac
done

case "$source" in
    github) site='https://xchenya.github.io/tg-chronos-site/' ;;
    cloudflare) site='https://tg-chronos-site.pages.dev/' ;;
    *) fail '下载站点须为 github 或 cloudflare。' ;;
esac
case "$port" in
    ''|0*|*[!0-9]*) fail '端口须为 1–65535 的整数。' ;;
esac
[ "${#port}" -le 5 ] && [ "$port" -le 65535 ] || fail '端口须为 1–65535 的整数。'
case "$install_dir" in
    /*) ;;
    *) fail '请用 --dir 指定绝对路径。' ;;
esac
[ ! -e "$install_dir" ] && [ ! -L "$install_dir" ] ||
    fail "安装目录已经存在：$install_dir。保留现有数据，请按 ${site}deploy/upgrade.html 升级，或选择新路径。"
parent=$(cd -- "$(dirname -- "$install_dir")" && pwd -P) || fail '安装目录的上级目录须已存在。'
[ -w "$parent" ] || fail '上级目录不可写。请使用有权限的账户，或通过 --dir 选择其他路径。'
install_dir="${parent%/}/$(basename -- "$install_dir")"

[ "$(uname -s)" = Linux ] || fail '一键安装支持 Linux。请在 Linux Docker 主机上运行。'
case "$(uname -m)" in
    x86_64) platform=linux/amd64 ;;
    aarch64|arm64) platform=linux/arm64 ;;
    *) fail '此 Linux 架构没有部署包镜像。' ;;
esac
case ' linux/amd64 linux/arm64 ' in
    *" $platform "*) ;;
    *) fail "此版本未发布 $platform 镜像。" ;;
esac
command -v docker >/dev/null || fail '未找到 Docker。请先按 https://docs.docker.com/engine/install/ 安装 Docker Engine 和 Compose 插件。'
docker compose version >/dev/null 2>&1 || fail '需要 Docker Compose v2 插件。请先按 Docker 官方文档安装。'
docker compose up --help | grep -q -- '--wait-timeout' || fail '需要支持 up --wait 的 Docker Compose v2。'
if [ "${DOCKER_CONTEXT:-}" ] || [ -z "${DOCKER_HOST:-}" ]; then
    endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}') || fail '无法读取 Docker context。'
else
    endpoint=$DOCKER_HOST
fi
case "$endpoint" in
    unix://*) ;;
    *) fail '请切换到此 Linux 主机的本地 Docker Unix socket。' ;;
esac
[ "$(docker info --format '{{.OSType}}')" = linux ] ||
    fail '无法连接本地 Linux Docker Engine，请检查服务和权限。'
security=$(docker info --format '{{json .SecurityOptions}}') || fail '无法读取 Docker 运行配置。'
case "$security" in
    *rootless*|*userns*) fail "检测到 rootless 或 user namespace。请按 ${site}deploy/ 手动设置映射后的权限。" ;;
esac
for tool in curl unzip sha256sum openssl ss; do
    command -v "$tool" >/dev/null || fail "缺少 $tool。Debian/Ubuntu 可安装 curl、unzip、coreutils、openssl、iproute2。"
done
if [ "$(id -u)" -ne 0 ]; then
    command -v sudo >/dev/null && sudo -v || fail '初始化目录 UID/GID 需要 sudo 或 root。'
fi
free=$(df -Pk "$parent" | awk 'NR == 2 {print $4}')
[ "${free:-0}" -ge 1048576 ] || fail '安装目录所在文件系统至少需要 1 GiB 可用空间。'
docker_root=$(docker info --format '{{.DockerRootDir}}') || fail '无法检查 Docker 存储路径。'
if [ -d "$docker_root" ] && [ -x "$docker_root" ]; then
    docker_free=$(df -Pk "$docker_root" | awk 'NR == 2 {print $4}')
    [ "${docker_free:-0}" -ge 1048576 ] || fail 'Docker 存储所在文件系统至少需要 1 GiB 可用空间。'
fi
listeners=$(ss -H -ltn "sport = :$port") || fail '无法检查宿主监听端口。'
published=$(docker ps --format '{{.Ports}}') || fail '无法检查 Docker 发布端口。'
if [ -n "$listeners" ] || printf '%s\n' "$published" | grep -qE ":${port}->"; then
    fail "端口 $port 已被占用。请通过 --port 选择空闲端口。"
fi

bundle='tg-chronos-deploy-v0.9.5-alpha.14-r2.zip'
image='docker.io/xchenya/tg-chronos@sha256:30a184ec4f64fbebf5f268d247f14323359d8b737ada54ec42282a93578cc9d0'
temporary=$(mktemp -d) || fail '无法创建临时下载目录。'
trap 'rm -r -- "$temporary"' EXIT
trap 'exit 1' HUP INT TERM
curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 10 --max-time 120 --retry 2 -o "$temporary/$bundle" "${site}deploy/$bundle" ||
    fail 'ZIP 下载失败。请检查网络，或用 --source 切换站点。'
(cd "$temporary" && printf '%s  %s\n' '4e5ccca57e2a17c28651bd58cceb6b8bcc735ac68c7e4b3cfd75800f8a6145a3' "$bundle" | sha256sum -c -) || fail 'ZIP SHA-256 校验失败，安装已停止。'
unzip -q "$temporary/$bundle" -d "$temporary" || fail '部署 ZIP 无法解压。'
grep -Fxq "TG_CHRONOS_IMAGE=$image" "$temporary/tg-chronos-deploy/.env.example" ||
    fail 'ZIP 的固定镜像与此安装器不匹配。'

mkdir -m 700 -- "$install_dir" || fail '无法创建新安装目录，原有文件未被覆盖。'
printf '安装目录 %s\n' "$install_dir"
if ! cp -R "$temporary/tg-chronos-deploy/." "$install_dir"; then
    fail "无法写入部署文件。已保留 $install_dir 供检查。"
fi
cd -- "$install_dir"
sed -i "s/^TG_CHRONOS_PORT=.*/TG_CHRONOS_PORT=$port/" .env.example
sh ./init.sh || fail '初始化失败。已保留目录供检查。'
project=$(sed -n 's/^COMPOSE_PROJECT_NAME=//p' .env)
[ -n "$project" ] || fail '初始化未生成独立 Compose 项目名。'
existing=$(docker ps -a --filter "label=com.docker.compose.project=$project" -q) ||
    fail '无法检查现有 Compose 项目。'
[ -z "$existing" ] || fail '同名 Compose 项目已存在。请检查保存的目录。'

unset TG_CHRONOS_IMAGE TG_CHRONOS_BIND TG_CHRONOS_PORT TG_CHRONOS_UPDATE_SOURCE \
    TG_CHRONOS_PUBLIC_ORIGIN TG_CHRONOS_TRUSTED_PROXIES
compose() {
    docker compose --project-directory "$install_dir" --env-file .env -f compose.yaml -p "$project" "$@"
}

compose pull || fail '固定镜像拉取失败。已保留安装目录；检查网络后可在目录内手动执行 docker compose pull。'
compose up -d --wait --wait-timeout 90 ||
    fail '服务未达到健康状态。请在安装目录执行 docker compose ps 和 docker compose logs --tail 100 chronos。'
curl --noproxy '*' -fsS --max-time 10 "http://127.0.0.1:$port/healthz" ||
    fail '宿主回环健康检查失败。请在安装目录检查 docker compose ps 和日志。'

printf '\n访问 http://127.0.0.1:%s/，账号 admin。\n' "$port"
printf '远程服务器可在本机执行 ssh -N -L %s:127.0.0.1:%s user@server。\n' "$port" "$port"
printf '%s\n' '在安装目录执行以下命令查看状态、日志和初始密码。请仅在受保护终端查看密码。'
printf '  %s\n' 'docker compose ps' 'docker compose logs --tail 100 chronos' 'sudo cat config/webui-password'
compose ps
