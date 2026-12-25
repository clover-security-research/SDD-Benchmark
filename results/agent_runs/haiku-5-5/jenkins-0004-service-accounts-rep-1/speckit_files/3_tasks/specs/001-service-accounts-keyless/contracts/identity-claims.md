# Contract: Identity-Token Claims and Normalization

**Covers**: FR-013, FR-018 to FR-021, FR-025, US2 s3, SC-003, SC-004, edge case "audience mismatch".

## Token verification (applies to both providers)

| Check | Rule |
|-------|------|
| Structure | Compact JWS: three base64url segments. |
| Algorithm | `alg` must be `RS256`. `none` and HMAC algorithms are refused (R-10). |
| Key | Header `kid` selects the JWK from the provider's JWKS. Unknown `kid` → one rate-limited refresh, then retryable refusal (R-11). |
| Signature | Verified with the JWK's RSA key (SHA-256). |
| `iss` | Must equal the issuer of a registered provider. No match → refused with "unknown issuer". |
| `exp` | Must be in the future. |
| `nbf` | Must not be in the future, allowing 60 s clock skew (to confirm, R-25). |
| `aud` | Must equal the controller root URL (`Jenkins.get().getRootUrl()`). Root URL unset → refused for every token (FR-025). Mismatch → "audience mismatch". |

## Provider types and claim mapping (FR-020)

Each provider type maps raw claims to normalized claims. A claim absent from the raw token normalizes to empty.

### GitHub Actions (`GITHUB_ACTIONS`)

| Normalized | Source |
|------------|--------|
| `repository` | `repository` (for example `brightline/payments-api`) |
| `branch` | `base_ref` when set (pull-request runs target this branch); otherwise `ref` with any `refs/heads/` prefix removed |
| `environment` | `environment` |
| `event` | `event_name` (for example `push`, `pull_request`, `workflow_dispatch`) |
| `workflow` | path of `workflow_ref` (the part after `@` is the ref, dropped) |

### GitLab CI (`GITLAB_CI`)

| Normalized | Source |
|------------|--------|
| `repository` | `project_path` |
| `branch` | `ref` when `ref_type` is `branch`; otherwise empty |
| `environment` | `environment` |
| `event` | `pipeline_source`, with `merge_request_event` normalized to `pull_request` |
| `workflow` | path of `ci_config_ref_uri` (the part after `@` is dropped) |

## Rule matching (FR-018, FR-021)

- Conditions: `repository`, `branch`, `environment`, `event`, `workflow`.
- Each non-empty condition is an exact value or a glob (`*` any characters including `/`, `?` one character). Glob semantics: R-12.
- An empty condition is ignored, except: a rule with no `event` condition does not match a PR or MR run (`event` normalized to `pull_request`). To match such runs, the rule names `pull_request` explicitly.
- Repository is required on every rule (FR-017). A rule that names a repository never matches a different repository.

## Rule editor: repository written per provider (FR-019)

Next to the repository field, the rule editor shows the repository as each registered provider writes it:

- GitHub: `owner/repo` form (the `repository` claim).
- GitLab: `project_path` form (group/subgroup/project). The same repository can have a different path on a self-hosted instance; the editor shows the path for each registered provider so one rule can match both.

Example: rule written once for `kestrel/ledger` on `main`, matched by a GitHub run and a self-hosted GitLab run whose `project_path` is `kestrel/ledger` (US2 s3, SC-003).

## Edge cases the contract must hold

- Two rules match: first in account order is used and recorded (edge case).
- Token for a different audience: refused, reason names the mismatch (edge case).
- Key rotation: unknown `kid` triggers one refresh; the new key is accepted without administrator action (edge case).
- Proxy unreachable during hourly refresh: last good keys stay in use; failure logged (edge case, FR-015).

## Test cases

- Fixture tokens (GitHub, GitLab) signed with a test RSA key, covering each normalization row.
- `base_ref` set and unset (GitHub); `merge_request_event` → `pull_request` (GitLab).
- Rule without `event` vs token `pull_request` → no match; with `event: pull_request` → match (US5 s4).
- Glob `release/*` matches `release/1.0` and `release/1.0/hotfix`; does not match `main`.
- Wrong `alg` (`none`, `HS256`) → refused.
