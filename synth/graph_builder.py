"""Drives graph_seed.py purely by setting its control cells and ticking (see graph-seed.md). Written by Gemini."""
from graph_seed import build_seed


class GraphBuilder:
    """Drives the seed purely by setting control cells in net.ys and ticking."""
    PORTS = {'x': 0, 'z': 1, 'cp': 2, 'cn': 3}

    def __init__(self):
        self.net, self.ctrl, self.meta = build_seed()
        self.nodes = []      # vertex cell indices of spawned nodes
        self.tok_pos = None  # current shift-register token position

    def _set(self, **kw):
        for k, val in kw.items():
            self.net.ys[self.ctrl[k]] = val

    def _tick(self, n=1):
        self.net(ticks=n)

    def _select(self, idx):
        """Shift a single 1-token into node `idx` (0-indexed)."""
        # Clear any existing token
        self._set(hold=0, shift=0, tok_in=0); self._tick(1)
        # Load 1 into node 0 via tok_in
        self._set(hold=0, tok_in=1); self._tick(1)
        self._set(hold=1, tok_in=0); self._tick(1)
        # Shift forward `idx` times (2-phase shift: load tx, then latch tok)
        for _ in range(idx):
            self._set(hold=1, shift=1); self._tick(1)
            self._set(hold=0, shift=0); self._tick(1)
            self._set(hold=1, shift=0); self._tick(1)
        self.tok_pos = idx

    def spawn(self):
        """Spawn a new vertex node and append it to the shift register."""
        if self.nodes:
            self._select(len(self.nodes) - 1)
        v_idx = len(self.net.ys)  # first cell of T_cells is `v`
        # 1. Copy T
        self._set(cp=1); self._tick(1)
        self._set(cp=0); self._tick(1)
        # 2. Isolate T so only the new copy responds to drive_new
        self._set(u_ctrl=0); self._tick(1)
        self._set(drive_new=1); self._tick(2)
        # 3. Wire previous tail's tx (or tok_in for node 0) -> new node's tok
        if not self.nodes:
            self._set(hook_tin=1); self._tick(1)
        else:
            self._set(hook_tx=1); self._tick(1)
        self._set(hook_tok=1); self._tick(1)
        # Pulse M (port 0 = 'x')
        self._set(m_cn=1); self._tick(1)
        # Unhook before dropping m_cn so 1->0 is a no-op
        self._set(hook_tin=0, hook_tx=0, hook_tok=0); self._tick(1)
        self._set(m_cn=0); self._tick(1)
        # 4. Mark new node as born and re-link drive_new -> T.dn_in
        self._set(mark_born=1); self._tick(1)
        self._set(drive_new=0, mark_born=0); self._tick(2)
        self._set(u_ctrl=1); self._tick(1)
        self.nodes.append(v_idx)
        return len(self.nodes) - 1

    def connect(self, i, j, port='x'):
        """Create directed edge (v_i -> v_j) on `port` ('x', 'z', 'cp', or 'cn')."""
        assert i != j, "cells.py _cn cannot create self-loops (deduplicated inputs)"
        p = self.PORTS[port]
        # 1. Select node i and latch sel_A, then hook v_i -> M (ins[0])
        self._select(i)
        self._set(hold_A=1, latch_A=1); self._tick(1)
        self._set(latch_A=0, hook_A=1); self._tick(1)
        # 2. Select node j and hook v_j -> M (ins[1])
        self._select(j)
        self._set(hook_B=1); self._tick(1)
        # 3. Hook port bits p0, p1 -> M (ins[2], ins[3]) and fire M
        self._set(p0=p & 1, p1=(p >> 1) & 1, hook_p=1); self._tick(1)
        self._set(m_cn=1); self._tick(1)
        # 4. Unhook all inputs from M before dropping m_cn, then clear sel_A
        self._set(hook_A=0, hook_B=0, hook_p=0); self._tick(1)
        self._set(m_cn=0, hold_A=0); self._tick(1)


# --- Demo: build a 4-node graph purely via control-cell activations ---
if __name__ == '__main__':
    gb = GraphBuilder()
    for _ in range(4):
        gb.spawn()
    target = [(0, 1, 'x'), (1, 2, 'x'), (2, 3, 'z'), (3, 0, 'x'), (0, 2, 'cp')]
    for i, j, port in target:
        gb.connect(i, j, port)
    v = gb.nodes
    v_set = set(v)
    built = [(v.index(s), v.index(d), p) for s, d, p, _ in gb.net.edges if s in v_set and d in v_set]
    print("Spawned vertex cells:", v)
    print("Built graph edges:   ", built)
    assert built == target
