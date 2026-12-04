# Tagged Windows 1.1.0 IME smoke test

This QA-only branch checks the Windows ZIP built from tag v1.1.0 (`8331ad875a1f6c347884763ae5260a2536b70f7c`) by [the release workflow](https://github.com/junhoyeo/openpickle/actions/runs/47314094194). The package comes from artifact 15830356881; its outer SHA-256 is `9febd3971c81c7b24ca12bb11a77e371c3dd272e127ff3d98b648905cc282027`. The inner ZIP SHA-256 is printed for comparison with the published release asset.

This is a positive smoke test, not a v1.0.0 regression comparison. On a disposable Windows Server 2022 runner with no existing session, it blocks the app's network access, selects the Microsoft Korean IME, types physical scan codes into the signed-out text field, then reads back the result. The check requires all three trials of `dk` and `dksk` to produce `아` and `아나`. The earlier A/B comparison did not reproduce the Windows 11 reporter's baseline symptom on Server 2022.
