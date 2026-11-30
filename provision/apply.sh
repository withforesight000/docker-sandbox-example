#!/bin/sh
set -eu

sandbox=${1:?Usage: sh provision/apply.sh SANDBOX}
cd "$(dirname "$0")"

sbx exec -i -u agent "$sandbox" sh -eu -c '
    dir=${MISE_CONFIG_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/mise}/conf.d
    mkdir -p "$dir"
    cat > "$dir/sandbox-tools.toml"
    cd "$HOME"
    mise install
' < mise-tools.toml

sbx exec -i -u agent "$sandbox" python3 -c "$(cat configure-codex.py)" < config.toml
