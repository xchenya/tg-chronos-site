#!/bin/sh
set -eu
umask 077

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

source='@SOURCE@'
select_source() {
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --help|-h)
                printf '%s\n' '用法：sh install.sh [--dir /opt/tg-chronos] [--port 8765] [--source github|cloudflare]'
                exit 0
                ;;
            --source|--dir|--port)
                [ "$#" -ge 2 ] || fail "$1 需要一个值。"
                if [ "$1" = --source ]; then
                    source=$2
                fi
                shift 2
                ;;
            *) fail "未知参数：$1。使用 --help 查看用法。" ;;
        esac
    done
}
select_source "$@"

case "$source" in
    github) site='@GITHUB@' ;;
    cloudflare) site='@CLOUDFLARE@' ;;
    *) fail '下载站点须为 github 或 cloudflare。' ;;
esac
for tool in curl sha256sum; do
    command -v "$tool" >/dev/null || fail "缺少 $tool。"
done
temporary=$(mktemp -d) || fail '无法创建临时下载目录。'
trap 'rm -r -- "$temporary"' EXIT
trap 'exit 1' HUP INT TERM

download() {
    curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
        --connect-timeout 10 --max-time 120 --retry 2 --max-filesize "$3" -o "$2" "${site}deploy/$1"
}

download current-installer.sha256 "$temporary/current.sha256" 512 || fail '无法读取当前发行信息。'
IFS=' ' read -r checksum installer extra < "$temporary/current.sha256" || fail '当前发行信息格式无效。'
printf '%s\n' "$checksum" | grep -Eq '^[0-9a-f]{64}$' &&
    printf '%s\n' "$installer" | grep -Eq '^tg-chronos-install-v[0-9]+\.[0-9]+\.[0-9]+(-(alpha|beta|rc)\.[0-9]+)?(-r[1-9][0-9]*)?\.sh$' &&
    [ -z "$extra" ] &&
    printf '%s  %s\n' "$checksum" "$installer" | cmp -s - "$temporary/current.sha256" ||
    fail '当前发行信息格式无效。'

download "$installer" "$temporary/$installer" 131072 || fail '无法获取当前版本的安装器。'
(cd "$temporary" && printf '%s  %s\n' "$checksum" "$installer" | sha256sum -c -) ||
    fail '版本化安装器 SHA-256 校验失败，安装已停止。'
sh "$temporary/$installer" --source "$source" "$@"
