#!/bin/sh
# Host-side exact identity and fail-closed behavior. No device or fake APK test.
set -eu
umask 077
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
adapter="$here/adapter.sh"
facts="$here/fixtures/a9-wifi-facts.json"
marker="$here/fixtures/a9-wifi-stage.json"
reg="$here/profiles.json"
fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
must_fail() {
    what=$1; shift
    if "$@" > "$tmp/failure.log" 2>&1; then fail "$what should have failed"; fi
}
expected() {
    sh "$adapter" check "$1" "$2" | jq -e --arg profile "$3" '
        .profile == $profile and .verification == "experimental-catalog-match" and
        .upstreamCatalogTested == false and .physicalBootVerified == false and
        .actualOneOSStageVerified == false and .upstreamSafetyGatesRequired == true and
        .stockAppsChanged == false' >/dev/null || fail "wrong candidate plan"
}
expected "$facts" "$marker" gta9wifi
# Every one of the 16 exact upstream tablet tuples and all 18 ColorOS choices.
jq -r '.profiles[] | . as $p | .choices[] | [$p.id,$p.model,$p.codename,$p.chip,.image,.set]|@tsv' "$reg" > "$tmp/tuples"
count=0
tab=$(printf '\t')
while IFS="$tab" read -r id model codename chip image set; do
    jq -n --arg model "$model" --arg codename "$codename" --arg chip "$chip" '{model:$model,codename:$codename,chip:$chip}' > "$tmp/facts.json"
    printf '{\n  "schema": "oneos.stage/2",\n  "versionCode": 226,\n  "profile": "%s",\n  "image": "%s",\n  "set": "%s",\n  "created": 1792000000\n}\n' "$id" "$image" "$set" > "$tmp/marker.json"
    expected "$tmp/facts.json" "$tmp/marker.json" "$id"
    count=$((count + 1))
done < "$tmp/tuples"
[ "$count" -eq 18 ] || fail "unexpected accepted choice count"

# No unlisted variants, suffixes, cross-SoC, casing, absent stage, other base, etc.
for bad_model in SM-X216 SM-X616 SM-X626 SM-X716 SM-X110U SM-X110B sm-x110 SM-A376B; do
    jq --arg model "$bad_model" '.model=$model' "$facts" > "$tmp/bad.json"
    must_fail "unsupported $bad_model" sh "$adapter" check "$tmp/bad.json" "$marker"
done
jq '.chip="MT8781V/CA"' "$facts" > "$tmp/bad.json"
must_fail "Wi-Fi/5G SoC mismatch" sh "$adapter" check "$tmp/bad.json" "$marker"
jq '.codename="gta9"' "$facts" > "$tmp/bad.json"
must_fail "Wi-Fi/5G codename mismatch" sh "$adapter" check "$tmp/bad.json" "$marker"
jq '.serial="not-accepted"' "$facts" > "$tmp/bad.json"
must_fail "excess host facts" sh "$adapter" check "$tmp/bad.json" "$marker"
sed 's/"gta9wifi"/"gta9"/' "$marker" > "$tmp/bad-stage.json"
must_fail "stage belongs to different device" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
sed 's/"oxygen17pad"/"x9u-in-1105-a16"/' "$marker" > "$tmp/bad-stage.json"
must_fail "wrong package set" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
sed 's/"oxygenos17-opd2514"/"oneui95-s948b"/;s/"oxygen17pad"/"oneui95-a16"/' "$marker" > "$tmp/bad-stage.json"
must_fail "One UI not ColorOS" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
sed 's/oneos.stage\/2/oneos.stage\/1/' "$marker" > "$tmp/bad-stage.json"
must_fail "old stage marker" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
sed 's/"versionCode": 226/"versionCode": 0/' "$marker" > "$tmp/bad-stage.json"
must_fail "invalid stage marker version" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
sed 's/"image": /"image": "oxygenos17-opd2514", "image": /' "$marker" > "$tmp/bad-stage.json"
must_fail "duplicate stage key" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
cat "$marker" "$marker" > "$tmp/bad-stage.json"
must_fail "multiple JSON records" sh "$adapter" check "$facts" "$tmp/bad-stage.json"
ln -s "$marker" "$tmp/symlink.json"
must_fail "symlinked receipt" sh "$adapter" check "$facts" "$tmp/symlink.json"

# Verify-registry logic using an intentionally derived fixture, not upstream
# provenance. The CI additionally compares the actual pinned upstream JSON.
jq '{generatedFrom:"Profiles.BUILT_IN (DeviceList.kt)", phones:
    (.profiles | map({id,label,model,codename,chip,enabled:true,systems:.choices}))}' "$reg" > "$tmp/catalog.json"
sh "$adapter" verify-registry "$tmp/catalog.json" >/dev/null
jq '.phones[0].systems[0].set="changed"' "$tmp/catalog.json" > "$tmp/drift.json"
must_fail "upstream package drift" sh "$adapter" verify-registry "$tmp/drift.json"
jq '.phones[0].enabled=false' "$tmp/catalog.json" > "$tmp/drift.json"
must_fail "upstream disabled profile" sh "$adapter" verify-registry "$tmp/drift.json"

# The stage adapter needs a real APK in CI; these tests only prove it rejects
# inputs before any APK verification or copy is attempted. Never fake one.
mkdir "$tmp/output"
printf 'not an APK\n' > "$tmp/reject.txt"
wrongsha=$(printf '%064d' 0)
must_fail "no explicit opt-in" sh "$adapter" stage "$facts" "$marker" "$tmp/output" "$tmp/reject.txt" "$wrongsha"
must_fail "wrong APK checksum" sh "$adapter" stage --opt-in "$facts" "$marker" "$tmp/output" "$tmp/reject.txt" "$wrongsha"
[ -z "$(ls -A "$tmp/output")" ] || fail "a rejected stage touched output"
printf '%s\n' "PASS: 18 exact ColorOS choices on 16 models, guard/registry drift/opt-in refusals; no device boot or APK test claimed."
