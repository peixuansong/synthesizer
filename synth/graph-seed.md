# Graph seed: any net from a seed plus an input sequence (2026-12-21)

Claim (PEIXUAN): starting from one fixed seed net, a sequence of control-cell values can construct any net
of vertex cells: any number of cells, any wires i -> j on any port (x, z, cp, cn). Uses cells.py unchanged.

Files: graph_seed.py (the seed, written by Gemini), graph_builder.py (drives it: spawn() adds a vertex,
connect(i, j, port) adds a wire; run `python graph_builder.py` for the demo).

## How it works
- Each vertex comes with 14 control cells (template T), copied by cp_T on each spawn.
- A born flag + isolator U make only the newest copy respond, so it joins a chain (shift register).
- A single 1 token is shifted i steps to pick vertex i; picked cells hook into the router M, whose cn
  links input 0 -> input 1 at the port coded by p0, p1; then they unhook.

## Evidence
- Tests (Claude, throwaway copy): demo 5 wires exact; random graphs with 3, 5, 8, 12 vertices (x wires)
  and 30 random 6-vertex graphs with mixed ports all built exactly; no control wire feeds a vertex cell.
- No size cap in the design: every spawn copies the same template and extends the chain.
- Shown by tests up to 12 vertices plus this argument; not a formal proof.

## Known caveats
1. The built graph runs while being built: its own cp / cn wires can fire mid-build (1 of 30 runs made 26
   extra cells; the target wires still matched).
2. The sequence comes from Python outside the net (18 control bits); nothing in the net makes it.
3. No self-wires, and every link opens a new term: vertices are OR / NOR of inputs, no AND terms
   (proposed fix: notes/visuals/cn-join-self.png).
4. Picking vertex i takes i shifts: cost grows with vertices x wires, not O(N).
5. 14 control cells per vertex stay forever; nothing removes them.
6. Relies on wire-list order in cells.py to pick cn's inputs 0 and 1 (internal wires before outside ones).
