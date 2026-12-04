# One-off native Korean IME check

Only for a **new disposable GitHub-hosted Windows Server 2022 runner**. The workflow runs on a push to `qa/windows-ime-v1.1-ee806887` in `junhoyeo/openpickle` only. It does not publish a release or upload binaries, screenshots, clipboard dumps, caches, or artifacts. Inspect the replay job log for code points and verdict. Do not run on an owner's workstation or a self-hosted runner.

Packages (SHA-256 verified before extraction):

- [v1.0.0 Windows release](https://github.com/junhoyeo/openpickle/releases/tag/v1.0.0), tag commit `a2382c20b525a856c0e6fb1d6cc737e5780d760e`.
- [PR #29 Windows package](https://github.com/junhoyeo/openpickle/actions/runs/47298567949), artifact `15824335648`, expires **2026-12-18 08:42:33 UTC**. Built from CI merge commit `b7959999feb0038a45689557f661a179a167414b` (head `5071f2337e77be53b43abf98a8283fe02fb19ffa` into base `dc50c2a21fcd929d25e91b67bddf684d6b91dc3c`). If expired, stop and review a replacement build; never silently test `latest`.

The [reference Korean job](https://github.com/cuzic/herdr-app/actions/runs/45537876582/job/138948861188) demonstrated Microsoft Korean IME on this runner family. We configure the same language list and TIP. We do **not** run Herdr code or use its input trace as evidence about OpenPickle. For each OpenPickle process we check foreground HWND/PID, keyboard layout, a digit copy control and a one-consonant Hangul mode control. `SendInput` sends letter scan codes with ordinary down/up events; `VK_HANGUL` is used only if the initial mode is Latin. A trailing physical `7` commits the last syllable; `Ctrl+A/C` reads the field, and the script removes only that exact sentinel. No Unicode input, Enter, authentication or API calls. Both apps get outbound firewall blocks before launch. The VM must have no preexisting OpenPickle store.

Each package gets three trials per sequence. A strict pass requires **every** release `dk` to produce the exact reported two code points `U+3147 U+314F`, and **every** candidate `dk` and `dksk` to produce `U+C544` and `U+C544 U+B098`. The release's `dksk` outputs are reported without assuming an unreported baseline value. Candidate mismatch is a failure; a working candidate with a nonreproducing baseline is inconclusive. Setup/focus/control failures are invalid, not app failures. All non-pass verdicts fail the job for inspection.

Scope: the offline login phone field uses the same GPUI `TextInput` and input handler as chat. Windows Server 2022 with synthetic hardware scan codes is not Windows 11 Home build 26300 or a human typing into chat. A pass verifies this native runner path only. The scripts have not themselves been exercised until the diagnostic workflow actually runs.
