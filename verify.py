"""Compare RTL simulation to a Python model and run mutation checks."""

import argparse
import os
import random
import re
import shlex
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
RTL = ROOT / "rtl/fixed_priority_arbiter.sv"
TESTBENCH = ROOT / "tests/arbiter_tb.sv"
PRIORITY_RULE = "request[bit_index] && !(|request[bit_index-1:0])"
MUTATIONS = {
    "grant_every_request": (PRIORITY_RULE, "request[bit_index]"),
    "drop_request_zero": ("assign grant[0] = request[0];", "assign grant[0] = 1'b0;"),
    "ignore_request_zero_priority": (
        PRIORITY_RULE,
        "request[bit_index] && !(|(request & ((1 << bit_index) - 2)))",
    ),
}


def reference(request):
    return request & -request


def vectors(width):
    if width <= 8:
        return list(range(1 << width))
    rng = random.Random(42)
    mask = (1 << width) - 1
    return sorted(
        {
            0,
            mask,
            *(1 << bit for bit in range(width)),
            *(rng.getrandbits(width) for _ in range(512)),
        }
    )


def run(command):
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=30, check=False
    )
    if result.returncode:
        raise RuntimeError(
            f"{shlex.join(command)} failed:\n{result.stdout}{result.stderr}"
        )
    return result.stdout


def simulate(rtl, width, directory):
    requests = vectors(width)
    vector_file = directory / "requests.hex"
    vector_file.write_text(
        "".join(f"{request:x}\n" for request in requests), encoding="ascii"
    )
    image = directory / "arbiter.vvp"
    compiler = shlex.split(os.environ.get("IVERILOG", "iverilog"))
    simulator = shlex.split(os.environ.get("VVP", "vvp"))
    run(
        [
            *compiler,
            "-g2012",
            "-s",
            "arbiter_tb",
            f"-Parbiter_tb.WIDTH={width}",
            "-o",
            str(image),
            str(rtl),
            str(TESTBENCH),
        ]
    )
    output = run([*simulator, str(image), f"+vectors={vector_file}"])
    rows = [
        line.split()[1:] for line in output.splitlines() if line.startswith("VECTOR ")
    ]
    if len(rows) != len(requests):
        raise RuntimeError(
            f"Expected {len(requests)} simulation rows, found {len(rows)}"
        )

    mismatches = []
    for request, row in zip(requests, rows):
        if len(row) != 2 or int(row[0], 16) != request:
            raise RuntimeError(
                f"Unexpected simulation row for request 0x{request:x}: {row}"
            )
        expected = reference(request)
        grant = row[1]
        if not re.fullmatch(r"[0-9a-fA-F]+", grant) or int(grant, 16) != expected:
            mismatches.append(
                f"request=0x{request:x} expected=0x{expected:x} actual=0x{grant}"
            )
    return len(requests), mismatches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mutations",
        action="store_true",
        help="Verify that injected bugs are detected",
    )
    args = parser.parse_args()
    with TemporaryDirectory(dir=ROOT) as temporary:
        directory = Path(temporary)
        for width in (1, 2, 4, 8, 16):
            count, mismatches = simulate(RTL, width, directory)
            if mismatches:
                raise RuntimeError(
                    f"WIDTH={width}: {len(mismatches)} mismatches. First: {mismatches[0]}"
                )
            print(f"PASS WIDTH={width}: {count} vectors")

        if args.mutations:
            source = RTL.read_text(encoding="utf-8")
            for name, (original, replacement) in MUTATIONS.items():
                if source.count(original) != 1:
                    raise RuntimeError(
                        f"Mutation {name} no longer matches the RTL exactly once"
                    )
                mutant = directory / f"{name}.sv"
                mutant.write_text(
                    source.replace(original, replacement, 1), encoding="utf-8"
                )
                count, mismatches = simulate(mutant, 4, directory)
                if not mismatches:
                    raise RuntimeError(f"Mutation survived: {name}")
                print(
                    f"CAUGHT {name}: {len(mismatches)}/{count} vectors. First: {mismatches[0]}"
                )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"Verification error: {exc}", file=sys.stderr)
        raise SystemExit(1) from None
