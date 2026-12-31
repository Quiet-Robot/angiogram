#!/bin/sh
# Gets what check/pack.py needs on Linux, without root:  sh check/linux_tools.sh SYSTEM FOLDER
#
# SYSTEM is linux-x86_64 or linux-arm64, the one to build for. Installs Blood 0.0.26 into ~/.blood
# unless it is there. On an x86-64 machine it also fills FOLDER with an older glibc to test with, an
# emulator and, for arm64, Debian's arm64 libraries and the arm64 Blood. Everything has a fixed
# address and SHA-256. Clang 16 or newer and lld have to be installed already.
set -eu

blood_version=0.0.26
blood_repo=anomalyco/blood
debian_12=https://snapshot.debian.org/archive/debian/20261228T203752Z/pool/main
debian_glibc_234=https://snapshot.debian.org/archive/debian/20220911T211006Z/pool/main

die() { printf 'linux_tools: %s\n' "$*" >&2; exit 1; }

fetch() { # address, SHA-256, file
    curl -fsSL --proto '=https' --retry 3 -o "$3" "$1" || die "cannot download $1"
    printf '%s  %s\n' "$2" "$3" | sha256sum -c - >/dev/null || die "wrong SHA-256: $1"
}

unpack() { # address, SHA-256, folder
    fetch "$1" "$2" "$tools/package.deb"
    mkdir -p "$3"
    dpkg-deb -x "$tools/package.deb" "$3"
    rm "$tools/package.deb"
}

[ $# = 2 ] || die "usage: linux_tools.sh linux-x86_64|linux-arm64 FOLDER"
case $1 in linux-x86_64 | linux-arm64) system=$1 ;; *) die "unknown system: $1" ;; esac
mkdir -p "$2"
tools=$(cd "$2" && pwd)

PATH="$HOME/.blood/bin:$PATH"
for name in curl git python3 sha256sum tar dpkg-deb clang; do
    command -v "$name" >/dev/null || die "missing $name"
done
major=$(printf '__clang_major__\n' | clang -E -P -x c - | tr -d '[:space:]')
[ "$major" -ge 16 ] || die "Clang 16 or newer is needed, this is $major"
printf 'int main(void) { return 0; }\n' | clang -fuse-ld=lld -x c - -o "$tools/try" ||
    die "clang can't link with lld; install lld and the C library's development files"
rm "$tools/try"

case $(blood --version 2>/dev/null || true) in
    "blood $blood_version "*) ;;
    *)
        fetch "https://raw.githubusercontent.com/$blood_repo/v$blood_version/tools/install/install.sh" \
            274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3 "$tools/install.sh"
        sh "$tools/install.sh" --version "$blood_version"
        ;;
esac

[ "$(uname -m)" = x86_64 ] || exit 0

unpack "$debian_12/q/qemu/qemu-user-static_7.2+dfsg-7+deb12u18+b3_amd64.deb" \
    c3e3ba2bd87f8c5b9a5da5ef21b5a3b82d7c63b89dd448d9ddaa4eabc5b6e402 "$tools/qemu"

if [ "$system" = linux-x86_64 ]; then
    unpack "$debian_glibc_234/g/glibc/libc6_2.34-8_amd64.deb" \
        1f8307c2e77bd434db8ac9f2c7ae6c9053c7702878039d91cd9af2f843c4cb3a "$tools/glibc-2.34-amd64"
    exit 0
fi

unpack "$debian_glibc_234/g/glibc/libc6_2.34-8_arm64.deb" \
    d722988534e8194341e9fa676777f933dd382cb9d7cf9e5b0551cdbd3719d5aa "$tools/glibc-2.34-arm64"
while read -r sum path; do
    unpack "$debian_12/$path" "$sum" "$tools/arm64"
done <<'LIST'
91936cbbee75771c360ed16513f6e734a25ca5517fe7c3e13dfd7835d7553186 c/cross-toolchain-base/libc6-arm64-cross_2.36-8cross1_all.deb
5e4cf6abf0e89e89c4b3006bb8b7dc47aa831df25d94df9134929b8b968cacb4 c/cross-toolchain-base/libc6-dev-arm64-cross_2.36-8cross1_all.deb
66457f015d16b7d372db6591cff38db0da928362ff2ea1fa75491e28f6904d81 c/cross-toolchain-base/linux-libc-dev-arm64-cross_6.1.4-1cross1_all.deb
ff1324e262bae2c3aad685c2ed52bd531ab0a2a337a0fe35c3b720947d55b2ba g/gcc-12-cross/libgcc-12-dev-arm64-cross_12.2.0-14cross1_all.deb
af1e686fc6a416228222e7bfb68317dd2fa2685236301ae29141fc6108a66cac g/gcc-12-cross/libgcc-s1-arm64-cross_12.2.0-14cross1_all.deb
LIST
# This linker script names files by their place after a normal install.
sed -i 's|/usr/aarch64-linux-gnu/lib/||g' "$tools/arm64/usr/aarch64-linux-gnu/lib/libc.so"

fetch "https://github.com/$blood_repo/releases/download/v$blood_version/blood-$blood_version-linux-arm64.tar.gz" \
    5dfb7513c951b806aa32caf6c2bfedefd07e509571634624f5f27062ad219870 "$tools/blood.tar.gz"
mkdir -p "$tools/blood-arm64"
tar -xzf "$tools/blood.tar.gz" -C "$tools/blood-arm64"
rm "$tools/blood.tar.gz"
