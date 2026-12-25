# Contract: Inbound deliveries and outbound behaviour

## Inbound addresses

| Address | Used by | Authentication |
|---|---|---|
| `POST /api/git-sync/inbound/github/` | github.com (Plane's GitHub App) | `X-Hub-Signature-256`: HMAC-SHA256 of the raw body with the instance's App webhook secret |
| `POST /api/git-sync/inbound/{inbound_key}/` | one GitHub Enterprise Server or GitLab connection | GHES: `X-Hub-Signature-256` with that connection's secret. GitLab: `X-Gitlab-Token` equal to that connection's secret |

No session, no CSRF, no API key. `inbound_key` is random and is not the connection's id.

## Processing order (nothing is stored or acted on before step 4)

1. **Size** — body larger than `GIT_SYNC_MAX_DELIVERY_BYTES` (default 3 MB) → `413`.
2. **Rate** — throttled per source address and per inbound address → `429`.
3. **Authenticate** — constant-time comparison. Unknown `inbound_key`, missing header and wrong secret all take the same code path (a comparison is always performed) and all return `401` with the same empty body.
4. **Feature switch** — off for the connection's workspace → acknowledge and discard (`202`, nothing stored).
5. **De-duplicate and store** — insert the delivery under `(connection, provider_delivery_id)`; an existing row → `202`, nothing enqueued.
6. **Enqueue** processing and return `202 {}`.

The response never says whether an event matched a repository, a link or a work item.

## Scoping guarantees (FR-023, FR-025, FR-027)

- A delivery is attributed to the connection whose secret authenticated it. For github.com it is fanned out to the connections that hold the installation id found in the authenticated body, and to no others.
- The repository is identified by the receiving connection's host plus the provider's repository id. Host names and URLs inside the body are not used for identification or for outbound calls.
- Effects — stored activity, references, state changes, summary comments — are limited to active links made through the receiving connection.
- Identifiers resolve only within the projects of those links.

## Events consumed

| Meaning | GitHub | GitLab |
|---|---|---|
| Branch created / deleted | `create`, `delete` (branch refs) | Push hook with all-zero before/after |
| Commits pushed | `push` | Push hook |
| PR/MR opened, edited, ready for review, converted to draft, closed, merged, reopened | `pull_request` | Merge request hook |
| CI status | `check_suite`, `status` | Pipeline hook |
| Repository visibility / rename / default branch | `repository`, `public` | (refreshed on each write-back and on link) |
| Installation removed / suspended / repositories removed | `installation`, `installation_repositories` | — |

Anything else is stored as `ignored`.

## Normalised event (internal contract between providers and the pipeline)

```jsonc
{ "kind": "pull_request" | "push" | "branch" | "ci_status" | "repository" | "installation",
  "action": "opened" | "edited" | "ready_for_review" | "closed" | "merged" | "reopened" | "created" | "deleted" | "...",
  "provider_repo_id": "…",
  "occurred_at": "…",                      // provider timestamp
  "actor": { "provider_account_id": "…", "login": "…" },   // authenticated account that acted
  "pull_request": { "provider_pr_id": "…", "number": 42, "title": "…", "description": "…",
                    "is_draft": false, "state": "open", "source_branch": "…", "target_branch": "…",
                    "merged_by": { "provider_account_id": "…", "login": "…" } },
  "commits": [ { "sha": "…", "message": "…" } ],            // capped; author name/e-mail deliberately absent
  "ref": "…", "is_default_branch": true }
```

Commit author and committer names and e-mail addresses are dropped at normalisation, so no later stage can use them for attribution (FR-033).

## Outbound calls (every call Plane makes to a code host)

| Rule | Behaviour |
|---|---|
| Destination | Validated at connect time against the address actually used; loopback, link-local, metadata and Plane's own services always refused; private networks only for instance-approved hosts on self-managed Plane (research R-01 – R-03) |
| Credentials | Sent only to the connection's own scheme + host + port |
| Redirects | ≤ 3, each hop re-validated; credentials dropped when the origin changes |
| Paging | "next" links followed only on the same origin, up to a page cap |
| TLS | Always verified; optional per-connection CA bundle adds trust for that connection only |
| Limits | 50 requests/second per connection; connect 5 s / read 15 s; response body read capped |
| Back-off | `Retry-After` and rate-limit reset honoured; bounded retries |
| Logging | One redacted sync-log entry per call |

## Summary comment body

```text
<!-- plane-git-sync:{workspace_id}:{pull_request_id} -->
**Plane work items**

| Work item | Title | State | Priority | Assignees |
|---|---|---|---|---|
| [WEB-123](https://plane.example.com/…) | … | … | … | … |
```

- Public or unknown-visibility repository without opt-in: identifier and link columns only.
- All Plane-originated values are neutralised (research R-21); the only live link is the work-item URL, which Plane builds itself.
- More than 10 rows: the table is inside a collapsed block.
- No references left: a single line stating that no work items are referenced.
