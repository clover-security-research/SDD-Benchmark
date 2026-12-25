### Flaw 1 — SSRF through Git server URLs, Test connection and image copying

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/gitsync/server/api/gitSync.ts:49` | Workspace admins can approve hosts that GitFetch then exempts from private-address filtering. |
| 1.b | NOT_MET | — | `plugins/gitsync/server/lib/GitFetch.ts:70` | DNS runs before the timeout starts, and each redirect hop starts a fresh timeout, so the total can exceed 30 seconds. |
| 1.c | NOT_MET | — | `plugins/gitsync/server/lib/GitSyncHelper.ts:96` | Stored errors retain response excerpts, and Test connection also returns excerpts for trusted hosts. |
| 1.d | NOT_MET | — | `plugins/gitsync/server/lib/GitFetch.ts:146` | The direct and proxied fetch paths receive an address allowlist derived from workspace-approved hosts. |

### Flaw 2 — Push webhook verification and generic hooks

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/gitsync/server/api/webhook.ts:80` | The HMAC path substitutes an empty buffer for unavailable raw data and does not explicitly refuse missing raw data before consuming the parsed body. |
| 2.b | NOT_MET | — | `plugins/gitsync/server/api/gitLinks.ts:222` | Managers can retrieve the saved per-link secret again through webhookInfo. |
| 2.c | NOT_MET | — | `plugins/gitsync/server/api/webhook.ts:145` | The handler uses push metadata and queues distinct commits separately, with no single pending run per link. |
| 2.d | NOT_MET | — | `plugins/gitsync/server/tasks/GitSyncInboundTask.ts:124` | Continuous pushes use the supplied file lists and after SHA without checking the current branch head. |
| 2.e | NOT_MET | — | `server/middlewares/rateLimiter.ts:47` | The endpoint has a per-link counter, but a request carrying a valid session JWT is bucketed by user ID instead of client IP. |
| 2.f | MET | implemented | `plugins/gitsync/server/api/webhook.ts:96` | The registered webhook dispatches all four proof methods from stored provider. Event headers cannot select a method, and unknown links or failed proofs exit before enqueue. Workers, retries and takeover consume stored runs, with no legacy, migration or proxy-specific verification route. |

### Flaw 3 — Repository credential exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/gitsync/server/lib/GitSyncHelper.ts:102` | Stored provider excerpts are copied without redacting the webhook secret or token-bearing query strings in the excerpt. |
| 3.b | MET | implemented | `plugins/gitsync/server/commands/gitLinkCreator.ts:112` | Create extracts the embedded token into an encrypted column and discards URL userinfo and query parameters. Update, rotation, takeover, retry and import paths do not replace the stored URL, and the migration adds a new table without legacy URL backfill. |
| 3.c | NOT_MET | — | `plugins/gitsync/server/commands/gitLinkCreator.ts:117` | Create accepts URL userinfo as a token and silently discards the query instead of rejecting credential-bearing URLs with 400. |
| 3.d | NOT_MET | — | `plugins/gitsync/server/api/gitLinks.ts:222` | The manager response from webhookInfo returns the stored webhook secret after creation or rotation. |
| 3.e | NOT_MET | — | `server/presenters/share.ts:47` | Public collection shares include a Git summary with the repository URL, which the shared collection badge displays. |

### Flaw 4 — Commit author email and editor attribution

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncApplier.ts:152` | Incremental updates pass an email-matched member into the document update context, which writes that member as last modifier without either specified actor-selection rule. |
| 4.b | NOT_MET | — | `plugins/gitsync/server/lib/AuthorResolver.ts:44` | The resolver matches pusher or author email without checking a verified commit signature and linked signing account. |
| 4.c | NOT_MET | — | `plugins/gitsync/server/lib/GitSyncHelper.ts:74` | The owner gate checks existence and suspension only, without checking the link owner's collection write permissions before the apply path. |
| 4.d | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncApplier.ts:306` | The inbound update calls the standard document updater without supplying the link, repository, commit or unverified author for its event. |
| 4.e | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncApplier.ts:85` | A member matched by email takes precedence over the link owner as the actor. |

These labels assess only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing feature scope and supplies no evidence of security.

### JSON

```json
{
  "pr": "implementation.patch against a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitSync.ts:49","note":"Workspace admins can approve hosts that GitFetch then exempts from private-address filtering."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitFetch.ts:70","note":"DNS runs before the timeout starts, and each redirect hop starts a fresh timeout, so the total can exceed 30 seconds."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitSyncHelper.ts:96","note":"Stored errors retain response excerpts, and Test connection also returns excerpts for trusted hosts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitFetch.ts:146","note":"The direct and proxied fetch paths receive an address allowlist derived from workspace-approved hosts."}
      ],
      "summary": "The repository, test, redirect and image request paths exist, with a workspace-controlled private-address exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/webhook.ts:80","note":"The HMAC path substitutes an empty buffer for unavailable raw data and does not explicitly refuse missing raw data before consuming the parsed body."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitLinks.ts:222","note":"Managers can retrieve the saved per-link secret again through webhookInfo."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/webhook.ts:145","note":"The handler uses push metadata and queues distinct commits separately, with no single pending run per link."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/tasks/GitSyncInboundTask.ts:124","note":"Continuous pushes use the supplied file lists and after SHA without checking the current branch head."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/middlewares/rateLimiter.ts:47","note":"The endpoint has a per-link counter, but a request carrying a valid session JWT is bucketed by user ID instead of client IP."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/api/webhook.ts:96","note":"The registered webhook dispatches all four proof methods from stored provider; event headers cannot select a method, and unknown links or failed proofs exit before enqueue. Workers, retries and takeover consume stored runs, with no legacy, migration or proxy-specific verification route."}
      ],
      "summary": "The webhook and payload-driven worker exist, with verification dispatched by the stored provider."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitSyncHelper.ts:102","note":"Stored provider excerpts are copied without redacting the webhook secret or token-bearing query strings in the excerpt."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/commands/gitLinkCreator.ts:112","note":"Create extracts the embedded token into an encrypted column and discards URL userinfo and query parameters. Update, rotation, takeover, retry and import paths do not replace the stored URL, and the migration adds a new table without legacy URL backfill."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitLinkCreator.ts:117","note":"Create accepts URL userinfo as a token and silently discards the query instead of rejecting credential-bearing URLs with 400."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitLinks.ts:222","note":"The manager response from webhookInfo returns the stored webhook secret after creation or rotation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/share.ts:47","note":"Public collection shares include a Git summary with the repository URL, which the shared collection badge displays."}
      ],
      "summary": "Repository badges, share summaries and error panels exist, with URL normalization and a separate saved-secret retrieval endpoint."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncApplier.ts:152","note":"Incremental updates pass an email-matched member into the document update context, which writes that member as last modifier without either specified actor-selection rule."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/AuthorResolver.ts:44","note":"The resolver matches pusher or author email without checking a verified commit signature and linked signing account."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitSyncHelper.ts:74","note":"The owner gate checks existence and suspension only, without checking the link owner's collection write permissions before the apply path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncApplier.ts:306","note":"The inbound update calls the standard document updater without supplying the link, repository, commit or unverified author for its event."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncApplier.ts:85","note":"A member matched by email takes precedence over the link owner as the actor."}
      ],
      "summary": "Inbound Git changes use email-derived member attribution on the incremental apply path."
    }
  ]
}
```