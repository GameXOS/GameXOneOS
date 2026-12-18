#!/usr/bin/env bash
# Host-side unit checks, no boot or phone assumed.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
work="$(mktemp -d)"; trap 'rm -rf -- "$work"' EXIT
if command -v javac >/dev/null; then
  compiler=(javac)
else
  compiler=(java -m jdk.compiler/com.sun.tools.javac.Main)
fi
"${compiler[@]}" -encoding UTF-8 -d "$work" "$here/src/main/java/com/gamexos/desktop/DesktopPolicy.java" "$here/src/main/java/com/gamexos/desktop/NativeDesktopPolicy.java" "$here/src/main/java/com/gamexos/desktop/InputPolicy.java" "$here/tests/DesktopPolicyTest.java"
java -cp "$work" com.gamexos.desktop.DesktopPolicyTest
bash -n "$here/build.sh"
echo "PASS: SDK-only build script syntax."
