# Sangram AI · Arena, History and Saved Answers

These patches extend the existing interface at [Nickroy07/Sangram-Ai 82890c4](https://github.com/Nickroy07/Sangram-Ai/tree/82890c496e8f75a42ed4f0af98a404ec2804801a). The private workspace routes still use the application's existing API client. Fictional profiles and sample data live only in the local preview and test harness.

## 10 · Review a decision

[Patch](10-workspace-quality.patch) · [Verification](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52309795988) · [Test record](evidence/10.json)

Open a decision from History, compare both sides of each round, and save the recommendation. Use **View saved answers** to go directly to the collection. Search again or press Escape to clear the search. Returning via the browser Back button restores the last filter for that list while the same workspace is mounted. Filters stay in memory. On narrow screens the status buttons become a native menu.

### Try it without a server

[Sangram-Offline.zip](Sangram-Offline.zip) contains **Open-Sangram.html**. Extract it and open the HTML file in Chrome. Choose the Friday launch question, review the final positions, then save the answer. The five examples are prewritten and reload resets changes. The file uses the patched screens with a sample picker and limited navigation. The regular Arena still has its original composer. No live models, requests, accounts or installs are needed.

[Desktop example picker](evidence/portable1440.jpg) · [Mobile example picker](evidence/portable390.jpg) · [Desktop recommendation](evidence/decision1440.jpg) · [Mobile recommendation](evidence/decision390.jpg)

[History](evidence/history390.jpg) and [Saved answers](evidence/saved390.jpg) show the larger simulated test data used by the pagination tests.

## 07 · Clear battle outcomes

[Patch](07-battle-start.patch) · [Checks](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52252049569) · [Results](evidence/07.json)

The composer used to describe nearly every unsuccessful request as a connection problem. It now distinguishes expired sign-in, provider hold, access restrictions, invalid drafts, quota and an uncertain result. The draft stays editable. Editing a submitted field clears the stale alert. The existing request ID is reused for an unchanged retry in the same mounted composer. A changed submission gets a new ID. Check History before starting again after a reload.

Chrome simulated a provider hold, invalid selection, quota and loss of confirmation after acceptance. Five explicit attempts mapped to one simulated debate, with two messages in each of four rounds. The test checked that swapping model order changed the request ID. It did not send a live prompt.

## 08 · Find older battles

The first History request loads 50 summaries. Load more retrieves the next page. A search term or status filter continues through the account's remaining pages, merging by ID. The browser does the filtering. A failed page preserves previous results, reports an incomplete list and offers a retry. No search term is added to the URL. With a large history, filtering can require multiple requests and additional browser memory.

[Patch](08-history.patch) · [Checks](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52252431887) · [Results](evidence/08.json)

The test followed a newly completed battle into History, then loaded a separate collection of 53 fictional battles. An injected 503 on page two left the search retryable. The case-insensitive search found the oldest battle, the status filter excluded it when appropriate, and reopening the battle made zero creation requests.

## 09 · Keep and manage answers

[Patch](09-saved-answers.patch) · [Combined checks](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52253030942) · [Results](evidence/09.json)

Saved Answers uses the page loader from Task 8. It searches questions, answers and model names. The copy button waits for clipboard confirmation. A failed copy gives manual instructions. Removing an answer requires confirmation and a matching success response. A failed removal keeps the dialog available for retry. Success restarts paging to avoid skipping a record after offsets shift.

The browser saved a completed answer and opened its debate. It searched 53 saved examples, tested denied and successful clipboard writes with a stub, cancelled removal without sending a request and retried after a simulated failure. The test checked that 52 records remained and that the source debate could still be opened.

The [first test run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52252861780) used the word “courtyard” shared by every example answer. The [passing run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52253030942) used “Courtyard archive”, unique to the oldest title. The product patch stayed unchanged.

## Optional local server for signup and battle creation

[Download the combined Windows preview](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52309795988/artifacts/18056396821) while signed in to GitHub. The Actions artifact has 30-day retention. It contains the compiled UI and launcher. The preview source folder alone needs a compiled dist folder.

Extract the complete archive. Close the older Task 6 preview if it still occupies port 4196. With Node.js 22 or 24 installed, double-click **Start-Sangram.cmd** on Windows, or run **node preview.mjs** from that directory. Keep the terminal open. Stop with Ctrl+C.

| Local link | What to check |
| --- | --- |
| [Arena](http://127.0.0.1:4196/task-7) | Start the sample debate, review four rounds, save the answer, then use the sidebar to revisit History and Saved Answers. |
| [History](http://127.0.0.1:4196/task-8) | Search for **Courtyard archive** to find the oldest of five examples. Change the status filter and reopen it. |
| [Saved Answers](http://127.0.0.1:4196/task-9) | Search for **Courtyard archive**. Copy a fictional answer, cancel a removal, then confirm removal and check History. |
| [Original entry](http://127.0.0.1:4196/) | Inspect the original sign-in screen. Follow the [Task 6 guide](../Sangram-06-Verification-Return/README.md) for the simulated onboarding route. |

Each task shortcut resets the in-memory demo across tabs. Use the sidebar to retain changes. The local server binds to 127.0.0.1. All prompts play the same clearly labelled fictional library example. Do not enter personal information. The sample never calls providers. It has no production sign-in, database or billing.

## Apply and reverse

Use a clean disposable copy at the pinned upstream commit. Set HANDOFF to the absolute path of this folder inside the personal checkout. Use the relative paths below only from the upstream repository root. Apply in order. Task 9 imports the shared hook from Task 8.

```bash
set -eu
test "$(git rev-parse HEAD)" = 82890c496e8f75a42ed4f0af98a404ec2804801a
for patch in "$HANDOFF/../Sangram-06-Verification-Return/06-verification-return.patch" "$HANDOFF"/[0-9][0-9]-*.patch; do
  git apply --check "$patch"
  git apply "$patch"
done
(cd frontend && npm ci --no-audit --no-fund && npm test && npm run build)
```

To roll back unchanged patches, use git apply -R for 10, 09, 08, 07 and then 06 if needed. The [workflow](../../.github/workflows/original-arena.yml) performs a reverse check on the disposable checkout. It also runs [browser checks](../../qa/original-arena/workspace.mjs) and the existing independent replay suite.

The combined run used Chrome on Linux at widths of 320, 390, 768, 1024 and 1440 CSS pixels. The tests exercise real frontend components with simulated API responses. They do not verify a physical phone, the Windows launcher, assistive technology, live backend delivery, billing or AI quality. No main branch or deployment was changed.
