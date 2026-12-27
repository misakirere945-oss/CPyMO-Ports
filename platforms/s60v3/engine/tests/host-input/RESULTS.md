# S60v3 1.1.3 candidate checks — 2026-12-27

These results cover the signed candidate below. Physical installation and
gameplay on the maintainer’s E63 are pending. The contributor’s local
1.1.4 test build predates the maintainer’s version decision. The intended
public update from 1.1.2 is 1.1.3, as recorded in the signed manifest below.

## Host regression

- Re-ran the 19 original input groups on PR #3 at
  `f8150818ac491d38c1f675d2fb68d195f3eab7be`. The expanded candidate suite
  passed 39/39 normally and 39/39 with ASan and UBSan, leak detection enabled.
- Checked both release/navigation orders, two successive confirmations and
  cancellations, image choices, dialogue cancel-to-confirm, focus and modal
  resets, movie and game boundaries, physical release after held keys, E63
  aliases, synthetic zero and 500 ms / 50 ms repeat. Separately replayed
  the native character-zero handler with simulated Window Server events.
- Reproduced a lost first right-softkey tap after a movie on `1a75e44`.
  Four new replay groups cover native player and dialog key-ups,
  direction releases across focus loss, and duplicate filtering in SDL.
  The backend sees no UI action from the consumed release, and the first
  new press works whether the key was released before or after player exit.
- Restored the 1.1.2 legacy script prompt. A host replay exercised 30
  launches with two launch keys and three simulated native results per
  configuration. MO, MO1 and MO2 request a warning. Back stays on the
  selector, Continue tries the original scripts, and a failed native
  dialog falls back to the in-game choice. All 16 fallback combinations
  passed with sanitizers. The converted control reached its title with
  music and voice.
- In isolated EKA2L1 (Nokia 6700s, FP2, English), the extracted payloads
  from 1.1.2 and this signed build displayed identical native prompts
  for the same unconverted 320x240 MO2 sample. Back returned to the list
  and Continue launched it with incorrect menu graphics. On 1.1.3 a
  single held center key left the warning visible. A second distinct
  center press could accept Continue. The converted copy opened normally.
  These are emulator observations, not physical-device results.
- Ordinary #se now checks SE volume. Of 32 local interpreter-to-PCM tests
  with a generated WAV, the previous candidate missed two effects when
  voice was muted. All 32 passed here, including loop, skip and voice cases.
- Ran the real application loop in a separate host process with a scripted
  SDL event pump. A queued key-up incurred no idle wait, then the empty
  queue resumed the 16 ms delay. The native movie replay also checks that
  Device1 reaches Escape before the fallback for other keys.
- Verified that held keys alone do not prevent the normal idle wait, and
  that the pending flag clears on the final release, focus loss or reset.
  In an earlier local SDL host replay of 90 same-poll dialogue taps per build, both
  builds advanced on the second update. The revised loop skipped one 16 ms
  sleep per tap. This is a host scheduling check, not a phone latency claim.
- Checked the top and bottom of opaque 540 x 100, 640 x 119 and 320 x 59
  dialogue panels. On an earlier local 320 x 240 story replay (375 frames each with
  fresh and existing progress), only bottom-row pixels changed in 250 frames
  per run. Glyph bounds are now computed on first query and then cached.
- A separate save migration replay triggered UBSan on the previous 64-bit
  host when a read marker contained a high byte. Use unsigned shifts when
  reading 8-byte keys on 64-bit hosts. The 32-bit ARM code and data sections
  remained identical. The sanitized candidate imported the legacy slot,
  preserved the 1.1.2 slots and restored its own new slot on relaunch.
- All three startup checks and three background, resume and exit cases passed.
  Seven UI BMPs matched main at
  `a6dd8421c54dc4dd8f83faad5d3c2e8afa45d9d6` byte for byte using the same
  host toolchain and startup asset.
- Additional local sanitizer checks covered 28 generated PCM WAV fixtures
  around the 4096-byte refill boundary. The previous candidate checked 72
  glyph bounds against pixel scans and plain rendering for black dialogue.
  The rendering sources have not changed since that check.

## Native build and package

- GCCE 3.4.3 with the S60v3 FP1 SDK rebuilt all 54 application C units, the
  launcher and four customized Symbian SDL objects. The archive retained 54
  members. The combined patch replayed on the original SDL tree with no fuzz.
  All six modified files matched the actual inputs. The incremental patch
  replayed on the 1.1.2 corresponding source.
- Stock, pre-fix, renamed, duplicate, unrelated-reference, text-only and
  stub-definition libraries were rejected, as was a focus-only archive.
  The default rebuild and an explicit
  `CPYMO_SDL_LIBRARY` pointing at that same archive produced identical ARM ELFs
  at the same build path. The E32 files differed only in timestamp and header CRC.
  The link map selects EBasicApp.o and the input backend. Both the native focus
  call and the consumed-release call were verified in the packaged E32 image.
- The signed package, expected manifest, About and startup log all use 1.1.3.
  The controller signature verified with the 1.1.2 certificate. UID and SID
  are `0xE93C60A3`. The S60 product and P.I.P.S. 1.7.0 prerequisites and all
  18 destination paths match 1.1.2. All 18 payloads matched their declared
  digests. Only the EXE changed. The package owns no game or save directory.

| Artifact | SHA-256 |
| --- | --- |
| CPyMO_S60v3_1.1.3.sisx | `d4cdde53ba0152b6e6b8ee38ead59cc0693750684438e9c1e08b24b0a58e1d49` |
| Packaged cpymo_font_trial.exe | `a71078ca94b55e3da46931f69683f4344443390166aebc095051bdd54e7b1939` |
| Linked ESDL_cpymo.lib | `5c805a37f91ca623e18222862644918a1ee8880700206584591bebfc69cf40d6` |
