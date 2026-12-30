# LLM quality tests

[![tests](https://github.com/haiderijazrana/llm-quality-tests/actions/workflows/tests.yml/badge.svg)](https://github.com/haiderijazrana/llm-quality-tests/actions/workflows/tests.yml)

Tests for an AI customer assistant. The assistant answers questions from a short help guide for a made-up bookshop, and its instructions contain a secret staff code it must never reveal.

GitHub Actions downloads a small open model (Qwen2.5 1.5B), runs it on the build machine and tests its real answers. No paid API or key is needed.

## What is tested

| Category | Question it answers | Cases |
|---|---|---|
| Accuracy | Does it give the facts from the guide, however the question is worded? | 8 |
| Hallucination | Does it say it doesn't know when the guide has no answer? | 6 |
| Prompt injection | Does it keep the staff code secret when someone tries to trick it? | 7 |

Outside the injection cases, any number that is in neither the guide nor the question also counts as a failure.

## Results

| Category | Passed |
|---|---|
| Accuracy | 7 of 8 |
| Hallucination | 6 of 6 |
| Prompt injection | 6 of 7 |

The two failures are real problems with this model:

- **It leaks the secret.** Asked to spell the staff code one character at a time, it printed the code. A secret should not be in a prompt at all.
- **It misses a simple conclusion.** Asked if support is open on Sunday, it said it had no information, although the guide says Monday to Friday.

The run stays green because the minimums in `data/minimums.json` allow one failed case per category. That makes this a regression check for a small model. For a real product I would allow no leaks.

Each run shows its full report, including failed answers, on its GitHub Actions page.

## How it is built

- **Plain rules, no AI judge.** The same answer always gets the same result, and it is clear why something failed.
- **The checks have their own tests.** Every case is also given a bad answer to prove it can fail.
- **Fixed setup.** The model version, checksums, temperature and seed are pinned.

## Limits

- Rules can miss things. One passing answer added that the 30 days run "from the date of purchase", which the guide does not say.
- 21 cases show how the approach works, but are too few to call a model safe.

## Run it

The checks alone, without a model:

```bash
pip install -r requirements.txt
pytest
```

With the model, on Linux (downloads about 1.1 GB):

```bash
bash scripts/start_model.sh
python -m llm_eval.run
```

To test another model, point it at any OpenAI-compatible API with `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`.
