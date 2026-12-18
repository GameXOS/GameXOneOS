#!/bin/sh
# Read-only OneOS catalog adapter and opt-in, user-space package staging.
# Not a boot, installation, or OneOS root-stage operation.
set -eu
umask 077
LC_ALL=C
export LC_ALL
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
registry="$here/profiles.json"
fail() { printf '%s\n' "GameXOS PC: $*" >&2; exit 1; }
usage() {
    cat >&2 <<'USAGE'
Usage:
  adapter.sh verify-registry PATH/TO/PINNED/ONEOS/docs/devices.json
  adapter.sh check HOST-FACTS.json COPIED-STAGE-MARKER.json
  adapter.sh stage --opt-in HOST-FACTS.json COPIED-STAGE-MARKER.json LOCAL-OUTPUT-PARENT DESKTOP.apk SHA256 [DIAGNOSTICS.apk SHA256]
USAGE
    exit 2
}
need() { command -v "$1" >/dev/null 2>&1 || fail "required tool not available: $1"; }
ordinary_file() { [ -f "$1" ] && [ ! -L "$1" ] && [ -r "$1" ] || fail "required ordinary readable file is missing"; }
small_json() {
    ordinary_file "$1"
    [ "$(wc -c < "$1" | tr -d '[:space:]')" -le 1048576 ] || fail "JSON input exceeds 1 MiB"
}
need jq
ordinary_file "$registry"
check_registry() {
    small_json "$1"
    # Compare the full tuple and the ColorOS choice(s), including tested state.
    # Only actual enabled Galaxy Tab catalog entries at the declared pin.
    jq -se --slurpfile pinned "$registry" '
      length == 1 and
      (.[0].generatedFrom == "Profiles.BUILT_IN (DeviceList.kt)") and
      ((.[0].phones | map(
          select(.enabled == true and (.label | startswith("Galaxy Tab "))) |
          {id,label,model,codename,chip,choices:[.systems[] |
             select(.image == "oxygenos17-opd2514" or .image == "coloros17-findx9u-in-1105") |
             {image,set,tested}]}
      )) == $pinned[0].profiles) and
      ($pinned[0].profiles | length == 16) and
      ($pinned[0].profiles | all(.choices | length > 0 and all(.tested == false))) and
      ($pinned[0].profiles | map(.id) | length == (unique|length))
    ' "$1" >/dev/null || fail "registry drift, unsupported entry, or missing pinned source"
    printf '%s\n' 'Pinned OneOS tablet registry matches upstream catalog; no hardware tests claimed.'
}
check() {
    facts=$1
    marker=$2
    small_json "$facts"
    small_json "$marker"
    # The marker is only a copy; validate the schema and exact canonical layout.
    # This deliberately does not assert the actual OneOS live stage is verified.
    jq -se '
        length == 1 and (.[0] |
        type == "object" and (keys | sort) == ["chip","codename","model"] and
        all(.[]; type == "string" and test("^[A-Za-z0-9/_-]{1,64}$")))
    ' "$facts" >/dev/null || fail "host facts must contain only exact model, codename and chip"
    jq -se '
        length == 1 and (.[0] |
        type == "object" and (keys | sort) == ["created","image","profile","schema","set","versionCode"] and
        .schema == "oneos.stage/2" and
        ([.profile,.image,.set] | all(.[]; type == "string" and test("^[a-z0-9-]{1,100}$"))) and
        ([.created,.versionCode] | all(.[]; type == "number" and . > 0 and . <= 9007199254740991 and floor == .)))
    ' "$marker" >/dev/null || fail "stage marker is absent, malformed, or not oneos.stage/2"
    # OneOS itself checks its exact marker text; refuse duplicates/escaped spellings
    # and extra data even if a generic JSON parser silently accepted them.
    jq -r '
        "{\n  \"schema\": \"oneos.stage/2\",\n  \"versionCode\": \(.versionCode),\n  \"profile\": \"\(.profile)\",\n  \"image\": \"\(.image)\",\n  \"set\": \"\(.set)\",\n  \"created\": \(.created)\n}"
    ' "$marker" | cmp -s - "$marker" || fail "stage marker does not match OneOS canonical format"

    jq -e --slurpfile host "$facts" --slurpfile stage "$marker" '
        ($host[0]) as $h | ($stage[0]) as $s | (.upstream) as $upstream |
        [.profiles[] | select(.model == $h.model and .codename == $h.codename and .chip == $h.chip and .id == $s.profile)] as $matches |
        if ($matches | length) != 1 then error("no exact enabled upstream tablet tuple") else $matches[0] end |
        . as $p |
        [.choices[] | select(.image == $s.image and .set == $s.set)] as $choices |
        if ($choices | length) != 1 then error("image/set not in exact tablet ColorOS catalog") else $choices[0] end |
        {schema:"gamexos.pc-install-plan/1",
         profile:$p.id, model:$p.model, codename:$p.codename, chip:$p.chip,
         image:.image, packageSet:.set, upstreamCatalogTested:.tested,
         upstream:$upstream,
         verification:"experimental-catalog-match",
         physicalBootVerified:false, actualOneOSStageVerified:false,
         upstreamSafetyGatesRequired:true, stockAppsChanged:false}
    ' "$registry" || fail "unknown tablet or incompatible ColorOS stage"
}
sdk_tool() {
    if [ -n "${ANDROID_BUILD_TOOLS:-}" ]; then
        [ -x "$ANDROID_BUILD_TOOLS/$1" ] || fail "required Android SDK tool not available: $1"
        printf '%s\n' "$ANDROID_BUILD_TOOLS/$1"
    else
        command -v "$1" || fail "required Android SDK tool not available: $1"
    fi
}
verify_apk() {
    apk=$1
    expected=$2
    package=$3
    ordinary_file "$apk"
    printf '%s\n' "$expected" | grep -Eq '^[0-9a-f]{64}$' || fail "SHA-256 must be exactly 64 lowercase hex characters"
    actual=$(sha256sum < "$apk" | cut -d' ' -f1)
    [ "$actual" = "$expected" ] || fail "APK SHA-256 differs from the supplied verified release checksum"
    signer=$(sdk_tool apksigner)
    badger=$(sdk_tool aapt)
    "$signer" verify --verbose "$apk" >/dev/null || fail "APK signature verification failed"
    found=$("$badger" dump badging "$apk" | sed -n "s/^package: name='\([^']*\)'.*$/\1/p")
    [ "$found" = "$package" ] || fail "APK package identity mismatch: expected $package"
}
stage() {
    [ "$1" = '--opt-in' ] || fail "explicit --opt-in is required; no stock app is touched"
    shift
    [ "$#" -eq 5 ] || [ "$#" -eq 7 ] || usage
    # No root or live OneOS stage access. The copied marker and facts are
    # offline evidence only. Android's ordinary installer is used in the guest.
    [ "$(id -u)" -ne 0 ] || fail "run as an ordinary unprivileged user, never root"
    facts=$1; marker=$2; outparent=$3; desktop=$4; desktop_sha=$5
    [ -d "$outparent" ] && [ ! -L "$outparent" ] && [ -w "$outparent" ] || fail "output parent must be a writable local ordinary directory"
    destparent=$(CDPATH='' cd -- "$outparent" && pwd -P) || fail "could not resolve output parent"
    case "$destparent" in
        /|/data|/data/*|/system|/system/*|/vendor|/vendor/*|/oem|/oem/*|/product|/product/*|/system_ext|/system_ext/*|/odm|/odm/*|/proc|/proc/*|/sys|/sys/*|/dev|/dev/*)
            fail "output may not point into phone/system/root-stage paths" ;;
    esac
    need stat
    [ "$(stat -c %u "$destparent")" = "$(id -u)" ] || fail "output parent must be owned by this user"
    mode=$(stat -c %a "$destparent")
    case "$mode" in *[2367][0-7]|*[0-7][2367]) fail "output parent cannot be group/other writable" ;; esac
    plan=$(check "$facts" "$marker")
    profile=$(printf '%s\n' "$plan" | jq -er .profile)
    verify_apk "$desktop" "$desktop_sha" com.gamexos.desktop
    diag=''
    diag_sha=''
    if [ "$#" -eq 7 ]; then
        diag=$6; diag_sha=$7
        verify_apk "$diag" "$diag_sha" com.gamexos.devicetools
    fi
    dest="$destparent/GameXOS-PC-$profile"
    mkdir "$dest" || fail "installation bundle already exists; refusing overwrite"
    # Clean only the files we create in the newly allocated private directory
    # if copying failed. No edits to the source files or OneOS prepared stage.
    completed=false
    cleanup() {
        if [ "$completed" = false ]; then
            rm -f "$dest/GameXOS-PC-Desktop.apk" "$dest/GameXOS-Device-Tools.apk" "$dest/install-plan.json" "$dest/SHA256SUMS"
            rmdir "$dest" 2>/dev/null || :
        fi
    }
    trap cleanup EXIT
    cp -- "$desktop" "$dest/GameXOS-PC-Desktop.apk"
    printf '%s  %s\n' "$desktop_sha" 'GameXOS-PC-Desktop.apk' > "$dest/SHA256SUMS"
    if [ -n "$diag" ]; then
        cp -- "$diag" "$dest/GameXOS-Device-Tools.apk"
        printf '%s  %s\n' "$diag_sha" 'GameXOS-Device-Tools.apk' >> "$dest/SHA256SUMS"
    fi
    (cd "$dest" && sha256sum -c SHA256SUMS) >&2
    printf '%s\n' "$plan" | jq --arg desktop "$desktop_sha" --arg diagnostics "$diag_sha" '
        . + {userOptedIn:true, stockAppsChanged:false, installPerformed:false,
             installMethod:"ordinary Android package installer inside an already working ColorOS guest",
             files: ([{name:"GameXOS-PC-Desktop.apk",package:"com.gamexos.desktop",sha256:$desktop}]
                    + (if $diagnostics == "" then [] else [{name:"GameXOS-Device-Tools.apk",package:"com.gamexos.devicetools",sha256:$diagnostics}] end))}
    ' > "$dest/install-plan.json"
    completed=true
    trap - EXIT
    printf 'Prepared optional user-space bundle: %s\n' "$dest"
}
[ "$#" -gt 0 ] || usage
op=$1; shift
case "$op" in
    verify-registry) [ "$#" -eq 1 ] || usage; check_registry "$@" ;;
    check) [ "$#" -eq 2 ] || usage; check "$@" ;;
    stage) [ "$#" -ge 1 ] || usage; stage "$@" ;;
    *) usage ;;
esac
