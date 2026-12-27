#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"

for path in .env data logs; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        printf '已有初始化文件或数据：%s。请保留当前目录，在新解压的目录初始化。\n' "$path" >&2
        exit 1
    fi
done

[ -d config ] && [ ! -L config ] || {
    printf '%s\n' '缺少配置目录，或配置目录是符号链接。' >&2
    exit 1
}
for path in compose.yaml .env.example config/config.env.example; do
    [ -f "$path" ] && [ -s "$path" ] && [ ! -L "$path" ] || {
        printf '部署模板缺失或异常：%s。请使用完整的新解压目录。\n' "$path" >&2
        exit 1
    }
done
for path in config/* config/.[!.]* config/..?*; do
    [ "$path" = config/config.env.example ] && continue
    if [ -e "$path" ] || [ -L "$path" ]; then
        printf '已有配置或数据：%s。请勿重复初始化。\n' "$path" >&2
        exit 1
    fi
done

command -v openssl >/dev/null
if [ "$(id -u)" -ne 0 ]; then
    sudo -v
fi

as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    else
        sudo "$@"
    fi
}

set -C
mkdir data
mkdir data/sessions data/database data/backups data/runtime logs
cat .env.example > .env
project_suffix=$(openssl rand -hex 6)
printf '\nCOMPOSE_PROJECT_NAME=chronos-%s\n' "$project_suffix" >> .env
cat config/config.env.example > config/config.env
openssl rand -hex 24 > config/webui-password
chmod 700 config data data/sessions data/database data/backups data/runtime logs
chmod 600 config/config.env config/webui-password
as_root chown 10001:10001 config/config.env config/webui-password config \
    data/sessions data/database data/backups data/runtime data logs
printf '%s\n' '初始化完成。执行 docker compose pull，然后运行 docker compose up -d --wait --wait-timeout 90。'
