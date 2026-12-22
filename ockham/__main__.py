"""Run from a checkout using python -m ockham."""
import argparse
import json
from pathlib import Path

from . import audition
from .cases import COUNTS, DATA, dataset
from .models import PINS, file_hash, provision, verify_model


def main():
    cli = argparse.ArgumentParser(prog="python -m ockham", description="OCKHAM-000A • THE AUDITION")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="verify the 1,000-case dataset and print pins")
    for name, help_text in [
        ("provision","online download of a pinned snapshot"),
        ("inspect","offline checkpoint integrity check"),
        ("run","record one offline first-response run"),
    ]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("role", choices=PINS)
        cmd.add_argument("--models", type=Path, default=Path(".models"))
        if name == "run":
            cmd.add_argument("out", type=Path)
            cmd.add_argument("--limit", type=int, default=1000)
            cmd.add_argument("--resume", action="store_true")
    commands.add_parser("verify",help="replay an offline receipt").add_argument("out",type=Path)
    commands.add_parser("compare",help="compare three full runs").add_argument("runs",type=Path,nargs=3)
    args = cli.parse_args()
    if args.command == "check":
        result = dict(cases=len(dataset()), sha256=file_hash(DATA), categories=COUNTS, pins=PINS)
    elif args.command in ("provision","inspect"):
        if args.command == "provision":
            provision(args.models, args.role)
        result = dict(role=args.role, lock=verify_model(args.models,args.role))
    elif args.command == "run":
        result = audition.run(args.out,args.models,args.role,args.limit,args.resume)
    elif args.command == "verify":
        result = audition.verify(args.out)[1]
    else:
        result = audition.compare(args.runs)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, ImportError) as error:
        raise SystemExit(f"Audition stopped: {error}")
