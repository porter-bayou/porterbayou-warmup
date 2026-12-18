#!/usr/bin/env bash
set -euo pipefail
# Usage: JAVA_HOME=<jdk21> bash build.sh <Prism libraries directory> <JEI Stuff 1.21.1-1.4.0 jar>
lib=${1:?Expected Prism libraries directory}
jei=${2:?Expected JEI Stuff jar}
[[ $(shasum -a 256 "$jei" | cut -d ' ' -f 1) == 21750f80f6117f5ac8b8603dfa5e42b9a7015cd3e18def71601cf3ba276cc9a6 ]] || {
    echo 'Expected the original JEI Stuff 1.21.1-1.4.0 jar' >&2
    exit 1
}
neo=$lib/net/neoforged/neoforge/21.1.268/neoforge-21.1.268
cp="$jei:$neo-client.jar:$neo-universal.jar"
cp+=":$lib/net/minecraft/client/1.21.1-20240808.144430/client-1.21.1-20240808.144430-srg.jar"
cp+=":$lib/net/neoforged/fancymodloader/loader/4.0.45/loader-4.0.45.jar"
cp+=":$lib/net/neoforged/mergetool/2.0.0/mergetool-2.0.0-api.jar"
cp+=":$lib/org/apache/maven/maven-artifact/3.8.5/maven-artifact-3.8.5.jar"
cp+=":$lib/net/neoforged/bus/8.0.5/bus-8.0.5.jar"
root=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$root/build"
tmp=$(mktemp -d "$root/build/compile.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
src=$root/src/main
"$JAVA_HOME/bin/javac" --release 21 -proc:none -cp "$cp" -d "$tmp/classes" \
    "$src/java/com/porterbayou/warmup/Warmup.java"
# Supply the manifest as an ordinary entry so jar doesn't append its JDK vendor and version.
mkdir -p "$tmp/classes/META-INF"
printf 'Manifest-Version: 1.0\r\n\r\n' > "$tmp/classes/META-INF/MANIFEST.MF"
"$JAVA_HOME/bin/jar" --create --no-manifest --file "$tmp/warmup.jar" --date=2026-01-01T00:00:00Z \
    -C "$tmp/classes" . -C "$src/resources" .
version=$(sed -n 's/^version="\([^"]*\)"$/\1/p' "$src/resources/META-INF/neoforge.mods.toml")
mv "$tmp/warmup.jar" "$root/build/pbwarmup-${version:?missing mod version}.jar"
