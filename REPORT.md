# Before and after

All numbers are medians of three runs of `tools/wifi_meter.py` from the same spot. Raw rows are in `wifi-results.csv`, and full console output is in `docs/experiments-run.txt` and `docs/secret-mission-run.txt`.

| Step | Desk download | Kept? |
|---|---|---|
| Before (factory state) | 12.1 Mbps | — |
| 1. 2.4 GHz radio mode b/g → All | 39.7 Mbps | **Kept.** Old value: `802.11b/g` |
| 2. 5 GHz Disabled → Enabled | 402.4 Mbps | **Kept.** Old value: `Disabled` |
| 3. 2.4 GHz channel 6 → Auto | 402.4 Mbps (no change) | **Reverted at the desk**, because the laptop was on 5 GHz there and the channel made no difference |

At the desk that's 12.1 → 402.4 Mbps from two settings. Every save was read back from the page and matched what I asked for.

## Then the bedroom (secret mission)

I reran the same test from the bedroom with the two kept changes in place. It came out at **21.9 Mbps**, so the bedroom still felt slow.

- With 5 GHz turned off the result was the same (33.8 vs 33.7 Mbps on the Auto channel). That means the laptop was already on 2.4 GHz in the bedroom. 5 GHz doesn't reach that room.
- Channel 6 → Auto in the bedroom took it from 21.9 to **33.7 Mbps**. That's a real configuration gain, but it only shows up where the laptop has to use 2.4 GHz. I had reverted this change based on the desk test, which was the wrong place to judge it, so I **put Auto back and kept it**. Old value: `6`.

**Conclusion:** the problem was mostly configuration. The router was stuck in legacy 2.4 GHz mode with 5 GHz off. What's left in the bedroom is coverage: 33.7 Mbps there against about 400 at the desk, and no setting brings 5 GHz through the walls. The next step would be moving the router or adding a mesh node or access point, not another setting.

## Final state (from `backups/055819-labnet-ax1800-config.json`)

5 GHz Enabled · 2.4 GHz mode All (b/g/n/ax) · 2.4 GHz channel Auto. Width and power are unchanged.

To roll everything back by hand, set radio mode to `802.11b/g`, 5 GHz to `Disabled` and the 2.4 GHz channel to `6`. Every change, with its old value, is in `docs/router-change-log.jsonl`.

## Honest caveats

- This is a lab, not my home network. The router is a mock admin page I wrote, and "Wi-Fi" is a veth link between two Linux network namespaces. The download server paces bytes at a rate my own model (`lab/radio_model.py`) works out from the settings and the location. I wrote that model before the experiments, so I knew its rules. The experiments check that the tools and process work; they aren't a blind test. `docs/lab-truth.md` spells the model out.
- `networkQuality` is a lab stand-in that measures download only. The real tool is macOS-only.
- The browser session is my own Playwright script driving headless Chromium. It isn't Claude Code with Chrome on a Mac.
