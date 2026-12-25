# Data Model: Rulesets & Push Protection

Phase 1 output for [plan.md](plan.md). Entities come from the spec's Key Entities section. Table and field names follow the XORM conventions in `docs/guidelines-backend.md`. Migration number: 370 (see [research.md](research.md) R14).

## ruleset

A policy owned by an organization or by a repository.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `org_id` | bigint, indexed | Set for organization rulesets; 0 otherwise |
| `repo_id` | bigint, indexed | Set for repository rulesets; 0 otherwise |
| `name` | varchar(255) | Unique per `org_id` or `repo_id` |
| `enforcement` | varchar(16) | `active`, `evaluate`, or `disabled`. Default `evaluate` (FR-006) |
| `repo_include` / `repo_exclude` | JSON | Repository name patterns; organization rulesets only (FR-003) |
| `ref_include` / `ref_exclude` | JSON | Branch and tag patterns, default branch included by pattern (FR-003) |
| `rules` | JSON | List of `{type, params}` (see Rule types) |
| `bypass` | JSON | List of bypass entries (see Bypass entry) |
| `reviewer_team_ids` | JSON | Teams whose members decide bypass requests (FR-018) |
| `created_unix`, `updated_unix` | bigint | |

**Validation**

- Name is required and unique within its owner.
- Organization rulesets require `org_id` and no `repo_id`. Repository rulesets are the reverse.
- Repository include and exclude apply only to organization rulesets.
- A custom secret pattern must compile with `regexplru` at save time.
- Creating a ruleset fails once the owner has `MAX_PER_OWNER` rulesets (FR-043).
- A repository ruleset can add rules but cannot change the enforcement or bypass of an organization ruleset it inherits (FR-007). This is enforced by evaluation, not by storage.

**Rule types** (`rules[].type`)

| Type | Params | Requirement |
|---|---|---|
| `restrict_deletion` | none | FR-008 |
| `block_force_push` | none | FR-008 |
| `restrict_creation` | none | FR-008 |
| `require_pull_request` | `approvals` (int) | FR-009 |
| `required_status_checks` | `contexts` ([]string) | FR-010 |
| `require_signed_commits` | none | FR-011 |
| `push_protection` | `custom_patterns` ([]{name, regex}) | FR-012 |

**Bypass entry** (`bypass[]`)

| Field | Values |
|---|---|
| `kind` | `user`, `team` (organization rulesets only), `admin`, `deploy_key`, `deploy_token`, `actions` |
| `id` | Principal ID for `user`, `team`, `deploy_key`, `deploy_token`. Empty for `admin` and `actions` |

## ruleset_evaluation (Rule Insights entry)

One row per ref evaluated against one ruleset. A push evaluated by several rulesets gives several rows.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | Also the blocked push page ID (`/{owner}/{repo}/rulesets/blocked/{id}`) |
| `repo_id` | bigint, indexed | |
| `ruleset_id` | bigint, indexed | |
| `actor_id` | bigint, indexed | Pusher or merger |
| `ref_name` | varchar(255), indexed | Full ref name |
| `old_commit`, `new_commit` | varchar(64) | |
| `outcome` | varchar(16) | `pass`, `fail`, `bypassed`, `evaluate_fail` (FR-032) |
| `bypass_request_id` | bigint | Set when `outcome` is `bypassed` (FR-021) |
| `details` | JSON | Per-rule results: `rule`, `result`, failing commit, failing check, and findings |
| `created_unix` | bigint, indexed | Retention basis (FR-038) |

**Findings** (inside `details`, for push protection)

| Field | Stored form |
|---|---|
| `file`, `line`, `commit` | Plain |
| `type` | Pattern name, for example `aws_secret_access_key` or the custom pattern name |
| `masked` | Masked match, shown everywhere (FR-033) |
| `secret_encrypted` | `modules/secret` ciphertext of the full match. Decrypted only for the blocked page and the bypass request view (R5) |

**State**: Written once. An evaluation is never updated after it is recorded.

## ruleset_bypass_request

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | Request number shown in bypass records (FR-021) |
| `repo_id` | bigint, indexed | |
| `ruleset_id` | bigint | |
| `ref_name` | varchar(255) | Branch the request applies to (FR-017) |
| `requester_id` | bigint, indexed | Must be the pusher of the rejected push (FR-041) |
| `evaluation_id` | bigint | The rejected evaluation the request came from |
| `reason` | text | Required, shown to reviewers |
| `status` | varchar(16) | `pending`, `approved`, `denied`, `expired` |
| `decider_id` | bigint | Set on the first decision |
| `decided_unix` | bigint | |
| `expires_unix` | bigint | `created + 7 days` while pending; `decided + 24 hours` once approved (FR-019, FR-020) |
| `created_unix` | bigint, indexed | Retention basis |

**State transitions**

```text
pending --approve--> approved --(24h elapsed)--> approved (no longer grants bypass)
pending --deny-----> denied
pending --(7 days)-> expired
```

- Decisions are made by `UPDATE ... WHERE id = ? AND status = 'pending'`. A second decision affects zero rows and is refused (FR-018, US4 scenario 2).
- Only members of `reviewer_team_ids` can decide (FR-042).

## external_check

| Field | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `repo_id` | bigint | Repository-scoped (FR-022) |
| `name` | varchar(100) | Unique per `repo_id`. Forms the status context `ruleset/<name>` |
| `url` | text | Service address |
| `secret_encrypted` | text | Shared secret, encrypted, never returned after save (FR-023) |
| `timeout_seconds` | int | Default 10 (FR-028) |
| `created_unix`, `updated_unix` | bigint | |

**Validation**

- `url` must be `http` or `https` and parse to a host.
- `name` contains only characters allowed in a commit status context.
- The shared secret is required on create and optional on edit (an empty value keeps the existing secret).

## Relationships

```text
organization 1 ── * ruleset (org_id)
repository   1 ── * ruleset (repo_id)
repository   1 ── * external_check
ruleset      1 ── * ruleset_evaluation
ruleset      1 ── * ruleset_bypass_request
ruleset_bypass_request * ── 1 ruleset_evaluation (the blocked evaluation it came from)
ruleset_evaluation     * ── 1 ruleset_bypass_request (outcome bypassed)
```

## Migration

- New tables: `ruleset`, `ruleset_evaluation`, `ruleset_bypass_request`, `external_check`.
- No changes to existing tables.
- Migration `370`, registered in `modelmigration/migrations.go`. Test in `modelmigration/v29/v370_test.go` per `docs/testing.md`.
