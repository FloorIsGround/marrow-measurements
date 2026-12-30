#!/usr/bin/env bash
# Local checks use isolated stores. The installed SDK stays read-only.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
scratch=$(mktemp -d "${TMPDIR:-/tmp}/measurements-check.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
# A versioned runtime may coexist with an older default SDK.
if [[ -z ${MARROW_SDK:-} ]]; then
    bundled=$(python3 -c 'import pathlib, shutil; print(pathlib.Path(shutil.which("marrow")).resolve().parents[1] / "sdk")')
    if [[ -f "$bundled/workspace.blood" ]]; then
        MARROW_SDK=$bundled
    else
        MARROW_SDK=$(marrow sdk path)
    fi
fi
export MARROW_SDK
if [[ -z ${BLOOD_CC:-} ]] && command -v clang-blood >/dev/null; then
    export BLOOD_CC="$(command -v clang-blood)"
fi
marrow --version
blood --version
python3 scripts/check_assets.py

# Run the unmodified Blood package inside a private copy of the SDK workspace.
# Only the workspace-relative path to the unloaded manifest needs adjusting.
cp -R "$MARROW_SDK/." "$scratch/sdk/"
cp -R mod "$scratch/sdk/mod"
sed 's/members: \[/members: [ "mod",/' "$MARROW_SDK/workspace.blood" > "$scratch/sdk/workspace.blood"
sed 's|"marrow.blood"|"mod/marrow.blood"|' mod/package.blood > "$scratch/sdk/mod/package.blood"
(
    cd "$scratch/sdk"
    blood check --db "$scratch/blood" mod
    blood lint --db "$scratch/blood" mod
    blood test --db "$scratch/blood" mod
)

marrow check mod --db "$scratch/check" --blood --strict-wiring --sandbox --check-textures
marrow test mod --db "$scratch/test" --sdk "$MARROW_SDK"
marrow test mod --db "$scratch/test" --sdk "$MARROW_SDK" --fuzz "${FUZZ_CASES:-1024}"
if [[ ${NATIVE_TESTS:-0} == 1 ]]; then
    marrow test mod --db "$scratch/test" --sdk "$MARROW_SDK" --release
fi

# Compare the same three integer labels using the same endpoints in each run.
mkdir "$scratch/bench"
cp mod/src/core/*.blood bench/*.blood "$scratch/bench/"
printf '%s\n' 'Package { name: "measurements", caps: [], deps: [] }' > "$scratch/bench/package.blood"
(
    cd "$scratch/bench"
    blood test --db "$scratch/bench-db"
    blood bench --db "$scratch/bench-db" --samples 11 --warmup-ms 50 --min-ms 100
)

mkdir "$scratch/pack"
marrow pack mod --no-shrink --sdk "$MARROW_SDK" --db "$scratch/pack-db" -o "$scratch/pack"
marrow inspect "$scratch/pack/"*.marrow --members
python3 scripts/check_assets.py "$scratch/pack"
marrow fuse --compile mod --release --check-sides --sandbox --exclude-tests \
    --sdk "$MARROW_SDK" --db "$scratch/fuse-db" --lock "$scratch/marrow.lock" \
    --dispatch "$scratch/dispatch.blood" -o "$scratch/pack/measurements.clot"
marrow inspect "$scratch/pack/measurements.clot" --content
mkdir -p "$root/build"
cp "$scratch/pack/"* "$root/build/"
