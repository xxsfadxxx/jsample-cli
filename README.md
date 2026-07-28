# jsample-cli

Pulls a reproducible sample out of a JSONL dataset before committing to a
full training run.

## Usage

```
jsample data.jsonl --n 500 --seed 42
```

## Tests

```
python -m unittest discover -s tests -v
```
