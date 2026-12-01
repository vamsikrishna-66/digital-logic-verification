# Digital Logic Design & Functional Verification

A combinational, parameterized SystemVerilog fixed-priority arbiter and a Python verification harness. Request bit 0 has highest priority. The grant is one-hot when any request is active and zero when all requests are idle. Lower-priority requests may starve under sustained contention.

## Run locally

Install Python 3.10+ and Icarus Verilog (both `iverilog` and `vvp` on PATH). Python dependencies are all from the standard library.

```sh
python3 verify.py --mutations
python3 -m unittest discover -s tests -v
python3 timing.py reports/clean.rpt
python3 timing.py reports/violations.rpt  # expected exit code 1
```

The harness compiles the SystemVerilog and compares each simulation result to a Python reference that isolates the least significant set bit. It exhaustively checks widths 1, 2, 4, and 8, then uses directed and reproducibly seeded vectors at width 16. Mutation checks compile and run three temporary RTL variants covering multiple grants, dropped bit-zero grants, and ignored bit-zero priority. A mutation counts as caught only when it compiles, runs, and produces an incorrect grant.

The timing checker reads sample OpenSTA-style path records, reports the minimum slack and identifies violating max-delay and min-delay paths. It returns 0 for a clean report, 1 for violations, and 2 if the report cannot be read or parsed. The fixtures are synthetic and illustrate the report format used by the checker.
