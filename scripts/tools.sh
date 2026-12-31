#!/usr/bin/env bash
# Install pinned Linux x86-64 tools into the local, ignored cache only.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -sm) == 'Linux x86_64' ]] || exit 1
mkdir -p .cache/bin
for tool in sing-box mihomo; do
  url=$(jq -er --arg k "$tool" '.[$k].url' config/versions.json)
  hash=$(jq -er --arg k "$tool" '.[$k].sha256' config/versions.json)
  archive=".cache/$tool.download"
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 180 "$url" -o "$archive"
  printf '%s  %s\n' "$hash" "$archive" | sha256sum -c -
  if [[ $tool == sing-box ]]; then
    tar -xOzf "$archive" --wildcards '*/sing-box' > .cache/sing-box.bin
  else
    gzip -dc "$archive" > .cache/mihomo.bin
  fi
  install -m 755 ".cache/$tool.bin" ".cache/bin/$tool"
  rm -- "$archive" ".cache/$tool.bin"
done
.cache/bin/sing-box version
.cache/bin/mihomo -v
