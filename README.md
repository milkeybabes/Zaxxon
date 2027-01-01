# Zaxxon • Sega arcade, 1982

I used to play Zaxxon before school on a small cabinet in a local café that did a good cup of tea. What stuck with me was that extraordinary angle. The monitor was a normal screen mounted sideways. The hardware shifted the background by one pixel every two scanlines.

This Python translation follows the Rev D Z80 program through both fortresses, the space battle and the robot. Python runs the game logic directly. The original memory addresses make it possible to follow a shot from the disassembly through to its appearance on screen.

## Explore the arcade hardware

**[Open the interactive Zaxxon technical atlas](https://milkeybabes.github.io/Zaxxon/Zaxxon_Technical_Atlas.html)**

The atlas runs in your browser without Python or a ROM set. For offline use, open [Zaxxon_Technical_Atlas.html](Zaxxon_Technical_Atlas.html) on GitHub and select **Download raw file**.

* Switch the slant off and inspect the tile under the pointer.
* Follow a shot from tick 2,714 to the targeting cross at 2,732 and impact at 2,739.
* Browse 92 ground records and step from a hidden missile to its launch.
* Compare the two robot encounters and see why six missile hits can earn either 1,000 or 200 points.

## Run the game

Install Python 3.10 or newer. From the extracted repository directory run

```bat
python -m pip install -r requirements.txt
```

Place your own **Rev D** arcade ROM ZIP in `roms/`. The merged MAME set works. Run `python play.py` or double-click **Play.bat** on Windows. After a successful import you can remove the ZIP. Keep `data/zaxxon-v1.npz` private. It contains the decoded graphics and original program data. To rebuild it, run `python play.py "path/to/zaxxon.zip"`.

### Optional cabinet files

Keep these in place for subsequent sessions. The repository excludes the game archive, external artwork and recordings.

| Folder | Supply | Result |
|---|---|---|
| `samples/` | MAME Zaxxon sample ZIP with 12 WAVs, e.g. `zaxxon_samples.zip` | Press **5** to hear the coin sound. Attract mode is quiet. |
| `artwork/` | Artwork `zaxxon.zip` or loose `bezel.png` and `Bezel - Divemaster.png` | **F9** selects The Bezel Project, **F10** selects Divemaster. Repeat to remove. |

Press **5** once for each credit. Holding it adds one credit. **1** costs one credit and **2** costs two. Players alternate on the same controls.

## Watch the two endings

Double-click **Replay Robot Kill.bat** or **Replay Missile Only.bat**. Each opens just before the robot appears. Allow a few seconds to simulate the flight up to frame 6600. The replay closes after the opening of round two. P pauses, Esc exits, and the usual bezel and full-screen controls work. Replays use the original default game settings and leave scores.dat alone.

For a complete replay from boot use `python play.py --replay full` or `python play.py --replay alt`. To begin just before space, add `--from-frame 2400`. Normal Play.bat starts a live game.

| | Keyboard | Controller |
|---|---|---|
| Left, right | left and right arrows | left stick or d-pad |
| Dive | up arrow (stick pushed forward) | up |
| Climb | down arrow (stick pulled back) | down |
| Fire | left Ctrl or Z | any button |
| Coin, then Start | 5 or C, 1 or Enter (2 for two players) | Back, Start |
| Pause, full screen, quit | P, F11, Esc | |

Up means dive, as in a real plane and in the arcade. If you want it the other way round, set `up_means_climb` to `true` in `config.json`.
That file appears after the first run. Also there: ships (3, 4, 5, or 0 for no end), score for the extra ship (10000 to 40000), volume, keys.
The ranking is kept in `scores.dat`.

Options: `--invincible`, `--fullscreen`, `--no-sound`, `--fps`, `--record FILE.wav`.

## How it is built

| File in `zaxxon/` | What it does |
|---|---|
| `frame.py` | what happens in one picture: coins, points, texts, attract mode, ranking, names, the steps of the game |
| `play.py`, `course.py` | a new course, the walls, what stands on the ground, the robot's room |
| `ship.py`, `planes.py` | your ship, its shots and its shadow; the enemy planes, homing missiles |
| `hits.py` | who touches whom, and who is in front of whom |
| `memory.py` | the variables, at the same places as in the machine. So the two can be compared |
| `video.py` | the slanted playfield, sprites and letters |
| `sound.py` | which sound board wire plays which recording |
| `cabinet.py`, `app.py`, `display.py`, `speaker.py`, `roms.py`, `config.py` | putting it together: window, sound card, files, settings |

The first import verifies chip CRCs and caches the decoded graphics, palette, map and program region for table access. Only Python routines execute.

## Verification

The two [round replays](tests/round/README.md) matched MAME 0.276 on every compared picture from tick 406 through the opening of round two. Each had six earlier lettering differences. All 79,650 sound port writes matched across the two captures. Waveform identity was outside the comparison.

Replays use recorded joystick inputs and the Z80 idle counter for random timing. Live games generate their own idle counts. Keep the files in `tests/round/` for replay playback. See [cabinet tests](tests/README.md) for credits, two-player handovers and attract mode. The service-switch self-test is omitted.

## Credits

Zaxxon belongs to Sega. The translation draws on the Z80 disassembly by Michael Joseph Archer (MJA) and Claude, MAME’s display and audio drivers ([BSD licence](LICENSES.txt)) and HarpMudd’s FPGA core. Optional cabinet artwork is by The Bezel Project and Divemaster.
