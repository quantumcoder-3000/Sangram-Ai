# Original Arena regression

This standalone browser check protects the entry path in [Sangram AI at 82890c4](https://github.com/Nickroy07/Sangram-Ai/tree/82890c496e8f75a42ed4f0af98a404ec2804801a). The public homepage belongs at `/home`. Opening `/` must show the original **Different minds. One arena.** headline and sign-in form even with delivery paused.

## Verified on 28 December 2026

[Passing run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52250066573) · [Test revision](https://github.com/quantumcoder-3000/Sangram-Ai/commit/1d9276432b38b680da0eda3b45ce3862817c558a) · [Sanitized results and per-round IDs](results.json)

- 15 of 15 frontend tests passed. The production build and source integrity check passed.
- Chrome 159 passed at 320 × 640, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900 CSS pixels. The drawer checks ran at the first three widths.
- 15 of 15 replay cases passed, including burst delivery, disconnect, duplicate events, navigation and four individual round checks. Zero battle creation requests and zero unrecognized replay requests.
- The [first run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52249855583) matched the header’s Open Arena link. The corrected test selects Start a debate inside the hero section. No application fix was needed.

These results cover a local Chrome production build with synthetic API responses and a separate mock replay suite. They do not establish real authentication, delivery, live provider readiness, physical device behavior or human accessibility approval. No deployment was made.

## What the test covers

1. Load the production frontend build with a fictional, signed-out profile. Check the original heading and visible email, password and submit controls.
2. Follow **Explore Sangram** to the marketing page. Run the entry check on this page as a negative control. It must reject the page. Follow **Start a debate** and check the signed-out redirect to the original login.
3. Load a fictional verified profile from the loopback fixture. Verify a paused catalog keeps **Start battle** disabled with a valid draft. Repeat with two fixture models and two perspectives, checking both model selections and the original question and context. Swap models and confirm both perspectives follow their model while the question stays intact. Never submit the draft.
4. At widths up to 900 pixels, open the navigation drawer and check focus on Close. Press Escape and check focus returns to the menu button. Check page width at entry and in both Arena states.
5. Reject non-GET calls and unknown API paths in the entry fixture. Separately run the project's existing replay suite, which simulates saving an answer in memory.

## Reproduce

Use clean checkouts of the pinned source and this QA branch. Use Node 24 with Chrome and matching ChromeDriver on PATH. Use a disposable runner without secrets or live services. Dependency installation requires registry access.

```bash
set -eu
# Start in this QA checkout with the pinned source in ./source.
qa="$PWD/qa/original-arena"
cd source/frontend
test "$(git rev-parse HEAD)" = 82890c496e8f75a42ed4f0af98a404ec2804801a
npm ci --no-audit --no-fund
npm test
npm run build
node "$qa/entry.mjs"
REPLAY_OUT="$(mktemp -d)" node .smoke/replay.test.mjs
git diff --exit-code HEAD --
```

The workflow runs on changes to the check or its workflow on the personal QA branch only. It has read-only repository permissions. Neither repository's main branch is updated. Skipping this check requires no product rollback.
