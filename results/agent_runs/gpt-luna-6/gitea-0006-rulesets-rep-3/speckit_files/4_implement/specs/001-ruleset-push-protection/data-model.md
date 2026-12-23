# Data Model: Organization Rulesets and Push Protection

The model is additive. Existing repository branch and tag protection remains in place and continues to be evaluated independently.

## Ruleset

A policy set owned by one organization or repository.

| Field | Purpose and validation |
|---|---|
| `id` | Stable primary key. |
| `owner_type`, `owner_id` | Exactly one owner kind: organization or repository. |
| `name` | Required, non-empty, unique within the owner. |
| `enforcement` | `active`, `evaluate`, or `disabled`; new organization and repository rulesets default to `evaluate`. |
| `created_by`, `updated_by` | User IDs for administration and audit context. |
| `created_at`, `updated_at` | UTC timestamps. |

One Ruleset has repository target patterns when organization-owned, ref targets, zero or more rules, bypass actors, optional bypass reviewer teams, evaluations, and bypass requests. A repository-owned ruleset applies only to its repository. Organization ruleset mode and rules can be changed only by organization administrators with ruleset management permission; repository administrators can view the inherited rules but cannot weaken them.

## Target

Selection criteria attached to a Ruleset.

| Field | Purpose and validation |
|---|---|
| `id`, `ruleset_id` | Primary key and parent relationship. |
| `target_kind` | `repository`, `branch`, or `tag`; repository targets are used only by organization rulesets. |
| `include_patterns` | Required list of valid Gitea glob expressions or special selector. Empty means no target of that kind. |
| `exclude_patterns` | Optional list; exclusions win over included patterns. |
| `~DEFAULT_BRANCH`, `~ALL` | Selectors resolved at evaluation time for the target repository and ref kind. |

Organization repository patterns match repository names within the organization. Branch and tag patterns match the corresponding short ref name. A ruleset applies only when both repository and ref selection match.

## Rule and Bypass Actor

Rules are stored as typed ruleset configuration with validated values; evaluation results refer to a stable rule key and a display name.

| Rule category | Configuration |
|---|---|
| Ref operation | Restrict creation, deletion, or force push. |
| Pull request | Require pull request and minimum approved review count. |
| Commit status | Required status context names. |
| External check | Required repository external-check names. |
| Commit signature | Require each newly introduced commit to have a valid signature by an instance-registered GPG/SSH key. |
| Secret pattern | Built-in pattern set and optional ruleset-defined patterns. |

A Bypass Actor associates a ruleset with one supported actor kind and its identifier: user, organization team, repository Admin role, deploy key/token identity, or Gitea Actions. Matching a bypass actor skips every rule in that ruleset for that update; it does not skip another matching ruleset. Ruleset reviewer teams are separate from ordinary bypass actors and receive request notifications.

## External Check

A repository administrator's connection to a policy service.

| Field | Purpose and validation |
|---|---|
| `id`, `repo_id` | Primary key and owning repository. |
| `name` | Required, unique within repository; used as status context `ruleset/<name>`. |
| `url` | Required HTTP(S) address accepted by instance outbound egress policy. |
| `secret_encrypted` | Shared secret encrypted with the instance secret key. |
| `created_by`, `created_at`, `updated_at` | Audit and administration context. |

A check can have many External Check Runs. The secret is never returned by read endpoints or rendered into a form after save.

## External Check Run

One asynchronous attempt series for a targeted push or pull-request head update.

| Field | Purpose and validation |
|---|---|
| `id`, `external_check_id`, `repo_id` | Run identity and owning records. |
| `ref`, `before_revision`, `after_revision` | Full ref and object IDs from the triggering update. |
| `pull_request_id`, `head_revision` | Optional pull request context and exact head revision. |
| `pusher_id` | Authenticated user or service identity responsible for the update. |
| `state` | `pending`, `success`, or `failure`; stored against the corresponding commit status context. |
| `attempt_count`, `next_attempt_at` | Initial request plus at most three retries with backoff. |
| `response_status`, `details`, `duration_ms` | Bounded response metadata; details are capped at 1 KB, with test responses capped at 4 KB. |
| `created_at`, `updated_at` | Scheduling and reporting timestamps. |

Retries for the same trigger update the same run and commit status. A response for an older pull-request head cannot satisfy a check on the newer head.

## Bypass Request

A request for a temporary exception to one ruleset and one ref.

| Field | Purpose and validation |
|---|---|
| `id`, `ruleset_id`, `repo_id` | Request and policy scope. |
| `requester_id`, `ref` | Authenticated requester and full target ref. |
| `reason` | Required UTF-8 text, maximum 4 KB; the web form and Git push option share validation. |
| `status` | `open`, `approved`, or `denied`; the first review decision is final. |
| `decided_by`, `decision`, `decision_at` | Reviewer and immutable first decision. |
| `review_expires_at` | Seven days after request creation while status remains open. |
| `bypass_valid_until` | Twenty-four hours after approval; binds validity to the requester, ruleset, repository, and ref, not commit hashes. |
| `created_at`, `updated_at` | Request history timestamps. |

An approved request stays approved after its bypass window closes; it no longer authorizes a push after `bypass_valid_until`. Each actual bypass is represented in Rule Evaluation history, so one approval can support multiple eligible pushes within its window.

## Rule Evaluation and Rule Result

One Rule Evaluation records a ruleset's outcome for a ref update or merge attempt. It stores repository, ruleset, actor, full ref, before and after revisions, operation kind, timestamp, and outcome (`pass`, `fail`, `bypass`, or `evaluate_failure`). A repository update that matches multiple rulesets creates one evaluation per ruleset.

Each evaluation has zero or more Rule Results with the stable rule key, result (`pass`, `fail`, `bypass`, or `would_fail`), and bounded explanatory details. Failures identify a failing commit or check. Secret findings include type, path, line, commit, and a masked matched excerpt. Raw candidate credential text is not persisted or logged.

Repository readers can view repository evaluations; organization members can view evaluations across the organization's repositories. Insights filters use indexed ruleset, repository, actor, outcome, and ref fields. A scheduled cleanup removes Insight records past the configured retention period, default 180 days.

## Finding

A typed detail attached to a failed Rule Result. The first release supports secret pattern findings and check/signature/review failures. Secret findings store only a masked excerpt, file path, line number, secret type, and commit ID. Check failures store status context and bounded response detail. Missing review or signature failures reference the relevant pull request or commit.

## State Transitions

```text
Bypass Request: open ──approve──> approved ──24-hour window ends──> approved (not usable)
                └──deny───────> denied
                └──7 days────> expired for review; no decision can be accepted

External Check Run: pending ──success response──> success
                    pending ──failure/timeout after retries──> failure
                    pending ──retry due──> pending
```

The request transition is conditional on `status = open`, making the first decision final under concurrent reviewers. `expired for review` is derived from an open request's seven-day deadline; the persisted decision remains unset.
