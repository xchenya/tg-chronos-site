#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"

for path in .env config/config.env config/webui-password data data/runtime logs; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        printf '已有初始化文件或数据：%s。请保留当前目录，在新解压的目录初始化。\n' "$path" >&2
        exit 1
    fi
done

[ -d config ] && [ ! -L config ] && [ -f .env.example ] && [ -f config/config.env.example ] || {
    printf '%s\n' '缺少部署模板，或配置目录是符号链接。' >&2
    exit 1
}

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

mkdir data
mkdir data/sessions data/database data/backups data/runtime logs
cp .env.example .env
project_suffix=$(openssl rand -hex 6)
printf '\nCOMPOSE_PROJECT_NAME=chronos-%s\n' "$project_suffix" >> .env
cp config/config.env.example config/config.env
openssl rand -hex 24 > config/webui-password
as_root chown -R 10001:10001 config data logs
as_root chmod 700 config data data/sessions data/database data/backups data/runtime logs
as_root chmod 600 config/config.env config/webui-password
printf '%s\n' '初始化完成。执行 docker compose pull，然后运行 docker compose up -d --wait --wait-timeout 90。'
