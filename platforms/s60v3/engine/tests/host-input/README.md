# S60v3 input regression

The backend retains physical key-down **and** key-up transitions in order.
It delivers one transition per update, including release-only updates, rather
than mixing a queued press with SDL's final state at the end of a pump. The
first direction press is immediate; holds retain the original 500 ms / 50 ms
repeat timings. Widget layouts, fonts, assets and key mappings are unchanged.

On a host with Python 3, C and C++98 compilers, SDL 1.2 headers and
`libSDL-1.2.so.0`, run the following.

```sh
mkdir -p /tmp/cpymo-test-output
bash platforms/s60v3/engine/tests/host-input/run.sh \
  /usr/include /tmp/cpymo-test-output
```

The include argument contains `SDL/SDL.h`. Output is private to the run; tests
use the unchanged fonts/startup image and never open actual games/user saves.
For ASan/UBSan set `CPYMO_TEST_SANITIZERS=1`. Only if the host cannot run
LeakSanitizer, use `ASAN_OPTIONS=detect_leaks=0` (other checks remain enabled).

## Covered behavior

- The application entry point runs in an isolated process with a scripted
  SDL event pump and a delay observer. A down/up pair is queued in one poll.
  There is no sleep between updates and exactly one 16 ms wait after release.
- Idle wait eligibility after a short tap, a held press, queued navigation,
  a focus transition and a modal reset. Each update still consumes at most
  one transition. A queued release needs no extra idle sleep.
- Scaled and unscaled dialogue panels on a 320 × 240 canvas, including
  fractional heights. The first covered row stays fixed and the final row
  is covered across the full width.

- Short, repeated and opposite-direction taps, numeric/E63 aliases, overlapping
  aliases, duplicate OS key-downs, 1000 queued taps and original repeat timing.
- Real configuration UI adjustment/confirmation, persistence and reloading.
- E63 R/T/Y/F/G/H/B/M versus digit/keypad edge pairs, consecutive cancel
  releases and synthetic zero records posted without changing SDL key state.
- A two-row RGBA image menu with a short confirmation on the second row.
- Game initialization and teardown with queued actions and held navigation.
- Real release-driven selection updater: observed OK-down, then OK-up before
  Down, confirms row 0; the opposite order confirms row 1. Complete short OK
  taps work, and two taps yield independent releases to the real textbox reader.
- Physical short cancel cancels on release. Dialogue cancel-to-OK retains press
  and release edges. The short in-game left softkey opens the menu on release.
- Actual SDL pending key records posted before native loss/regain are discarded
  before delivery; unrelated events and fresh navigation/confirmation survive.
- Modal, focus and movie resets quarantine held keys beyond the repeat delay.
  A real key-up rearms the key without triggering a release action.
- The fallback legacy dialog quarantines an opening OK hold or queued release.
  Its first fresh confirmation activates Back or Continue exactly once.
  Test MO, MO1 and MO2 detection and all three native results in the main loop.
- Ordinary #se follows the sound-effect volume with voice on or off. Looping
  effects and fast-forward keep their existing rules.
- Focus loss/regain cannot synthesize confirmation, cancel or shortcut releases.
  Snapshots carry an input epoch; engine updates stop while input is inactive.
- The actual movie UI returns to its parent without carrying pending or held
  input across the player boundary.
- Window Server replays exercise the native foreground, movie and query
  handlers against the input backend. Releasing the right softkey before
  resume, after resume or after the player closes must leave the next tap
  usable. Checks include direction keys, both dialog softkeys and a key-up
  filtered as a duplicate by SDL.

## Native integration

`main.c` respects rejected events before processing selector shortcuts. Native
Symbian foreground notifications call `cpymo_s60_input_focus`, because this SDL
port does not emit `SDL_ACTIVEEVENT` on that path. Reset drains keyboard events
without recursively pumping native events. A physical softkey release
consumed by the player or a native dialog clears the quarantine through
`cpymo_s60_input_consumed_release`. It never selects or cancels a row.
Rebuild SDL with
`sdl_exit_fix/build_sdl_exit_fix.py`. Synthetic Fn+0 supplies a complete down/up
pair and follows the same ordered path as physical keys.

Host tests execute the backend and consumers with controlled SDL hardware state
and system-player results. They do not execute Symbian's Window Server; E63
acceptance is a separate device check.

## GCCE archive and link regression

From the engine directory with the FP1 toolchain activated, run the following.
Pass any known older SDL archive paths as extra arguments to the archive test.

```sh
CPYMO_UNSIGNED_ONLY=1 python3 scripts/build_candidate.py
python3 tests/host-input/check_sdl_archive.py
CPYMO_UNSIGNED_ONLY=1 CPYMO_SDL_LIBRARY="$PWD/sdl_exit_fix/ESDL_cpymo.lib" \
    python3 scripts/build_candidate.py
python3 scripts/audit_sisx.py package CPyMO_S60v3_1.1.3.sis
```

The test uses actual ARM archives, including a renamed stock library, a
decoy reference and duplicate application objects. Both successful builds
must inspect both native callbacks and the final ELF. Check `build/sdl-link.json` after
each run. Its archive SHA-256 must match the supplied library, and `override`
must change from false to true. The archive test uses temporary copies.
