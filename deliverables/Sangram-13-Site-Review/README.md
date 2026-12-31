# Sangram AI · Arena and public site review

See [pull request #30](https://github.com/Nickroy07/Sangram-Ai/pull/30). This review uses [the full source](https://github.com/quantumcoder-3000/Sangram-Ai/tree/236d896e0a8cfaaeaf27341d3eb46de2e26f2f14) based on [Nikhil’s Atlas branch](https://github.com/Nickroy07/Sangram-Ai/commit/0eeccb9feaa3f98b129a6131a5059ad149a3a32b). The review server and workflow stay in this fork.

## Test on Windows

[Download the local preview](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52964281542/artifacts/18329967027) from GitHub while signed in. Extract the archive, use Node 22 or later and open **Start-Sangram.cmd**. Keep the window open. It serves the compiled site on http://127.0.0.1:4197/home and stops with Ctrl+C. The artifact expires after 30 days.

On the homepage, use **See an example** to jump to Decision Lab. Try another assumption and watch the recommendation change. Choose **Test full capacity** to see the message while drafting. Choose **Try Arena** for the available state. Import sample text, inspect both fields, accept the example consent checkbox and submit. The local server uses fictitious data and one fixed answer. It does not store drafts or contact AI services. The checkbox reflects the production UI. Use public test text only. The preview resets on restart.

## Checks

Chrome tested the compiled production client over loopback on an isolated Linux runner. Windows launcher execution was not verified. The server and browser checks live beside this report. The database integration uses only an ephemeral local replica set.

[GitHub Actions run](https://github.com/quantumcoder-3000/Sangram-Ai/actions/runs/52964281542)

- 219 passed, 6 warnings in 31.27s

- ℹ pass 22

- Lint passed: parsed 107 frontend JS, JSX, and CSS files, no duplicate keys or JSX attributes.

- Chrome 159.0.8154.58

- PASS landing 320 below-fold lab, CTA, scenario, no battle posted

- PASS 320 guides motion chart LinkedIn both imports capacity race draft recovery empty result

- PASS landing 390 below-fold lab, CTA, scenario, no battle posted

- PASS 390 guides motion chart LinkedIn both imports capacity race draft recovery empty result

- PASS landing 768 below-fold lab, CTA, scenario, no battle posted

- PASS 768 guides motion chart LinkedIn both imports capacity race draft recovery empty result

- PASS landing 1024 below-fold lab, CTA, scenario, no battle posted

- PASS 1024 guides motion chart LinkedIn both imports capacity race draft recovery empty result

- PASS landing 1440 below-fold lab, CTA, scenario, no battle posted

- PASS browser PDF extraction and Escape focus

- PASS 1440 guides motion chart LinkedIn both imports capacity race draft recovery empty result

- SHA256 digest of uploaded artifact zip is 88cfd2f045ee60a7f625dcd45af83aa4bc9f52fe98140d7cfe8c519afc87498c

The authenticated preview check is advisory. Admission remains server enforced. An account can start one battle and the site can start four in any rolling 24 hours. Failed starts after admission count. A full run needs nine model requests. If the dispatch budget is short, the backend refuses before recording another battle. Rechecking availability makes zero creation requests. The browser covers an intervening 429, restoration after the check, one explicit submission, a missing final event, a disconnected stream and a completed record with no answer.

These are isolated browser and backend tests with simulated providers. No live inference, deploy, billing, owner data, authenticated LinkedIn session or hosted database was used. The study chart reports external results. The per-battle graph compares character counts only.

## Screenshots from Chrome

![Landing page on desktop](screens/home1440.jpg)

![Decision Lab below the first screen](screens/lab1440.jpg)

![Landing page on mobile](screens/home390.jpg)

![Decision Lab on mobile](screens/lab390.jpg)

![Full quota on mobile](screens/capacity390.jpg)

![Example recommendation on desktop](screens/answer1440.jpg)

![Features on desktop](screens/features1440.jpg)

![Example recommendation on mobile](screens/answer390.jpg)

![Features on mobile](screens/features390.jpg)

![Full quota on desktop](screens/capacity1440.jpg)
