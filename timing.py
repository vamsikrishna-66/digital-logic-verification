"""Check slack in an OpenSTA-style text report."""

import argparse
import re
import sys
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

SLACK = re.compile(
    r"\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[-+]?\d+)?)\s+slack\s+\((MET|VIOLATED)\)\s*",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TimingPath:
    startpoint: str
    endpoint: str
    check: str
    slack: Decimal
    status: str

    @property
    def violated(self):
        return self.slack < 0 or self.status == "VIOLATED"


def parse_report(report):
    paths = []
    fields = {}
    for line_number, line in enumerate(report.splitlines(), 1):
        label, _, value = line.strip().partition(":")
        if label == "Startpoint":
            if fields:
                raise ValueError(
                    f"line {line_number}: previous path has no slack result"
                )
            fields = {"Startpoint": value.strip()}
        elif label in ("Endpoint", "Path Type") and fields:
            fields[label] = value.strip()
        elif match := SLACK.fullmatch(line):
            if not all(
                fields.get(key) for key in ("Startpoint", "Endpoint", "Path Type")
            ):
                raise ValueError(
                    f"line {line_number}: slack result lacks path metadata"
                )
            slack, status = match.groups()
            paths.append(
                TimingPath(
                    fields["Startpoint"],
                    fields["Endpoint"],
                    fields["Path Type"],
                    Decimal(slack),
                    status.upper(),
                )
            )
            fields = {}
    if fields:
        raise ValueError("last timing path has no slack result")
    if not paths:
        raise ValueError("no timing paths found")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        paths = parse_report(args.report.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"Timing report error: {exc}", file=sys.stderr)
        return 2
    violations = [path for path in paths if path.violated]
    print(
        f"Paths: {len(paths)} | Violations: {len(violations)} | Worst slack: {min(p.slack for p in paths)}"
    )
    for path in violations:
        print(
            f"{path.check}: {path.startpoint} -> {path.endpoint} (slack {path.slack})"
        )
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
