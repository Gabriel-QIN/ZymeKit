#!/usr/bin/env bash
set -euo pipefail

PREFIX="${FOLDDISCO_PREFIX:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env}"
RELEASE_TAG="${FOLDDISCO_VERSION:-3-3e193e3}"

if [[ "${1:-}" == "--check" ]]; then
  BIN="${FOLDDISCO_BIN:-$PREFIX/bin/folddisco}"
  if [[ -x "$BIN" ]]; then
    echo "READY: $BIN ($("$BIN" version 2>&1 || true))"
    exit 0
  elif command -v folddisco >/dev/null 2>&1; then
    echo "READY: $(command -v folddisco)"
    exit 0
  else
    echo "MISSING: folddisco binary not found at $BIN" >&2
    exit 1
  fi
fi

ARCH="$(uname -m)"
OS="$(uname -s)"
case "$OS:$ARCH" in
  Linux:x86_64)  ASSET="folddisco-linux-x86_64.tar.gz" ;;
  Linux:aarch64) ASSET="folddisco-linux-arm64.tar.gz" ;;
  Darwin:*)      ASSET="folddisco-macos-universal.tar.gz" ;;
  *) echo "Unsupported platform: $OS/$ARCH" >&2; exit 1 ;;
esac

URL="https://github.com/steineggerlab/folddisco/releases/download/${RELEASE_TAG}/${ASSET}"
TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT

mkdir -p "$PREFIX/bin"
curl -fL "$URL" -o "$TMPDIR/$ASSET"
tar -xzf "$TMPDIR/$ASSET" -C "$TMPDIR"
BIN_SRC="$(find "$TMPDIR" -name folddisco -type f | head -n 1)"
if [[ -z "$BIN_SRC" ]]; then
  echo "Failed to locate folddisco binary inside $ASSET" >&2
  exit 1
fi
cp "$BIN_SRC" "$PREFIX/bin/folddisco"
chmod +x "$PREFIX/bin/folddisco"
echo "Installed folddisco to $PREFIX/bin/folddisco"
