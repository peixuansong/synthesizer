"""Graph seed (written by Gemini, tested by Claude 2026-12-21): a fixed net that, driven only by a sequence of
control-cell values, grows any number of vertex cells and wires them with any wires i -> j (i != j) on any port.
See graph-seed.md for what was tested and the known caveats. graph_builder.py drives it."""
from cells import Net, new


def build_seed():
    """Construct the fixed seed network. Returns (net, ctrl, meta)."""
    net = Net()
    net.ys, net.inputs, net.outputs, net.edges = [], [], [], []

    def reg(v=0):
        """A 1-bit control cell that holds whatever value is written to net.ys[c]."""
        c = new(net, v)
        net._link(c, c, 'x')
        return c

    def buf(src, v=0):
        """1-tick buffer so flipping a control reg produces a clean 0->1 / 1->0 edge."""
        c = new(net, v)
        net._link(src, c, 'x')
        return c

    def and_cell(a, b):
        c = new(net, 0)
        t = net._term(c)
        net._link(a, c, 'x', t)
        net._link(b, c, 'x', t)
        return c

    # --- 1. Global control inputs (regs) ---
    ctrl = {
        'cp': reg(0),         # pulse to spawn a new node
        'u_ctrl': reg(1),     # 1 = drive_new linked to T.dn_in, 0 = unlinked
        'drive_new': reg(0),  # activates is_new on the brand-new copy only
        'mark_born': reg(0),  # latches born = 1 on the brand-new copy
        'tok_in': reg(0),     # shift-register input for node 0
        'hold': reg(1),       # 1 = hold shift register, 0 = accept shift
        'shift': reg(0),      # 1 = load tx from tok
        'hold_A': reg(0),     # 1 = hold sel_A latch
        'latch_A': reg(0),    # 1 = latch sel_A from tok
        'hook_A': reg(0),     # connect sel_A node's v -> M
        'hook_B': reg(0),     # connect tok node's v -> M
        'hook_tx': reg(0),    # connect tok node's tx -> M
        'hook_tok': reg(0),   # connect is_new node's tok -> M
        'hook_tin': reg(0),   # connect seed tok_in -> M (for node 0)
        'hook_p': reg(0),     # connect p0, p1 -> M
        'p0': reg(0),         # port bit 0
        'p1': reg(0),         # port bit 1
        'm_cn': reg(0),       # pulse to execute M's _cn
    }

    zero = new(net, 0)  # constant 0 (no x edges)

    # --- 2. Global router M and seed-side hooks ---
    M = new(net, 0)
    m_buf = buf(ctrl['m_cn'], 0)
    net._link(m_buf, M, 'cn')

    def seed_hook(src, enable_reg):
        h = new(net, 0)
        net._link(src, h, 'x')
        net._link(M, h, 'x')
        net._link(buf(enable_reg, 0), h, 'cn')
        return h

    seed_hook(ctrl['tok_in'], ctrl['hook_tin'])
    seed_hook(ctrl['p0'], ctrl['hook_p'])
    seed_hook(ctrl['p1'], ctrl['hook_p'])

    # --- 3. Template T (all cells wired into cp_T) ---
    v = new(net, 0)         # target graph vertex
    tok = new(net, 0)
    t = net._term(tok)
    net._link(tok, tok, 'x', t)
    net._link(ctrl['hold'], tok, 'x', t)
    tx = and_cell(tok, ctrl['shift'])
    sel_A = new(net, 0)
    t = net._term(sel_A)
    net._link(sel_A, sel_A, 'x', t)
    net._link(ctrl['hold_A'], sel_A, 'x', t)
    t = net._term(sel_A)
    net._link(tok, sel_A, 'x', t)
    net._link(ctrl['latch_A'], sel_A, 'x', t)
    born = new(net, 0)
    net._link(born, born, 'x')
    not_born = new(net, 1)
    net._link(zero, not_born, 'z')
    net._link(born, not_born, 'x')
    dn_in = new(net, 0)
    net._link(ctrl['drive_new'], dn_in, 'x')
    is_new = and_cell(dn_in, not_born)
    t = net._term(born)
    net._link(is_new, born, 'x', t)
    net._link(ctrl['mark_born'], born, 'x', t)
    g_v = new(net, 0)
    t = net._term(g_v)
    net._link(sel_A, g_v, 'x', t)
    net._link(ctrl['hook_A'], g_v, 'x', t)
    t = net._term(g_v)
    net._link(tok, g_v, 'x', t)
    net._link(ctrl['hook_B'], g_v, 'x', t)
    h_v = new(net, 0)
    net._link(v, h_v, 'x')    # internal edge -> ins[0] in copy
    net._link(M, h_v, 'x')    # external edge -> ins[1] in copy
    net._link(g_v, h_v, 'cn')
    g_tx = and_cell(tok, ctrl['hook_tx'])
    h_tx = new(net, 0)
    net._link(tx, h_tx, 'x')
    net._link(M, h_tx, 'x')
    net._link(g_tx, h_tx, 'cn')
    g_tok = and_cell(is_new, ctrl['hook_tok'])
    h_tok = new(net, 0)
    net._link(tok, h_tok, 'x')
    net._link(M, h_tok, 'x')
    net._link(g_tok, h_tok, 'cn')
    # --- 4. Copier cp_T and template-isolator U ---
    T_cells = [v, tok, tx, sel_A, born, not_born, dn_in, is_new, g_v, h_v, g_tx, h_tx, g_tok, h_tok]
    cp_T = new(net, 0)
    for c in T_cells:
        net._link(c, cp_T, 'x')
    net._link(buf(ctrl['cp'], 0), cp_T, 'cp')
    U = new(net, 0)
    net._link(ctrl['drive_new'], U, 'x')
    net._link(dn_in, U, 'x')
    net._link(buf(ctrl['u_ctrl'], 1), U, 'cn')
    return net, ctrl, {'T_size': len(T_cells), 'M': M, 'T': T_cells}

