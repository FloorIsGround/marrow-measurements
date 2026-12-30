# Verifying Measurements

## Local checks

Use Bash, Python 3.10 or newer, Marrow 0.3.25 with its SDK and libraries, Blood 0.0.26 and a compatible native compiler. The script checks `MARROW_SDK`, then the SDK bundled beside the selected Marrow executable, then `marrow sdk path`. The default SDK can differ from the version on your path. Set `BLOOD_CC` when the compiler is outside the search path.

```sh
NATIVE_TESTS=1 FUZZ_CASES=4096 scripts/verify.sh
```

The script runs in temporary workspaces and writes the pack, resource ZIP and compiled clot to `build/`. Omit `NATIVE_TESTS` to skip the native test pass. The release fuse still runs. The default is 1,024 cases per property. The command above uses 4,096.

Results for version 0.1.0 on the toolchain above

| Check | Result |
| --- | --- |
| Blood check, lint and VM tests | Passed, zero lint findings and 21 tests passed |
| Marrow check | Dependency graph, strict wiring, sandbox and texture checks passed |
| Marrow tests | 21 passed on the VM and 21 in release mode |
| Property fuzzing | 4,096 cases each for inclusive signed spans, click sequences and the 17-byte network payload |
| Source and package inspection | Seven pinned resources and the upstream license verified byte for byte, both licenses present in the code archive |
| Release fuse | One item, `measurements:tape_measure`, with its creative tab placement and common tags |

The SDK host tests exercise targeted delivery, rejected and truncated packets, preview updates, configuration reloads, inventory and world changes, batching, edge coordinates and label bytes. Core tests cover negative and reversed axes, overflow and reuse of the history ring, color assignment and camera-relative placement near the world border.

### Label benchmark

[The benchmark](bench/labels.blood) cycles through 64 completed boxes. One iteration consumes the decimal digits of all three labels on one box. The reference rebuilds each span from the endpoints. The other path reads the cached digits. A test compares their results for every box before the benchmark runs.

One local optimized run used 11 samples, 50 ms warmup and a 100 ms minimum, with medians of 4.75 ns per iteration for cached labels and 33.15 ns for the reference. These numbers measure label preparation only. They cannot establish a frame rate or server tick improvement.

## Real Minecraft tests

The scripts require a configured `marrow-fleet` with disposable test slots, the matching runtime and Python with Pillow. Set `HOSTS` to the comma-separated test hosts you have allocated. Use a host that supports disposable `--mod-config` overrides for the variant. The multiplayer case needs a server and two simultaneous clients on the host.

```sh
scripts/fleet.sh server "$HOSTS"
scripts/fleet.sh default "$HOSTS"
scripts/fleet.sh variant "$CONFIG_HOST"
scripts/fleet.sh dimensions "$CLIENT_HOST"
scripts/fleet.sh multiplayer "$MP_HOST"
scripts/fleet.sh fuzz "$HOSTS"
```

The runner keeps artifacts below `build/fleet/` unless `FLEET_OUT` is set. `FLEET_RENDER=software` selects the fleet's software slot on supported hosts. Scenarios with a `.json.txt` suffix contain JSON accepted by the drivers.

Client tests require the driver's success report, strict input and log checks, zero dropped commands and visible outcomes. [The image checker](tests/check_images.py) samples the actual screenshots. Offline account and Realms failures are expected in isolated clients. The checker accepts a Vulkan startup failure only when the same client successfully selects OpenGL. Server checks reject errors, traps, quarantine and command failures. The following checks ran in Minecraft 26.4.1.

| Suite | Observations |
| --- | --- |
| Server | On two Linux hosts and one Windows host, a vanilla crafter rejected white wool in the yellow slot. With the correct ingredients it consumed the inputs and deposited exactly one tape in a barrel. The tape survived a save and server restart on all three. |
| Default | The driver passed 199 of 199 checks on both Linux and Windows, with 33 captures each. The hotbar, inventory and container icons matched all 88 opaque sprite pixels within the configured tolerance. Checked preview, locking, additional boxes, undo, switching tapes, either hand, air clicks, putting the tape away, distance, walls, glass, F1 and night. |
| Variant | All 33 driver checks passed. A disposable configuration produced cyan edges, larger red, green and blue axis labels and a separate distant line width. |
| Dimensions | Both Linux clients passed 78 of 78 driver checks. A cross-dimension pair completed a box in its original world. A second box appeared only in the Nether. Undo from the Overworld removed that Nether box and preserved the first. |
| Multiplayer | Two real clients marked different blocks on the same dedicated server in Creative and Survival. Each saw only its own box. Survival left both blocks and the stacks of one and 64 tapes intact. After a disconnect and reconnect, the returning player's tape remained and the marks cleared. The other player's box stayed visible. |
| Fleet fuzz | Each of three hosts completed 64 runs of 96 steps with seed 478559 and a 10% fault rate. The block fuzzer discovered no block targets in this item-only mod. The item behavior is covered by the property tests and real interactions above. |

## Reference and limits

The reference was an unmodified [Measurements 4.0.0 NeoForge file](https://www.curseforge.com/minecraft/mc-mods/measurements/files/7819739) in an isolated Minecraft 26.1.2 client running NeoForge 26.1.2.130. Its SHA-256 was `e72dadf160dce841d3c395138938eaee0ce09b9986bb7c1d5d3591c27752af11`. Only gameplay and generated configuration were observed. No reference screenshots, player data or game binaries are included. The public gallery shows the Marrow port.

A visual review compared 14 pairs of captures covering boxes, occlusion, night, F1, item presentation and the five settings. A disposable test helper opened the port's native configuration form through the SDK. The helper is separate from the mod. The world comparisons used matched block layouts, camera poses, 1280 × 720 output, GUI scale 2 and a 70° field of view. A close downward view exposed a vertical label shift. After correcting the anchor, the three glyph bounds in that view matched the reference. The regression check rejects the earlier offset.

The reference observations were single-player. Multiplayer isolation was tested in the port. The original history limit was not established. Fully identical rendering across graphics drivers, other overlays, extreme latencies and every mod combination remains unverified.
