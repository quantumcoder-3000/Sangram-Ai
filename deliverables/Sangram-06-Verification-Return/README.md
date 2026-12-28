# Task 6 · Return to the original Arena after verification

The Task 5 follow-up checked the original sign-in screen with an already verified user. This task follows a draft through simulated sign-up, email verification and all three onboarding steps. The product change is a [single-file patch](06-verification-return.patch) for [VerifyEmailPage.jsx at 82890c4](https://github.com/Nickroy07/Sangram-Ai/blob/82890c496e8f75a42ed4f0af98a404ec2804801a/frontend/src/pages/auth/VerifyEmailPage.jsx). The existing layout, styles, models, navigation and backend are unchanged.

## What failed

In the [baseline run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52250707474) Chrome reached the first onboarding step at 320 × 640, but the expected inline confirmation was missing. The verification handler routed immediately after updating the user. The verified-user redirect could then replace that navigation without the success flag. The patch lets the existing redirect carry the draft and the success flag together. Already verified visitors do not receive a new confirmation.

## Manual check

[Download Sangram-06-Local-Preview.zip](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52251198689/artifacts/18031127887) from GitHub while signed in. The artifact expires on 27 January 2027. The preview folder in this branch contains the launcher source. The artifact includes the required compiled frontend.

Extract the entire preview archive. On Windows with Node.js 22 or 24, double-click **Start-Sangram.cmd** and leave its window open. On macOS or Linux use `node preview.mjs` from the extracted folder. No package installation is needed for the prebuilt preview.

1. View the [original entry screen](http://127.0.0.1:4196/) and open [the draft test](http://127.0.0.1:4196/task-6). Opening the test resets the in-memory profile. The local preview shares one mock profile across its tabs.
2. Click **Create free account**. Use **Example**, **test@example.org** and **FixtureOnly!2026** in both password fields. Use fictional details only.
3. Try **111111** and expect the verification error. Enter **222222** and continue. Look for **Email verified successfully.** at step one.
4. Complete all three steps. Verify **Should we plant trees?** and **School garden** returned to the editor. Scroll down to **Start battle**. The confirmation must be gone and the button unobstructed. Stop here. The simulation cannot create battles.
5. Stop the local server with Ctrl+C. No account is persisted. The preview only covers this journey and the public UI. Real login, providers, billing, delivery and live battles are unavailable.

## Acceptance evidence

[Passing job](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52251198689) · [Tested commit](https://github.com/quantumcoder-3000/Sangram-Ai/commit/9a8756ad82e0012bd219a56061eb846246f371b2) · [Results and fictional message IDs](results.json)

- All 15 frontend tests and all 15 replay cases passed. Replay attempted zero battle creations.
- Chrome 159 verified entry, onboarding and the packaged preview on loopback port 4196 at 320 × 640, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900 CSS pixels.
- A short code kept submission disabled. A wrong code stayed on the verification screen. A correct code showed inline feedback. The automated fixture also returned a simulated 503 on first save. Retrying retained the draft including Unicode, model order and both perspectives.
- After setup, three points across the button passed browser hit testing at each width. No battle was submitted. No live authentication, provider or delivery service was used.
- The [initial patched run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52250945162) timed out starting Chrome before the new test ran. The passing job increased the session startup allowance. The application patch stayed the same.
- The runner was Linux. Tests exercised the preview server and compiled UI. They do not establish Windows launcher execution, physical touch behavior or human assistive technology approval.

## Apply and reproduce

Use a disposable checkout at the pinned source revision. Keep the QA branch in a separate folder and set HANDOFF to the absolute path of this Task 6 folder. Use Node 24, Chrome and the corresponding ChromeDriver. The [workflow](../../.github/workflows/original-arena.yml) also assembles the preview. The original Task 5 checks are unchanged.

```bash
set -eu
test "$(git rev-parse HEAD)" = 82890c496e8f75a42ed4f0af98a404ec2804801a
git apply --check "$HANDOFF/06-verification-return.patch"
git apply "$HANDOFF/06-verification-return.patch"
cd frontend
npm ci --no-audit --no-fund
npm test
npm run build
node "$HANDOFF/../../qa/original-arena/entry.mjs" --onboarding
cd ..
git apply -R "$HANDOFF/06-verification-return.patch"
git diff --exit-code HEAD --
```

The reverse patch above is the rollback. The successful run checked the clean tracked tree after reversal. Neither main branch was modified.
