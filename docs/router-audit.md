# Router audit (lab "LabNet AX1800")

I logged in through a headless browser (`tools/router_session.mjs audit`) and saved the config export before changing anything: `backups/055550-labnet-ax1800-config.json`. Screenshot: `screenshots/settings-055550.png`. File names carry UTC times, so 05:55:50 UTC is 23:55:50 CT on 2 Dec.

| Area | What it was set to | My read |
|---|---|---|
| Bands | 5 GHz **Disabled** | Everything is forced onto 2.4 GHz, which is the slower and more crowded band. |
| 2.4 GHz radio mode | **802.11b/g** | Legacy-only mode. It shuts off 802.11n/ax, which caps the link at old 54 Mbps-class rates. This looks like the biggest single limit. |
| 2.4 GHz channel | **6**, fixed | Channel 6 is usually the busiest of 1/6/11. Auto lets the router move off it. |
| Channel width | 2.4 GHz 20 MHz; 5 GHz Auto | 20 MHz is the right call on 2.4 GHz, so I left it alone. |
| Transmit power | 100% | Already at maximum, so nothing to gain. |

The page also shows SSID, security and firmware as read-only. I didn't touch them, and the lab blocks reboot and reset.

## What I proposed (three at most, each low risk and one click to undo)

1. Set 2.4 GHz radio mode to **All (b/g/n/ax)**. To undo, set it back to 802.11b/g.
2. **Enable** the 5 GHz band. To undo, disable it.
3. Set the 2.4 GHz channel to **Auto**. To undo, set it back to 6.

Rule for each one: change one setting, read the value back from the page, take three measurements, and keep the change only if the median moves.
