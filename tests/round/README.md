# Zaxxon Rev D • First-round test

Both final MAME 0.276 runs are uninterrupted from boot with default switches and one credit. The scripted moves were developed with practice attempts, including save states. The final captures use only control inputs. There is no invincibility, score edit, state loading or assisted fuel supply.

| Route | CPU ticks | Matched pictures | Matched sound writes | Robot award | Round 2 flying |
|---|---|---|---|---|---|
| full | 4–7689 | 7680 / 7686 | 37921 / 37921 | 1000 | 7351 |
| alt | 4–8429 | 8420 / 8426 | 41729 / 41729 | 200 | 8044 |

The scripts compare CPU state at n to the completed raster at n + 1. Both runs differ only in lettering at ticks 4, 5, 304, 403, 404 and 405. Differences affect 293, 2791, 1914, 1855, 76 and 76 pixels respectively. Every other compared picture matches. The checked 128 sprite bytes, clock, stick, RNG result and the following 16 bytes match throughout both runs.

- 6005, 6006, 6007, 600A, 6012 for mode, player, two-player flag, step and credit balance
- 6067, 606F, 6070 for lives, round and part
- 628A, 628B, 62B1, 62B4 and 62B5 for damage counters, fuel and scroll position
- 6032–6034 for player one's score

The first pre-interrupt idle loop evaluates extra life while the threshold is zero. This build restores that boot behaviour at 6067 and 606C. The start sequence still loads three ships. The .idle files supply the idle-loop count at 600C, since a native Python tick has no Z80 cycle count. The .txt files give joystick and fire bits. Coin and start timing lives in replay.py and the Lua scripts. No graphics, score or object data is loaded from MAME by the replay. Sound comparison covers writes to FF3C–FF3E, including order and timing, not PCM identity.

## Reproducing the check

Use a scratch copy of the whole project after first import. Run from tests/round with the Rev D ROM set in ../../roms/zaxxon.zip for MAME. Allow about 4 GB free for both captures. Lua regenerates the .idle files. Use clean MAME defaults. Repeat with alt in place of full.

    mame zaxxon -rompath ../../roms -video none -sound none -nothrottle -skip_gameinfo -window -noautosave -noreadconfig -autoboot_delay 0 -autoboot_script full.lua -seconds_to_run 170
    python check_round.py full

The .check columns are tick, different RGB pixels, different selected state bytes, different character bytes, different sprite bytes, RNG difference, stick difference and clock difference. The two traces share the early flight. Only the beginning of round two was checked.
