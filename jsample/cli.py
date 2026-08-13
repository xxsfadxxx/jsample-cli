"""Command line entry point for jsample."""

from __future__ import annotations

import argparse
from pathlib import Path

from jsample.core import SampleConfig, format_report, sample_file, split_rows, write_jsonl


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jsample",
        description="Sample JSONL rows with a fixed seed and report label balance.",
    )
    parser.add_argument("path", type=Path, help="input JSONL file")
    parser.add_argument("--n", type=int, default=500, help="rows to keep (default: 500)")
    parser.add_argument("--seed", type=int, default=42, help="sampling seed (default: 42)")
    parser.add_argument("--label-field", default="label", help="field used for the balance report")
    parser.add_argument("--split", type=float, default=0.0, help="validation fraction, e.g. 0.2")
    parser.add_argument("--out-dir", type=Path, default=None, help="write sampled rows here")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.path.exists():
        parser.error(f"input file not found: {args.path}")
    try:
        config = SampleConfig(
            n=args.n,
            seed=args.seed,
            label_field=args.label_field,
            split=args.split,
        )
    except ValueError as exc:
        parser.error(str(exc))
    result = sample_file(args.path, config)
    print(format_report(result, config))
    if args.out_dir is None:
        return 0
    if config.split > 0.0:
        train, val = split_rows(result.rows, config.split, config.seed)
        write_jsonl(args.out_dir / "train.jsonl", train)
        write_jsonl(args.out_dir / "val.jsonl", val)
    else:
        write_jsonl(args.out_dir / "sample.jsonl", result.rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
