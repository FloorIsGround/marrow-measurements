#!/usr/bin/env bash
# Each invocation targets one suite on the explicitly selected disposable hosts.
set -euo pipefail
cd "$(dirname "$0")/.."
suite=${1:?usage: scripts/fleet.sh SUITE HOSTS}
hosts=${2:?specify comma-separated fleet hosts}
scenarios=$PWD/tests/scenarios
parent=${FLEET_OUT:-$PWD/build/fleet}/$suite
mkdir -p "$parent"
out=$(mktemp -d "$parent/run.XXXXXXXX")
errors='re:TRAP_|SVC_ERR_|QUARANTINE|CMD_EXEC_FAIL|Unknown item|Unknown recipe|Incorrect argument|Unknown or incomplete|Failed to load|\[[^]]*/ERROR\]'
base=(--hosts "$hosts" --render "${FLEET_RENDER:-auto}" --marrow-runtime 0.3.25 --mod "$PWD/mod" --out-dir "$out" --timeout 420)
case "$suite" in
    server)
        marrow-fleet run "${base[@]}" --kind server --level-type flat --cmd-delay 0.8 --post-cmd-wait 2 \
            --server-cmd 'forceload add 0 0' \
            --server-cmd 'setblock 4 66 4 minecraft:crafter[orientation=south_up]' \
            --server-cmd 'setblock 4 66 5 minecraft:barrel' \
            --server-cmd 'item replace block 4 66 4 container.1 with minecraft:gray_wool' \
            --server-cmd 'item replace block 4 66 4 container.3 with minecraft:gray_wool' \
            --server-cmd 'item replace block 4 66 4 container.4 with minecraft:iron_ingot' \
            --server-cmd 'item replace block 4 66 4 container.5 with minecraft:yellow_wool' \
            --server-cmd 'item replace block 4 66 4 container.7 with minecraft:gray_wool' \
            --server-cmd 'item replace block 4 66 4 container.8 with minecraft:white_wool' \
            --server-cmd 'setblock 4 66 3 minecraft:redstone_block' \
            --server-cmd 'execute unless items block 4 66 5 container.* * if items block 4 66 4 container.8 minecraft:white_wool run say tape_negative_ok' \
            --server-cmd 'setblock 4 66 3 minecraft:air' \
            --server-cmd 'item replace block 4 66 4 container.8 with minecraft:yellow_wool' \
            --server-cmd 'setblock 4 66 3 minecraft:redstone_block' \
            --server-cmd 'data get block 4 66 5 Items' \
            --server-cmd 'execute if items block 4 66 5 container.0 measurements:tape_measure[count=1] unless items block 4 66 4 container.* * run say tape_recipe_ok' \
            --server-cmd 'save-all flush' --restart \
            --restart-cmd 'time set noon' \
            --restart-cmd 'execute if items block 4 66 5 container.0 measurements:tape_measure[count=1] run say tape_restart_ok' \
            --expect-log 'Measurements ready' --expect-log 'tape_negative_ok' --expect-log 'tape_recipe_ok' \
            --restart-expect-log 'tape_restart_ok' --forbid-log "$errors" --restart-forbid-log "$errors"
        ;;
    default|variant|dimensions)
        extra=()
        case "$suite" in
            default) extra=(--expect-shot box.png --expect-shot container.png) ;;
            variant) extra=(--mod-config "$scenarios/measurements.bcfg=measurements.bcfg" --expect-shot custom.png) ;;
            dimensions) extra=(--expect-shot kept.png) ;;
        esac
        file="$scenarios/$suite.json.txt"
        marrow mc-driver --dry-run --scenario "$file" --out-dir "$out/dry" --strict-input --strict-logs
        marrow-fleet run "${base[@]}" --kind client --scenario "$file" --expect-log 'Measurements ready' "${extra[@]}"
        ;;
    multiplayer)
        marrow-fleet run "${base[@]}" --kind multiplayer --level-type flat --mp-width 960 --mp-height 540 \
            --client "RuleWest=$scenarios/RuleWest.json.txt" --client "RuleEast=$scenarios/RuleEast.json.txt" \
            --server-expect-log 'Measurements ready' --server-expect-log 'RuleEast_intact' \
            --server-expect-log 'RuleWest_intact' --server-expect-log west_reequipped --server-forbid-log "$errors"
        ;;
    fuzz)
        marrow-fleet run "${base[@]}" --kind fuzz --fuzz-runs 64 --fuzz-steps 96 --fuzz-fault-rate 0.1 --seed 478559
        ;;
    *) echo "Choose server, default, variant, dimensions, multiplayer or fuzz" >&2; exit 2 ;;
esac

case "$suite" in
    default|variant|dimensions|multiplayer)
        shopt -s nullglob
        results=("$out"/*/*/*/result.json)
        python3 tests/check_images.py "$suite" "${results[@]%/result.json}"
        ;;
esac
