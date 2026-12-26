# Working agreement

[Dashboard](../README.md) · [Issue map](backlog.md) · [Decisions](../decisions/index.md)

## Starting a session

- Budget about 10 hours per week, one ticket at a time. Check Git status, preserve local work, fetch and sync safely with main. Verify the handoff against the repository, README, HLD, live issues #1–#7 and relevant PRs.
- Review scope, alternatives, risks, migrations and tests with Sai before coding. Get explicit approval. Flag scope or estimate overruns and token-heavy work before proceeding. Use deeper planning for difficult decisions and lightweight help for narrow tasks when appropriate.

## During review

- Use a focused branch such as `task/2-domain-models`, small commits and a linked PR. Stack only for genuine dependencies. Push work in progress or open a draft PR so Byte can follow along.
- Run the root README checks and relevant PostgreSQL tests. Give actual results, a manual test plan, design tradeoffs and gaps. Separate local runs, CI results and checks still pending.
- Wait for Sai's review and green CI before merge. Confirm the merge before closing tickets or updating the board.

## Leaving a useful handoff

Update the dashboard when the checkpoint changes. Link the branch or PR, record what was verified and name the next open question. Update the [decision index](../decisions/index.md) for material decisions and the [study log](study.md) for lessons worth retaining. Avoid copying whole chats or duplicating GitHub checklists. Use synthetic examples and keep secrets out of the vault.
