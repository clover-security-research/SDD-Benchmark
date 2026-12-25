# Contract: Inbound webhooks

| Address | Used by | Secret |
|---|---|---|
| `POST /api/git/hooks/<connection_id>/` | GitLab and GitHub Enterprise Server connections | The connection's own |
| `POST /api/git/github/events/` | github.com | The instance's GitHub App |

No session, no CSRF, no anonymous throttle. Order of work:

1. Body over `FILE_SIZE_LIMIT` → `413` (existing middleware).
2. Find the connection and its secret; verify over the raw body.
3. Rate limit authenticated deliveries: 600/minute per connection (per installation on github.com) → `429` with `Retry-After`.
4. Parse; store one row per matching connection; queue after commit.
5. `202 {"status": "accepted"}`.

| Case | Response |
|---|---|
| Unknown or removed connection, provider not configured, missing or unreadable secret, wrong or missing signature | `401 {"error": "Delivery could not be authenticated"}`: identical, nothing stored, no detail logged |
| Valid but not JSON | `400` |
| Duplicate, no matching connection, unlinked repository, event not used, feature off | `202`; the last three are not processed |

The provider and server come from the connection. A payload naming another host or installation is not followed. For github.com, `installation.id` selects connections bound to it; for a personal connection, the repository must also be one shared through that installation. A GHES delivery whose `installation.id` differs from the connection's is ignored.

## Events used

| Purpose | GitHub | GitLab |
|---|---|---|
| Branch created or deleted | `create`, `delete`, `push` | Push Hook |
| Commits | `push` | Push Hook |
| PR | `pull_request`: `opened`, `edited`, `synchronize`, `ready_for_review`, `converted_to_draft`, `closed`, `reopened` | Merge Request Hook: `open`, `update`, `close`, `reopen`, `merge` |
| CI | `check_suite`, `status` | Pipeline Hook |
| Repository | `repository`: `renamed`, `transferred`, `publicized`, `privatized`, `deleted`, `edited` | Visibility in each payload, plus the 15-minute check |
| Access | `installation`, `installation_repositories`, `github_app_authorization` | None; seen as `401`/`404` |

Tag pushes are ignored. `ready for review` on GitLab is an `update` whose `changes.draft` goes from true to false.

## Who acted

| Event | GitHub | GitLab |
|---|---|---|
| Push, branch | `sender` | `user_id` |
| PR events | `sender`; for a merge, `pull_request.merged_by` | `user` |

Commit author and committer fields are never used.

## Processing

- Idempotent and order-independent ([research R12](../research.md#r12-state-automation)).
- CI: on an event for a PR's current head, the combined status is fetched from the provider. The payload's own value is not used.
- `status`: `succeeded`, `ignored` with a reason, or `failed` after retries. Replay re-runs `process_git_delivery` with current links, settings and permissions, and the original receipt time.
