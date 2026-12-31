#!/bin/sh
# Installs the latest angiogram release into ~/.local/bin, or into $ANGIOGRAM_BIN.
set -eu

fail() { echo "angiogram: $1" >&2; exit 1; }

main() {
  case "$(uname -s) $(uname -m)" in
    "Linux x86_64") target=linux-x86_64 ;;
    "Linux aarch64" | "Linux arm64") target=linux-arm64 ;;
    "Darwin arm64") target=macos-arm64 ;;
    *) fail "no prebuilt binary for $(uname -s) $(uname -m); build from source instead" ;;
  esac
  url=${ANGIOGRAM_URL:-https://github.com/Quiet-Robot/angiogram/releases/latest/download}
  bin=${ANGIOGRAM_BIN:-$HOME/.local/bin}
  name=angiogram-$target.tar.gz
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT

  curl -fsSL -o "$tmp/$name" "$url/$name" || fail "cannot download $url/$name"
  curl -fsSL -o "$tmp/SHA256SUMS" "$url/SHA256SUMS" || fail "cannot download the checksums"
  grep " $name\$" "$tmp/SHA256SUMS" > "$tmp/sum" || fail "no checksum for $name"
  if command -v sha256sum > /dev/null; then check="sha256sum"; else check="shasum -a 256"; fi
  (cd "$tmp" && $check -c sum > /dev/null) || fail "checksum mismatch for $name"

  tar -xzf "$tmp/$name" -C "$tmp" angiogram
  mkdir -p "$bin"
  install -m 755 "$tmp/angiogram" "$bin/angiogram"
  echo "Installed $bin/angiogram"
  case ":$PATH:" in
    *":$bin:"*) ;;
    *) echo "Add $bin to your PATH to run it as angiogram." ;;
  esac
  # Releases up to 0.2.0 have no intro screen and refuse the option.
  if [ -t 1 ]; then "$bin/angiogram" --intro 2> /dev/null || true; fi
}

main
