# Security review: Git Sync

**Scope**: `apps/api/plane/git_sync`, `apps/api/plane/app/views/git_sync`, `apps/api/plane/api/views/git_sync.py`, `apps/web/components/git-sync`. Focus: private base-address policy (research R4), credential handling (R5), inbound webhook verification (FR-041).

**Method**: manual code review of the working tree by the implementation agent. The `security-review` skill could not run in this checkout (it needs an `origin/HEAD` ref), so this is not the skill's report. A reviewer who is not the author should repeat it before release.

## Findings and disposition

| # | Area | Finding | Severity | Disposition |
|---|------|---------|----------|-------------|
| 1 | SSRF, base address | `validate_base_url` blocks only IP literals in 169.254.0.0/16. A host name that resolves to a metadata address is not caught, and loopback and internal addresses are allowed. | Medium | Accepted with FR-002 (private hosts required). Mitigations: only workspace admins create connections; the address is used exactly as entered; redirects to other hosts are refused. Follow-up: resolve host names and re-check the address before each connection. |
| 2 | SSRF, read channel | The connection test returns the first 2 KB of the response to the admin. An admin can use it to read internal responses. | Medium | Accepted with #1. The excerpt is limited to 2 KB, redacted for stored secrets, and shown only to admins. |
| 3 | Credentials at rest | Credentials, webhook secrets and CA bundles are encrypted with a key derived from `SECRET_KEY`. Rotating the key makes them unreadable. | Medium | Documented in `release-notes.md` (research R5). |
| 4 | Credentials in responses | Serializers return only `*_configured` booleans. `webhook_secret` is returned once on create or rotate. Contract test `test_git_sync_no_secrets` scans responses, errors and sync-log output. | OK | Verified by test. |
| 5 | Credentials in logs | Sync-log writes redact `Authorization`, `PRIVATE-TOKEN`, `X-Gitlab-Token`, `Cookie`, `Set-Cookie`, and any stored secret in URLs and bodies. Error logs carry the connection id and no payload. | OK | Unit tests `test_redaction`, `test_error_logging`. |
| 6 | CA bundle | Written to a temp file with mode 0600 for each client, and removed by the `with` block that owns the client. | OK | Every client is created in a `with` block. |
| 7 | Webhook verification | GitHub HMAC-SHA256 and GitLab token comparisons use `hmac.compare_digest`. Verification runs before any write; a rejection writes one sync-log row and returns a generic body. | OK | Unit tests `test_webhook_verification`. |
| 8 | Webhook body size | Bodies over 1 MB return 413 before the body is parsed. | OK | Test. |
| 9 | GitLab signing | GitLab does not sign payloads; the shared token is the only check. | Low | Documented in the contract and the release notes. |
| 10 | Authorization | Workspace settings and connections: admins only (members may read settings). Guests are excluded from every settings endpoint. Personal connections: owner only for delete. Development panel: 404 when the caller cannot view the item. | OK | Contract tests. |
| 11 | Redirects | Followed only to the same host, at most five hops. | OK | Client tests. |
| 12 | Rate limits | Outbound: 50 calls per second per connection. Inbound: 600 per minute per connection id. | OK | Unit tests. |
| 13 | Rejected webhooks for an unknown connection | No sync-log row is written, because a workspace is needed. The GitHub shared endpoint answers 404 for an unknown installation. | Low | Accepted; the response is generic. |

## Decisions needed before release

1. Finding #1: decide whether the feature ships with host-name resolution checks now or as a follow-up.
2. Finding #2: confirm that the admin-visible excerpt is acceptable with #1.
