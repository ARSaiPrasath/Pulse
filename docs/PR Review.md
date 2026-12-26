# Pulse PR review

The [Pulse review workflow](../.github/workflows/pulse-review.yml) runs static checks on Python changes in pull requests targeting `main`, including drafts. It uses the runner's Python, Ruff and GitHub CLI. No model, external review service or extra API key is required.

## What to expect

After this workflow reaches `main`, opening, reopening, updating or marking a PR ready triggers a review. Look under **Files changed** for inline comments by `github-actions[bot]`. A clean scan leaves the PR quiet. Check the Actions log for counts, skipped files or runner errors.

The reviewer reads the full changed file and reports findings on added or modified lines. One advisory review includes up to ten fresh findings. A matching bot comment on the same current line suppresses a repeat. The bot cannot resolve feedback for you. It never submits approval, requests changes or merges. Review the feedback, run the usual Compose checks and wait for Sai's review and green CI.

## Pulse rules

| Code | Pattern to investigate |
| --- | --- |
| PULSE001 | A globally unique idempotency key would prevent another project from reusing the key. |
| PULSE002 | Calling `uuid4()` in a UUID field default reuses one value across rows. |
| PULSE003 | A direct `Notification.objects.get(public_id=...)` lookup lacks project scope. |
| PULSE004 | A logger receives a recipient email, key verifier, raw API key or raw provider response. |
| PULSE005 | A DRF model serializer exposes every model field. |

[Selected Ruff checks](https://docs.astral.sh/ruff/rules/) also cover syntax, undefined variables, mutable defaults, datetime handling, form fields, possible hardcoded credentials and HTTP safety. See the [rule definitions](../.github/reviewer/review.py).

These checks recognize specific Python patterns. They can miss aliases, wrappers, deleted guards and behavior that spans functions. For [the delivery design](hld.md), reviewers should still check transaction boundaries, replay safety, tenant isolation and handling of `OUTCOME_UNKNOWN`. A clean scan cannot establish those guarantees.

## Trust boundary and verification

The [trusted base workflow](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target) reads PR patches and blobs as data. It runs the reviewer from the default branch. Keep the default checkout, isolated Ruff configuration and fixed comment text. Only the publishing job has pull request write permission. It checks that the PR is still open at the expected head before submitting a review.

Files without a complete patch, non-UTF-8 files and files over 512 KiB are skipped with a warning. A separate read-only job tests proposed reviewer changes and previews findings. A new check starts publishing after it merges.

Run these commands from the repo root in an isolated Python 3.12 environment on Linux or Windows x64.

```sh
python -m pip install --only-binary=:all: --no-deps --require-hashes -r .github/reviewer/requirements.txt
python -m unittest discover -s .github/reviewer -v
```

For an end-to-end check after merge, use a disposable draft PR with an unused Python fixture containing `def example(items=[]): return items`. Expect one B006 comment. Push an unrelated line and check that the bot does not repeat it. Replace the mutable default with `None` and confirm the next scan finds no new issue. Close the test PR without merging.
