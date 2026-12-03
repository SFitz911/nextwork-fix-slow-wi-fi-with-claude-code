# What the lab model does (written before the experiments; shown here for honesty)

`lab/radio_model.py` turns settings plus location into a rate. `router_app.py` paces the `/blob` download to that rate with one token bucket shared by all connections. This box's kernel has no traffic-control qdiscs, so the pacing lives in the app.

- The laptop uses 5 GHz when it's enabled and the location can hear it. The desk can; the bedroom can't.
- 2.4 GHz: 72 Mbps at 20 MHz (110 at 40 MHz). Legacy b/g mode caps it at 22. Each neighbouring AP on the channel costs 15% (channel 1: 1 AP, channel 6: 3, channel 11: 1; Auto picks the quietest). The bedroom gets ×0.55.
- 5 GHz: 120/220/400 Mbps for 20/40/80 MHz, and Auto = 400.
- Transmit power of 75% or 50% scales the rate by ×0.85 or ×0.7.
