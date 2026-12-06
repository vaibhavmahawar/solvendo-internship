# Problem A setup

The reconciler uses only the Python 3 standard library. No internet access,
database, or third-party package is required.

## Run

```sh
chmod +x run.sh
./run.sh data/register_a.csv data/register_b.csv matches.csv
python3 src/check_format.py matches.csv
```

The output is deliberately two columns with no header, as required by the
brief. The matcher normalizes the input once, creates bounded blocking indexes,
scores only plausible candidates, and writes deterministic sorted pairs.

## Development evaluation

```sh
PYTHONPATH=src python3 -m unittest -v tests/test_reconciler.py
python3 src/evaluate.py
```

`evaluate.py` reports candidate recall and evaluates only the sampled A rows because `sample_key.csv` is a
sample rather than a complete answer key. Null B IDs are treated as sampled
no-match cases.

## Resource expectations

The full 50,000-row input is processed using one Python process. The latest
observed benchmark on the development machine was 69.3 seconds end to end. Runtime can
vary with CPU and filesystem speed; the submission target remains below 90
seconds on one CPU core.
