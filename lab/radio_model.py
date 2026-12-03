"""Lab Wi-Fi physics stand-in (the hidden "truth" of the lab). Turns router settings + where the laptop is into a link rate,
then writes it to link.json, which the router's download server uses to pace real bytes on the wire
(the box kernel has no tc qdiscs, so shaping is done in the app with a shared token bucket).

Rules (deliberately simple, documented in docs/lab-truth.md after the experiments):
  * The laptop joins 5 GHz when 5 GHz is enabled and the location's 5 GHz signal is usable; otherwise 2.4 GHz.
  * 2.4 GHz: 20 MHz = 72 Mbps PHY share, 40 MHz = 110; radio mode "802.11b/g" caps at 22; "802.11b/g/n" or "All" no cap.
    Each other AP on the same 2.4 GHz channel costs 15 %. "Auto" picks the least-busy of 1/6/11.
  * 5 GHz: 20 MHz = 120, 40 = 220, 80 = 400, Auto = 400.
  * Transmit power below 100 % scales the result (50 % -> x0.7).
  * Locations: desk (good on both bands), bedroom (5 GHz unusable through two walls; 2.4 GHz at x0.55).
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
NEIGHBOURS = {1: 1, 6: 3, 11: 1}   # other APs per 2.4 GHz channel (lab scan)
LOCATIONS = {"desk": {"5ghz_ok": True, "g24": 1.0, "g5": 1.0}, "bedroom": {"5ghz_ok": False, "g24": 0.55, "g5": 0.0}}

def rate(state, location):
    loc = LOCATIONS[location]
    power = {"100%": 1.0, "75%": 0.85, "50%": 0.7}[state["tx_power"]]
    if state["band_5ghz"] == "Enabled" and loc["5ghz_ok"]:
        width = {"20 MHz": 120, "40 MHz": 220, "80 MHz": 400, "Auto": 400}[state["width_5ghz"]]
        return "5 GHz", round(width * loc["g5"] * power, 1)
    base = {"20 MHz": 72, "40 MHz": 110}[state["width_24ghz"]]
    if state["mode_24ghz"] == "802.11b/g":
        base = min(base, 22)
    ch = state["channel_24ghz"]
    ch = min(NEIGHBOURS, key=NEIGHBOURS.get) if ch == "Auto" else int(ch)
    base *= (1 - 0.15 * NEIGHBOURS[ch])
    return "2.4 GHz", round(base * loc["g24"] * power, 1)

def apply():
    state = json.loads((HERE / "router_state.json").read_text())
    location = (HERE / "location").read_text().strip()
    band, mbps = rate(state, location)
    (HERE / "link.json").write_text(json.dumps({"band": band, "shaped_mbps": mbps, "location": location}))
    return band, mbps

if __name__ == "__main__":
    print(apply())
