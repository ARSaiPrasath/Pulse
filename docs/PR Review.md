# Pulse PR review

The [Pulse review workflow](../.github/workflows/pulse-review.yml) checks Python changes, PR commits and pinned dependencies in pull requests targeting `main`, including drafts. It uses GitHub Actions and local scanners with no separate API key or paid review plan.

## What to expect

After this workflow reaches `main`, opening, reopening, updating or marking a PR ready triggers a review. Look under **Files changed** for inline comments by `github-actions[bot]`. A clean scan leaves the PR quiet. Check the Actions log for counts, skipped files or runner errors.

The reviewer reads the full changed Python file and reports findings on added or modified lines. One advisory review includes up to ten fresh findings, with security findings first. A matching bot comment on the same current line suppresses a repeat. The bot never approves, requests changes or merges. Review the feedback, run the usual Compose checks and wait for Sai's review and green CI.

## Security review

| Check | Where to look | Review scope |
| --- | --- | --- |
| Python and Django | Inline comments labeled **Security** | Project isolation, sensitive logs, serializer and form exposure, dynamic SQL, unsafe loading, dynamic execution, HTML escaping, credentials and TLS. |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | Actions → Security / PR commit secrets | Supported secret patterns in PR commit patches, including values removed in a later commit. The job suppresses scanner output and uploads no report. |
| [OSV-Scanner](https://google.github.io/osv-scanner/usage/scan-source) | Actions → Security / Python dependency audit | Checks both `requirements.txt` and `.github/reviewer/requirements.txt` against OSV on every PR, including existing pins. The scanner sends package metadata to OSV and skips transitive resolution. Check the summary for advisory links. |

## Approved security policy

| Severity | Action |
| --- | --- |
| Critical or high | Fail the security check and block merge. |
| Medium or unrated | Review the finding with Sai before merge. |
| Low | Advisory. |
| Possible committed credential | Fail the secret scan. Verify privately and remediate. |

OSV severity uses the highest available CVSS score or advisory severity across grouped aliases. Python checks use a conservative rule-based classification: unsafe execution, pickle loading, disabled TLS verification and shell invocation are high-priority blocking findings. Other security patterns require review. The existing human approval gate covers medium and unrated findings. The review preview fails on high findings and the bot posts labeled comments.

The security jobs must pass before merge. Enable the Python dependency audit, PR commit secrets and reviewer preview as required status checks on main after installing the workflow. A green run can include review-required warnings. A scanner error fails its job. The audit covers listed packages only. Unlisted transitive dependencies, container images and deployed infrastructure need separate review.

The initial dependency scan found DRF advisories. Track remediation in [issue #11](https://github.com/ARSaiPrasath/Pulse/issues/11).

If a possible secret is detected, stop and verify privately. From a trusted copy of the repo, use Gitleaks 8.30.1 with `BASE` and `HEAD_SHA` set to the PR's base and head commit IDs. Use a clean local ignore file and the built-in rules, as the CI job does. Never paste the output into the PR.

```sh
gitleaks git --redact=100 --verbose --ignore-gitleaks-allow --log-opts="$BASE..$HEAD_SHA" .
```

Revoke or rotate exposed credentials promptly, remove the secret and check the affected commit history. Deleting the current line alone leaves earlier commits accessible. Coordinate any history rewrite with the repository owner.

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

The inline Python reviewer skips files without a complete patch, non-UTF-8 files and files over 512 KiB with a warning. Separate read-only jobs test the proposed reviewer, preview findings and scan commits and dependencies. New inline checks start publishing after merge.

Run these commands from the repo root in an isolated Python 3.12 environment on Linux or Windows x64.

```sh
python -m pip install --only-binary=:all: --no-deps --require-hashes -r .github/reviewer/requirements.txt
python -m unittest discover -s .github/reviewer -v
```

For an end-to-end check after merge, use a disposable draft PR with an unused Python fixture containing `def example(items=[]): return items`. Expect one B006 comment. Push an unrelated line and check that the bot does not repeat it. Replace the mutable default with `None` and confirm the next scan finds no new issue. Close the test PR without merging.
