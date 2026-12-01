"""Print a capacity and cost estimate. Change any assumption on the command line.

Example: python -m scripts.capacity --users 100000 --cache-hit-share 0.3
"""

import argparse
from dataclasses import asdict, fields, replace

from app.capacity import Load, estimate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for item in fields(Load):
        parser.add_argument("--" + item.name.replace("_", "-"), type=type(item.default))
    given = {k: v for k, v in vars(parser.parse_args()).items() if v is not None}
    load = replace(Load(), **given)
    print("Assumptions:", ", ".join(f"{k}={v}" for k, v in asdict(load).items()))
    for name, value in estimate(load).items():
        print(f"  {name:24} {value:>14,.2f}")


if __name__ == "__main__":
    main()
