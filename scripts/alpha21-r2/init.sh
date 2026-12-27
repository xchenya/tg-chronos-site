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

invalid_template() {
    printf '部署模板缺失或异常：%s。请使用完整的新解压目录。\n' "$1" >&2
    exit 1
}

if [ ! -d config ] || [ -L config ] || [ ! -r config ] || [ ! -x config ] || [ ! -w config ]; then
    invalid_template config
fi
for path in compose.yaml .env.example config/config.env.example; do
    if [ ! -f "$path" ] || [ ! -s "$path" ] || [ ! -r "$path" ] || [ -L "$path" ]; then
        invalid_template "$path"
    fi
done
for path in config/* config/.[!.]* config/..?*; do
    [ "$path" = config/config.env.example ] && continue
    if [ -e "$path" ] || [ -L "$path" ]; then
        printf '已有配置或数据：%s。请勿重复初始化。\n' "$path" >&2
        exit 1
    fi
done

command -v openssl >/dev/null
check_template() {
    if [ "$1" = .env.example ]; then
        # The installer edits only the port before init. Validate it before normalizing.
        port=$(sed -n 's/^TG_CHRONOS_PORT=//p' "$1")
        case "$port" in
            ''|0*|*[!0-9]*) invalid_template "$1" ;;
        esac
        if [ "${#port}" -gt 5 ] || [ "$port" -gt 65535 ]; then
            invalid_template "$1"
        fi
        digest=$(sed 's/^TG_CHRONOS_PORT=.*/TG_CHRONOS_PORT=8765/' "$1" | openssl dgst -sha256) ||
            invalid_template "$1"
    else
        digest=$(openssl dgst -sha256 "$1") || invalid_template "$1"
    fi
    [ "${digest##* }" = "$2" ] || invalid_template "$1"
}

check_template .env.example 2d4d81e145bce2f34f681bd17cf71b25635c0c5b5e044ebbf07367808c06a600
check_template compose.yaml 196aac4d271ebcf913c16291ea17dd2294fa0e99e8618fb23e82e622ddfbde63
check_template config/config.env.example 5cccd17d3b0c6858e861dd350f0c97fbb4f35c688597062576f19248aee106e8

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
# Keep the original template's ownership and mode. Only grant the service a
# newly created directory, never recursively chown an extracted directory.
mkdir data/config
mv config/config.env.example data/config/
if ! rmdir config; then
    mv -n data/config/config.env.example config/
    rmdir data/config data
    invalid_template config
fi
mv data/config config
mkdir data/sessions data/database data/backups logs
cat .env.example > .env
project_suffix=$(openssl rand -hex 6)
printf '\nCOMPOSE_PROJECT_NAME=chronos-%s\n' "$project_suffix" >> .env
cat config/config.env.example > config/config.env
openssl rand -hex 24 > config/webui-password
chmod 700 config data data/sessions data/database data/backups logs
chmod 600 config/config.env config/webui-password
as_root chown 10001:10001 config/config.env config/webui-password config \
    data/sessions data/database data/backups data logs
printf '%s\n' '初始化完成。执行 docker compose pull，然后运行 docker compose up -d --wait --wait-timeout 90。'
