# jsample-cli

Pulls a reproducible sample out of a JSONL dataset before committing to a full
training run. Sampling is a single pass reservoir, so the input file is never
loaded into memory in full.

## What it does

- Reads one JSON object per line and skips blank lines, malformed JSON, and
  lines whose top-level value is not an object.
- Keeps at most `--n` rows with a seeded reservoir, so the same seed against
  the same file always returns the same rows in the same order.
- Prints a label balance report keyed on `--label-field` (default `label`).
- Optionally writes a `--split` fraction of the sample to `val.jsonl` and the
  remainder to `train.jsonl`.

## Usage

```
jsample data.jsonl --n 500 --seed 42
```

Output:

```
seen: 12000
kept: 500
skipped: 3
seed: 42
labels:
  negative: 251 (50.2%)
  positive: 249 (49.8%)
```

Write files instead of printing only:

```
jsample data.jsonl --n 800 --seed 7 --split 0.2 --out-dir ./sample
```

## Edge cases

- `--n 0` keeps nothing but still reports how many rows were seen.
- A split of `0.0` writes one `sample.jsonl`; anything above `0.0` writes
  `train.jsonl` and `val.jsonl`.
- Duplicate rows are kept as-is; dedupe upstream if that matters.
- Reservoir outcomes depend on input order, so sort the file first if you need
  a sample that stays stable across reshuffles.

## Tests

```
python -m unittest discover -s tests -v
```
