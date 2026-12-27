# S60v3 1.1.3 candidate checks — 2026-12-27

These results cover the signed candidate below. Physical installation and
gameplay on the maintainer’s E63 are pending.

## Host regression

- Re-ran the 19 original input groups on PR #3 at
  `f8150818ac491d38c1f675d2fb68d195f3eab7be`. The expanded candidate suite
  passed 30/30 normally and 30/30 with ASan and UBSan, leak detection enabled.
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
- Reproduced a swallowed confirmation in the fallback legacy dialog on `ee003f7`.
  For both held and queued opening releases, a fresh OK now activates
  Back or Continue exactly once. The prompt and default choice are unchanged.
- All three startup checks and three background, resume and exit cases passed.
  Seven UI BMPs matched main at
  `a6dd8421c54dc4dd8f83faad5d3c2e8afa45d9d6` byte for byte using the same
  host toolchain and startup asset.
- Additional local sanitizer checks covered 28 generated PCM WAV fixtures
  around the 4096-byte refill boundary, 72 text bounds compared with direct
  pixel scans, and plain rendering for black dialogue only.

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
| CPyMO_S60v3_1.1.3.sisx | `4050818e6d7c25e940b4eadcef4bbd14b79a4df0764eb146beb3070156208dcf` |
| Packaged cpymo_font_trial.exe | `b06cb7d233413c074f4ece1bb2aee2025147b108370a504477fbb83e771d80fe` |
| Linked ESDL_cpymo.lib | `514a5b15eca9d0498e6adff3c4e6d68b6a3720b1d1f2396e263268a62cb66b3b` |
