"""Lay out the W-Bus module on a perfboard (isolated pads, 2.54 mm pitch).

Parts are placed by hand below; the wiring on the solder side is routed
automatically (Lee/BFS on the hole grid) from the nets in design.py, so the
perfboard is electrically the same circuit as the PCB. Each hole carries at
most one net; the result is checked before anything is written.

Writes perfboard/layout.json (parts, wires, nets) for the drawing page.
"""
import collections
import heapq
import json
import os
import random
from design import PARTS

W, H = 30, 24  # holes: columns x 0..29, rows y 0..23  (about 7.6 x 6.1 cm)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "perfboard")

NETS = {ref: pins for ref, _l, _v, _f, _m, pins, _s, _p in PARTS}

# Through-hole parts: ref -> (label, value, [(design pin, x, y), ...], kind)
# Coordinates are holes seen from the component side.
def row(x0, y, pins, step=1):
    return [(p, x0 + i * step, y) for i, p in enumerate(pins)]

def dip(x0, y_top, n):
    """DIP adapter, pin 1 bottom-left, seen from the component side."""
    h = n // 2
    bottom = [(str(i + 1), x0 + i, y_top + 3) for i in range(h)]
    top = [(str(n - i), x0 + i, y_top) for i in range(h)]
    return bottom + top

def dip_rot(x0, y_top, n):
    """DIP adapter turned 180 degrees: pin 1 top-right."""
    h = n // 2
    top = [(str(i + 1), x0 + h - 1 - i, y_top) for i in range(h)]
    bottom = [(str(h + 1 + i), x0 + i, y_top + 3) for i in range(h)]
    return top + bottom

PLACE = {
    "J1": ("J1", "borne 5,08", row(1, 3, ["1", "2", "3", "4"], 2), "term", "v"),
    "F1": ("F1", "PTC 1,1 A", [("1", 4, 2), ("2", 6, 2)], "ptc", "h"),
    "D1": ("D1", "1N5819", [("2", 8, 2), ("1", 12, 2)], "diode", "h"),
    "D2": ("D2", "P6KE24A", [("1", 4, 5), ("2", 9, 5)], "diode", "h"),
    "C1": ("C1", "100n", [("1", 14, 4), ("2", 14, 6)], "cap", "v"),
    "U2": ("U2", "LM2936Z-3.3", [("3", 17, 4), ("2", 18, 4), ("1", 19, 4)], "to92", "h"),
    "C4": ("C4", "47µ", [("1", 22, 4), ("2", 22, 5)], "ecap", "v"),
    "C2": ("C2", "100n", [("1", 24, 4), ("2", 24, 6)], "cap", "v"),
    "R1": ("R1", "47k", [("1", 4, 9), ("2", 8, 9)], "res", "h"),
    "R2": ("R2", "100k", [("1", 10, 9), ("2", 10, 13)], "res", "v"),
    "Q1": ("Q1", "BC547B", [("3", 12, 9), ("1", 13, 9), ("2", 14, 9)], "to92", "h"),
    "R3": ("R3", "100k", [("1", 17, 8), ("2", 17, 12)], "res", "v"),
    "C6": ("C6", "100n", [("1", 15, 12), ("2", 13, 12)], "cap", "h"),
    "U3": ("U3", "L9637D", dip_rot(4, 15, 8), "dip", "h"),
    "C3": ("C3", "100n", [("1", 3, 13), ("2", 5, 13)], "cap", "h"),
    "C5": ("C5", "100n", [("1", 8, 20), ("2", 10, 20)], "cap", "h"),
    "D3": ("D3", "P6KE24CA", [("1", 1, 12), ("2", 1, 17)], "diode", "v"),
    "U1": ("U1", "ATtiny1624", dip_rot(14, 15, 14), "dip", "h"),
    "R4": ("R4", "1k", [("1", 21, 11), ("2", 25, 11)], "res", "h"),
    "D4": ("D4", "LED", [("2", 26, 9), ("1", 27, 9)], "led", "h"),
    "J2": ("J2", "mamă 1×6", row(28, 13, ["1", "2", "3", "4", "5", "6"]), "hdr_v", "v"),
    "R5": ("R5", "1k", [("1", 21, 23), ("2", 25, 23)], "res", "h"),
    "R6": ("R6", "1k", [("1", 21, 21), ("2", 25, 21)], "res", "h"),
    "R7": ("R7", "1k", [("1", 21, 19), ("2", 25, 19)], "res", "h"),
    "J3": ("J3", "UPDI", row(13, 22, ["1", "2", "3"]), "hdr", "h"),
}
# J1 and J2 run downwards
PLACE["J1"] = ("J1", "borne 5,08", [(p, 1, 3 + 2 * i) for i, p in enumerate(["1", "2", "3", "4"])], "term", "v")
PLACE["J2"] = ("J2", "mamă 1×6", [(p, 28, 13 + i) for i, p in enumerate(["1", "2", "3", "4", "5", "6"])], "hdr", "v")

TRIES = 3000
ORDER = ["K_RX", "K_TX", "KVCC", "UPDI", "LED_MCU", "LED_A", "EXT_TX_MCU", "EXT_RX_MCU",
         "EXT_WAKE_MCU", "EXT_TX", "EXT_RX", "EXT_WAKE", "IN_SW", "Q_B", "IN_MCU", "WBUS",
         "VIN", "VIN_F", "VBAT", "+3V3", "GND"]


def main():
    owner = {}           # (x, y) -> net or "NC:ref.pin"
    pads = []            # (ref, pin, x, y, net)
    for ref, (_lab, _val, pins, _k, _o) in PLACE.items():
        for pin, x, y in pins:
            assert 0 <= x < W and 0 <= y < H, (ref, pin, x, y)
            net = NETS[ref].get(pin) or f"NC:{ref}.{pin}"
            assert (x, y) not in owner, f"hole {(x, y)} used twice ({ref}.{pin})"
            owner[(x, y)] = net
            pads.append((ref, pin, x, y, net))
    by_net = collections.defaultdict(list)
    for ref, pin, x, y, net in pads:
        if not net.startswith("NC:"):
            by_net[net].append((x, y))
    missing = set(by_net) - set(ORDER)
    assert not missing, missing

    best = None
    rng = random.Random(1)
    orders = [ORDER] + [rng.sample(ORDER, len(ORDER)) for _ in range(TRIES)]
    for order in orders:
        res = solve(order, by_net, dict(owner))
        score = (len(res[1]), sum(len(p) - 1 for _, p in res[0]))
        if best is None or score < best[0]:
            best = (score, res)
    wires, jumpers = best[1]

    check(pads, wires, jumpers)
    for net, a, b in jumpers:
        print("jumper", net, a, b)
    os.makedirs(OUT, exist_ok=True)
    data = {
        "W": W, "H": H,
        "parts": [{"ref": ref, "label": lab, "value": val, "kind": k, "orient": o,
                   "pins": [{"pin": p, "x": x, "y": y, "net": NETS[ref].get(p, "")} for p, x, y in pins]}
                  for ref, (lab, val, pins, k, o) in PLACE.items()],
        "wires": [{"net": n, "pts": pts} for n, pts in wires],
        "jumpers": [{"net": n, "a": a, "b": b} for n, a, b in jumpers],
    }
    with open(os.path.join(OUT, "layout.json"), "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"routed {len(wires)} wires, {sum(len(p) - 1 for _, p in wires)} segments")


def solve(order, by_net, owner):
    wires = []           # (net, [(x, y), ...]) polyline on the solder side
    jumpers = []         # (net, a, b) insulated wire on the component side
    for net in order:
        targets = list(by_net[net])
        tree = {targets.pop(0)}
        while targets:
            path = route(tree, set(targets), net, owner)
            if path is None:
                # No free path on the solder side: bridge the closest pin to the
                # net with an insulated wire on the component side.
                t, c = min(((t, c) for t in targets for c in tree),
                           key=lambda tc: abs(tc[0][0] - tc[1][0]) + abs(tc[0][1] - tc[1][1]))
                jumpers.append((net, t, c))
                tree.add(t)
            else:
                for p in path:
                    owner[p] = net
                    tree.add(p)
                wires.append((net, simplify(path)))
            targets = [t for t in targets if t not in tree]
    return wires, jumpers


def route(tree, targets, net, owner):
    """Cheapest path from any target to the tree, avoiding other nets' holes."""
    start = list(targets)
    dist, prev = {}, {}
    heap = []
    for s in start:
        dist[(s, None)] = 0
        heapq.heappush(heap, (0, s, None))
    while heap:
        d, p, came = heapq.heappop(heap)
        if p in tree:
            path, key = [p], (p, came)
            while key in prev:
                key = prev[key]
                path.append(key[0])
            return path[::-1]
        if dist.get((p, came), 1e9) < d:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (p[0] + dx, p[1] + dy)
            if not (0 <= q[0] < W and 0 <= q[1] < H):
                continue
            o = owner.get(q)
            if o is not None and o != net:
                continue
            nd = d + 1 + (3 if came and came != (dx, dy) else 0)
            if nd < dist.get((q, (dx, dy)), 1e9):
                dist[(q, (dx, dy))] = nd
                prev[(q, (dx, dy))] = (p, came)
                heapq.heappush(heap, (nd, q, (dx, dy)))
    return None


def simplify(path):
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    out.append(path[-1])
    return out


def check(pads, wires, jumpers):
    """Independent check: rebuild connectivity from holes and wires."""
    cell = {}
    for net, pts in wires:
        for a, b in zip(pts, pts[1:]):
            xs = range(min(a[0], b[0]), max(a[0], b[0]) + 1)
            ys = range(min(a[1], b[1]), max(a[1], b[1]) + 1)
            for x in xs:
                for y in ys:
                    assert cell.get((x, y), net) == net, f"short at {(x, y)}"
                    cell[(x, y)] = net
    for ref, pin, x, y, net in pads:
        if net.startswith("NC:"):
            assert (x, y) not in cell, f"{ref}.{pin} (unused) touches a wire"
        elif (x, y) in cell:
            assert cell[(x, y)] == net, f"{ref}.{pin} on wrong net"
    # every net is one connected group
    pins_by_net = collections.defaultdict(list)
    for ref, pin, x, y, net in pads:
        if not net.startswith("NC:"):
            pins_by_net[net].append((x, y))
    for net, pts in pins_by_net.items():
        # graph: wire segments plus jumpers, nodes are holes
        adj = collections.defaultdict(set)
        for n, wpts in wires:
            if n != net:
                continue
            for a, b in zip(wpts, wpts[1:]):
                xs = range(min(a[0], b[0]), max(a[0], b[0]) + 1)
                ys = range(min(a[1], b[1]), max(a[1], b[1]) + 1)
                run = [(x, y) for x in xs for y in ys]
                for u, v in zip(run, run[1:]):
                    adj[u].add(v)
                    adj[v].add(u)
        for n, a, b in jumpers:
            if n == net:
                adj[a].add(b)
                adj[b].add(a)
        seen, todo = set(), [pts[0]]
        while todo:
            c = todo.pop()
            if c not in seen:
                seen.add(c)
                todo.extend(adj[c])
        assert all(p in seen for p in pts), f"net {net} not fully connected"


if __name__ == "__main__":
    main()
