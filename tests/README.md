# Rev D comparison • MAME 0.276

| Input run | Compared RGB frames | Exact RGB | Different character RAM | Different sprite RAM |
|---|---:|---:|---:|---:|
| Attract | 1596 | 1594 | 2 | 0 |
| One coin, rejected 2P, then 1P | 1596 | 1590 | 6 | 0 |
| Five coins, then 1P | 1596 | 1590 | 6 | 0 |
| Rejected 2P, second coin, 2P, four handovers | 3996 | 3984 | 12 | 0 |
| Total | 8784 | 8758 | 26 | 0 |

MAME's completed raster follows the sampled CPU state by one capture. We compare Python tick 4 against raster 5 and continue through the last raster. Skip the three pre-game states. Compare live character RAM (8000–83FF), sprite RAM (A000–A07F), mode, current player, two-player flag, mode step, BCD credit balance and course part. All six fields and the RNG byte matched across the runs. Every differing picture coincided with a text RAM difference during initialisation, credit/start display or a player switch. Python finishes pending lettering in one tick. The original can run into the following refresh.

For reproducibility the test uses the original idle counter at 600C as an input to the random routine, including initialisation. Normal play uses a random idle count. No sprite, character, screen or gameplay state is copied from the reference to force a match. The handover delay is implemented in the game, independent of test input. This comparison covers early play, attract, coin/start handling and repeated handovers. It does not validate the entire course, service mode or audio.

To reproduce after first import, run from this tests directory with MAME on PATH and the parent set in ../roms/zaxxon.zip. Use a clean default MAME configuration. Leave about 2.1 GB free for traces. The MAME reference run itself requires ROMs.

Windows cmd.exe, one case at a time (replace two with one, five or demo for the other cases)

    set TEST=two
    mame zaxxon -rompath ../roms -video none -sound none -nothrottle -skip_gameinfo -window -noautosave -noreadconfig -autoboot_delay 0 -autoboot_script capture.lua -seconds_to_run 70
    python compare.py %TEST%

The .rgb, .idle and .bin files are local test output. Keep these and the generated game cache private.

## Sound check

MAME 0.276 accepted the supplied set using -verifysamples. In a separate 1,600-frame run of the one-player case, a Lua write tap logged FF3C–FF3E. From capture 4 through 1600, all 6,354 writes matched in frame, port, order and value with the same idle counts. The three FF reset writes precede this interval. The Python mixer uses 0.25 gain at volume 100. Compare overall levels, not individual PCM samples, as the Python player starts effects on frame boundaries. Attract mode suppresses sound.
