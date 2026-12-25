# Contract: Git output, pages, settings, audit and metrics

## Git output

A rejected push prints one block per blocking ruleset and one link:

```text
remote: Gitea: Push rejected by rulesets.
remote:
remote: Ruleset "protect-main" (organization acme), refs/heads/main
remote:   - Require a pull request: changes must be merged from a pull request
remote:   - Push protection: AWS secret key in deploy/env.sh:4 (commit 1a2b3c4d5e) ••••wxyz
remote:
remote: Details and bypass request: https://git.example.com/acme/payments/rulesets/blocked/501
```

- At most 10 findings are printed, followed by the number remaining.
- For a signature failure the commit and the reason are printed: unsigned, unknown key, unverified key, or committer email of another account. The other account is not named.
- If an evaluation cannot finish: `Ruleset "protect-main" could not be evaluated. Nothing was changed, please try again.`
- With `-o ruleset.bypass-reason="…"`, the block ends with `Bypass request #7 is waiting for review.` If the ruleset has no reviewers, it says so.

The same text, without the `remote:` prefix, is shown when a web or API operation is rejected. The API returns 403.

## Pages

| Path | Who | Content |
|---|---|---|
| `/{owner}/{repo}/rulesets/blocked/{id}` | Pusher, eligible reviewers, repository admins, organization owners; others get 404 | All violations of that push, advice to rotate credentials, request form per ruleset, decision form for reviewers |
| `/{owner}/{repo}/rulesets/insights` | Code readers | Applicable rulesets, evaluations with filters, bypass requests |
| `/org/{org}/rulesets/insights` | Organization members | Same, across readable repositories |
| `/org/{org}/settings/rulesets` | Organization owners | Rulesets, exceptions, checks |
| `/{owner}/{repo}/settings/rulesets` | Repository admins | Repository rulesets and checks; inherited rulesets read-only |

- `{id}` is the first blocking evaluation of the push. The page shows every evaluation with the same `push_uid`.
- The page never links to or shows the rejected commit's content.
- The decision form states whether the approval is reusable for 24 hours, valid for one update, or both.
- An inherited ruleset with an exception shows *Evaluate (set by organization)*.
- The edit form warns when a reviewer team has fewer than two members, and when an organization ruleset lets repository admins bypass it.
- The merge box lists unmet requirements by ruleset and disables merge methods that cannot be signed. Evaluate results are not shown there.
- A failed or missing external check has a re-run button for users with write access: `POST /{owner}/{repo}/rulesets/checks/{id}/rerun` with the pull request index. This is web only, because the API table in the spec has no such path.

## Settings

```ini
[ruleset]
;; Enforce rulesets and show their pages and APIs. Turning it off keeps rulesets and history.
ENABLED = true
;; Scan for the built-in secret patterns in rulesets that use push protection
DEFAULT_SECRET_PATTERNS = true
;; Timeout of one external check request
EXTERNAL_CHECK_TIMEOUT = 10s
;; Days to keep Rule Insights, 0 keeps them forever
INSIGHTS_RETENTION_DAYS = 180
;; Maximum number of rulesets per organization and per repository
MAX_RULESETS_PER_OWNER = 75
```

Cron tasks: `delete_old_ruleset_evaluations` (every 24 h) and `update_ruleset_requests_and_checks` (every minute).

Changes to `app.example.ini` need a companion pull request in the documentation repository.

## Audit actions

Scope is the organization or repository. Messages contain names only.

- `organization:ruleset:add`, `:update`, `:remove`
- `organization:ruleset:exception:add`, `:remove`
- `organization:ruleset:check:add`, `:remove`
- `repository:ruleset:add`, `:update`, `:remove`
- `repository:ruleset:check:add`, `:remove`
- `repository:ruleset:bypass:approve`, `:deny`

## Metrics

| Name | Type | Labels |
|---|---|---|
| `gitea_ruleset_evaluations_total` | counter | `outcome` |
| `gitea_ruleset_secrets_blocked_total` | counter | `secret_type` (`custom` for custom patterns) |
| `gitea_ruleset_bypass_requests_total` | counter | `status` |
| `gitea_ruleset_bypass_decision_seconds` | histogram | — |
| `gitea_ruleset_check_duration_seconds` | histogram | `result` |

The failure rate of external checks comes from the `result` label.
