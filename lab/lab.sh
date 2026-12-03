#!/usr/bin/env bash
# Wi-Fi lab: namespaces nwwr (router, 192.168.60.1) and nwwc (laptop, 192.168.60.2) joined by a veth whose router side
# carries downloads paced by router_app.py at the rate lab/radio_model.py computes. Needs sudo for ip netns.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ME="$(id -un)"
up() {
  mkdir -p ~/.nw-wifi; [ -f ~/.nw-wifi/router-password ] || (umask 077; python3 -c "import secrets;print(secrets.token_urlsafe(12))" > ~/.nw-wifi/router-password)
  sudo ip netns add nwwr; sudo ip netns add nwwc
  sudo ip link add nw-wr type veth peer name nw-wc
  sudo ip link set nw-wr netns nwwr; sudo ip link set nw-wc netns nwwc
  sudo ip -n nwwr addr add 192.168.60.1/24 dev nw-wr; sudo ip -n nwwc addr add 192.168.60.2/24 dev nw-wc
  for ns in nwwr nwwc; do sudo ip -n $ns link set lo up; done
  sudo ip -n nwwr link set nw-wr up; sudo ip -n nwwc link set nw-wc up
  sudo ip -n nwwc route add default via 192.168.60.1
  sudo ip netns exec nwwr sysctl -qw net.ipv4.ip_unprivileged_port_start=0
  [ -f "$HERE/router_state.json" ] || cp "$HERE/router_state.factory.json" "$HERE/router_state.json"
  [ -f "$HERE/location" ] || echo desk > "$HERE/location"
  start
}
start() { (cd "$HERE" && sudo ip netns exec nwwr sudo -u "$ME" HOME="$HOME" nohup python3 router_app.py > router.log 2>&1 &); sleep 1.5; cat "$HERE/router.log"; }
stop() { sudo pkill -f "python3 router_app.py" || true; while pgrep -f "python3 router_app.py" >/dev/null; do sleep 0.2; done; }
down() { stop; sudo ip netns del nwwr 2>/dev/null || true; sudo ip netns del nwwc 2>/dev/null || true; }
location() { echo "$1" > "$HERE/location"; (cd "$HERE" && python3 radio_model.py); }
run() { sudo ip netns exec nwwc sudo -u "$ME" env PATH="$HERE/fakebin:$PATH" HOME="$HOME" "$@"; }
case "${1:-}" in
  up) up;; down) down;; restart) stop; start;; location) location "$2";; run) shift; run "$@";;
  *) echo "usage: lab.sh up|down|restart|location desk|bedroom|run <cmd...>"; exit 2;;
esac
