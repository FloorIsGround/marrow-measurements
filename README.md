# Measurements for Marrow

An unofficial Blood port of [Measurements by Mrbysco](https://www.curseforge.com/minecraft/mc-mods/measurements) for Minecraft 26.4.1. Use a tape measure to outline a build and read its width, height and depth in blocks.

<!-- release-gallery -->
![The tape outlines a five-block-wide timber frame, four blocks high and three deep.](docs/media/tape.png)

[Download 0.1.0](https://github.com/FloorIsGround/marrow-measurements/releases/tag/v0.1.0) · Install on both client and server · [Release checks](release/README.md)

<details>
<summary>More gameplay screenshots</summary>

![The finished measurement stays in place when you walk around the frame.](docs/media/frame.png)

The finished measurement stays in place when you walk around the frame.

![Putting the tape away clears the same view.](docs/media/frame-clear.png)

Putting the tape away clears the same view.

</details>

<!-- /release-gallery -->

## Using the tape

Craft one tape using this pattern. The center accepts an iron ingot from the common `c:ingots/iron` tag.

| Left | Middle | Right |
| --- | --- | --- |
| | Gray wool | |
| Gray wool | Iron ingot | Yellow wool |
| | Gray wool | Yellow wool |

The tape also appears in **Tools & Utilities**. With commands enabled, use `/give @s measurements:tape_measure`.

1. Right-click a block with the tape in either hand. The box follows the block under the crosshair. Looking into the air leaves the last preview in place.
2. Right-click another block to fix the box. Each label counts both endpoints. Selecting one block twice gives a 1 × 1 × 1 cube.
3. Repeat to add boxes. Sneak and right-click a block to remove the newest box, including an unfinished one. Remove the tape from both hands to clear everything.

Boxes are private to the player. Swapping hands or switching directly between tapes keeps the measurements. Each box is visible in the dimension where it started. The next click and undo use the same history across dimensions. Reconnecting clears the history.

Solid blocks hide the lines. The numbers remain readable through walls. Both the wireframe and the numbers stay visible with F1.

## Client settings

Use Marrow's built-in mod configuration screen or [a client `measurements.bcfg` file](tests/scenarios/measurements.bcfg).

| Setting | Default | Values |
| --- | --- | --- |
| Line Color · `lineColor` | `YELLOW` | 16 dye names or `RANDOM` |
| Text Color · `textColor` | `YELLOW` | 16 dye names, `RANDOM` or `XYZRGB` |
| Text Size · `textSize` | 0.02 | 0.01 to 0.1 |
| Line Width · `lineWidth` | 2.0 | 1.0 to 16.0 pixels |
| Line Width Max · `lineWidthMax` | 2 | 1 to 16 whole pixels for distant boxes |

Use uppercase dye names such as `LIGHT_BLUE`. `XYZRGB` displays X in red, Y in green and Z in blue. Each new box keeps its chosen colors. Size and thickness changes apply to existing boxes as well. This port uses the distant width from 48 blocks away, measured from the box center.

## Building and integrating

Version **0.1.0** targets Marrow **0.3.25**, Blood **0.0.26** and Minecraft **26.4.1**. Use the matching Marrow SDK and native compiler. Include the [mod directory](mod/) in the source pack for **both the client and server**. Its mod ID is `measurements`. Avoid loading another implementation with the same namespace.

For the bundled runtime, put its `bin` directory on your path and select the SDK beside it. If your SDK lives elsewhere, set `MARROW_SDK` to that 0.3.25 SDK instead. Build from the repository root.

```sh
export MARROW_SDK="$(cd "$(dirname "$(command -v marrow)")/../sdk" && pwd)"
mkdir -p build
marrow fuse --compile mod --sdk "$MARROW_SDK" --release --sandbox --check-sides --exclude-tests \
  --lock build/marrow.lock --dispatch build/dispatch.blood -o build/measurements.clot
marrow inspect build/measurements.clot --content
```

For a source archive and its matching resource ZIP, run `marrow pack mod --sdk "$MARROW_SDK" --no-shrink -o build`. Keep the two files and license notices together. Marrow 0.3.25's source fuser reads unpacked mod directories.

The server acknowledges each block use only to the acting client. The client stores temporary selections and draws them during world rendering. There is no tick hook or scheduler dependency. Marrow requires the WorldWrite capability for the item action hook. The tape does not edit blocks, spend durability or store coordinates in the item.

## Scope and verification

Selections depend on receiving the server acknowledgement while holding the tape. A high-latency connection can delay the first or last point. History holds up to **1,365 boxes** and then evicts the oldest to stay within the per-frame world text limit. Other overlays share the renderer's available space. Coplanar edges can appear more solid than in the reference. The five settings use Marrow's native controls.

See [Testing](TESTING.md) for reproducible checks, in-game comparisons and remaining limits.

## Credits and license

Mrbysco created Measurements. This independent port has no official affiliation with the original project. The Blood implementation was written from public descriptions, declarative data and observations of the running game.

The tape sprite, item and model descriptions, three language files and recipe come from [Measurements 4.0.0 for NeoForge](https://www.curseforge.com/minecraft/mc-mods/measurements/files/7819739) under the [original MIT license](mod/LICENSE-UPSTREAM), copyright 2021 Mrbysco. [SOURCE.tsv](SOURCE.tsv) records each resource's SHA-256, Git blob ID and source at revision `72406856f7e26e83e38f220def86a7d3a69246b0`. Paths there are relative to `mod/`. The game supplies vanilla resources by ID.

The port and its tests are available under the [MIT license](LICENSE).
