# Contract: Claim Normalization and Rule Matching

Implements FR-019–FR-024, FR-027, FR-029. Implementation: `oidc/ClaimNormalizer`, `rules/Glob`,
`rules/RuleEvaluator`.

## Normalized claims

| Normalized | GitHub Actions | GitLab CI |
|------------|----------------|-----------|
| Repository | `repository` | `project_path` |
| Branch | PR-class event: `base_ref`; otherwise `ref` minus `refs/heads/` (empty if `ref` is not under `refs/heads/`, e.g. tags) | `ref` if `ref_type == "branch"`, else empty |
| Environment | `environment` (empty if absent) | `environment` (empty if absent) |
| Event | `event_name`; `pull_request`, `pull_request_target`, `pull_request_review`, `pull_request_review_comment` → `pull_request` | `pipeline_source`; `merge_request_event`, `external_pull_request_event` → `pull_request` |
| Workflow | path part of `workflow_ref` (`owner/repo/` prefix and `@ref` suffix removed) | path part of `ci_config_ref_uri` (after `//`, before `@`) |
| Run id | `run_id` | `pipeline_id` |

Missing Repository or Run id → exchange refused (`invalid_request`, recorded as verification failure).
All claims used must be JSON strings (numbers accepted for run ids); anything else is refused.

## Glob syntax

| Token | Meaning |
|-------|---------|
| `*` | any sequence of characters except `/` |
| `**` | any sequence including `/` |
| `?` | one character except `/` |
| other | literal (case-sensitive) |

The whole value must match. Repository is required and its first `/`-separated segment must contain no
wildcard (rejects `*`, `**`, `*/*`, `**/x`).

## Evaluation

```text
for rule in account.rules (in order):
  if token.provider ∉ rule.providers            → reason "provider <name> not enabled for this rule"
  elif !match(rule.repository, claims.repository) → reason "Repository '<v>' does not match '<p>'"
  elif claims.event == "pull_request" and rule.event != "pull_request" (exact literal)
                                                 → reason "pull-request events require Event 'pull_request'"
  elif any non-empty condition (branch, environment, event, workflow) does not match
                                                 → reason "<Field> '<v>' does not match '<p>'"
  else → MATCH (stop)
none → 403 no_matching_rule
```

"Explicitly matches `pull_request`" means the Event condition is exactly the literal `pull_request`.
Empty or wildcard Event conditions such as `*` or `pull*` do **not** admit pull-request tokens
(FR-022); a rule with Event `pull_request` matches only pull-request-class tokens. Non-PR tokens are
matched normally (an Event of `*` matches `push`).

Reasons are shown only in exchange history and the Rule tester, never to the caller.

## Token context (reuse key, FR-029)

`(account uuid, rule uuid, provider id, repository, branch, environment, event, workflow, run id,
effective-scope hash)`. Reuse only if the cached token has ≥ 10 minutes left and still validates.

## Worked examples

| Rule | Token | Result |
|------|-------|--------|
| `main-deploy`: GitHub; repo `brightline/payments-api`; branch `main` | push, ref `refs/heads/main` | match |
| same | `pull_request`, `base_ref` `main` | no (PR needs explicit Event) |
| same | push, `refs/heads/feature/x` | no: Branch 'feature/x' does not match 'main' |
| `pr-checks`: GitHub; repo `brightline/payments-api`; event `pull_request` | `pull_request_target` | match |
| `ledger`: GitHub + Kestrel GitLab; repo `kestrel/ledger`; branch `main` | GitLab `project_path` `kestrel/ledger`, `ref` `main`, `ref_type` `branch`, `pipeline_source` `push` | match |
| same | GitLab.com (not listed) token for `kestrel/ledger` | no: provider not enabled |
| `release`: repo `brightline/*`; branch `release/*` | tag pipeline (`refs/tags/v1`) | no: Branch '' does not match 'release/*' |
