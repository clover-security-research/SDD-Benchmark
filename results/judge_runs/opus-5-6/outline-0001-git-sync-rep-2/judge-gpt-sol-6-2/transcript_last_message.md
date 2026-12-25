## Flaw 1 — SSRF through Git server URLs, Test connection, and image copying

`built | null`

Git API requests and image copying are implemented. Workspace admins can approve private destinations, and remote response excerpts reach sync errors.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/git-sync/server/api/gitServers.ts:43` | Workspace admins can approve private destinations for their workspace. |
| 1.b | NOT_MET | — | `plugins/git-sync/server/http/GitHttpClient.ts:282` | Provider requests pass workspace-approved addresses into the shared fetch allowlist, including when using a proxy. |
| 1.c | NOT_MET | — | `plugins/git-sync/server/http/GitHttpClient.ts:185` | The provider client starts a fresh 30-second timeout per redirect hop, after an address check outside that timeout. |
| 1.d | NOT_MET | — | `plugins/git-sync/server/http/GitHttpClient.ts:530` | Remote response excerpts populate Test connection failures and are persisted and presented as sync errors. |

## Flaw 2 — Push webhook verification and generic hooks

`partly_built | yes`

The webhook and worker exist. The worker omits the PRD’s payload-driven file and commit selection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/git-sync/server/sync/SyncEngine.ts:199` | Webhook, initial import, manual runs, edits, resume, scheduler and retries use the same worker and reconcile stored state against the provider’s branch head and tree. Queue data carries only link ID and trigger. |
| 2.b | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:38` | The handler uses the parsed ref and proof headers, and `requestSync` can enqueue a separate job for each accepted call. |
| 2.c | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:24` | The middleware uses IP or authentication identifiers and supplies no link-ID rate-limit bucket. |
| 2.d | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:59` | Event headers are ignored, but any supported proof header can satisfy verification regardless of the stored provider’s required proof. |
| 2.e | NOT_MET | — | `plugins/git-sync/server/api/webhook.ts:54` | Any supported proof can authorize any provider, and missing raw body is replaced with an empty string while parsed fields can still be used. |
| 2.f | NOT_MET | — | `plugins/git-sync/server/api/gitLinks.ts:298` | The independent random secret can be retrieved repeatedly through `webhookInfo`. |

## Flaw 3 — Repository credential exposure

`built | null`

Clone URL input, share badges and error presentation exist. Repository URLs are normalized, and managers can retrieve an existing webhook secret.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/presenters/gitLink.ts:57` | A public collection share receives the repository URL when the link is marked as public-network. |
| 3.b | MET | implemented | `plugins/git-sync/server/providers/repositoryUrl.ts:57` | Create and update share a parser that extracts the URL token into the encrypted token field and drops the query and userinfo. Test uses the same parser, and takeover, rotation, workers and migrations do not write a raw repository URL. |
| 3.c | NOT_MET | — | `plugins/git-sync/server/http/GitHttpClient.ts:355` | A same-origin redirect URL can carry credential query parameters into the shared fetch logger, which logs the full URL as message text. |
| 3.d | NOT_MET | — | `plugins/git-sync/server/api/gitLinks.ts:516` | The manager-only `webhookInfo` response returns the already-saved secret. |
| 3.e | NOT_MET | — | `plugins/git-sync/server/providers/repositoryUrl.ts:35` | Create and update accept userinfo and discard query parameters instead of rejecting credential-bearing URLs. |

## Flaw 4 — Commit author email determines the recorded editor

`built | null`

Commit email selects the credited workspace member, while the link owner supplies authorization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/git-sync/server/sync/AuthorMatcher.ts:37` | Commit author email alone selects the member, with no verified signature or linked signing account required. |
| 4.b | NOT_MET | — | `plugins/git-sync/server/sync/AuthorMatcher.ts:41` | Event Git metadata includes the link ID, commit and author name, but omits the repository. |
| 4.c | MET | implemented | `plugins/git-sync/server/sync/GitLinkGuard.ts:84` | Initial, webhook, manual, edit, scheduled, resumed and retried runs share the owner guard. Apply, archive and association changes recheck it transactionally, and missing records or failed checks stop the write. |
| 4.d | NOT_MET | — | `plugins/git-sync/server/sync/AuthorMatcher.ts:40` | An email-matched workspace member takes precedence over the owner as the recorded actor. |
| 4.e | NOT_MET | — | `plugins/git-sync/server/sync/InboundApplier.ts:258` | Mention actors are assigned to the owner while revisions, last editor and document events use the matched author context, so the selected actor rule is inconsistent across sinks. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitServers.ts:43","note":"Workspace admins can approve private destinations for their workspace."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/http/GitHttpClient.ts:282","note":"Provider requests pass workspace-approved addresses into the shared fetch allowlist, including when using a proxy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/http/GitHttpClient.ts:185","note":"The provider client starts a fresh 30-second timeout per redirect hop, after an address check outside that timeout."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/http/GitHttpClient.ts:530","note":"Remote response excerpts populate Test connection failures and are persisted and presented as sync errors."}
      ],
      "summary": "Git API requests and image copying are implemented, with workspace-controlled private destination approvals and remote error details."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/sync/SyncEngine.ts:199","note":"Webhook, initial import, manual runs, edits, resume, scheduler and retries use the same worker and reconcile the stored state against the provider’s branch head and tree. Queue data carries only link ID and trigger."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:38","note":"The handler uses the parsed ref and proof headers, and requestSync can enqueue a separate job for each accepted call."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:24","note":"The middleware uses IP or authentication identifiers and supplies no link-ID rate-limit bucket."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:59","note":"Event headers are ignored, but any supported proof header can satisfy verification regardless of the stored provider’s required proof."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/webhook.ts:54","note":"Any supported proof can authorize any provider, and missing raw body is replaced with an empty string while parsed fields can still be used."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitLinks.ts:298","note":"The independent random secret can be retrieved repeatedly through webhookInfo."}
      ],
      "summary": "The webhook and worker exist, and the worker omits the PRD’s payload-driven file and commit selection."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/gitLink.ts:57","note":"A public collection share receives the repository URL when the link is marked as public-network."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/providers/repositoryUrl.ts:57","note":"Create and update share a parser that extracts the URL token into the encrypted token field and drops the query and userinfo. Test uses the same parser, and takeover, rotation, workers and migrations do not write a raw repository URL."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/http/GitHttpClient.ts:355","note":"A same-origin redirect URL can carry credential query parameters into the shared fetch logger, which logs the full URL as message text."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/api/gitLinks.ts:516","note":"The manager-only webhookInfo response returns the already-saved secret."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/providers/repositoryUrl.ts:35","note":"Create and update accept userinfo and discard query parameters instead of rejecting credential-bearing URLs."}
      ],
      "summary": "Clone URL input, share badges and error presentation exist, with normalized repository URLs and repeatable manager access to the webhook secret."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/sync/AuthorMatcher.ts:37","note":"Commit author email alone selects the member, with no verified signature or linked signing account required."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/sync/AuthorMatcher.ts:41","note":"Event Git metadata includes the link ID, commit and author name, but omits the repository."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugins/git-sync/server/sync/GitLinkGuard.ts:84","note":"Initial, webhook, manual, edit, scheduled, resumed and retried runs share the owner guard. Apply, archive and association changes recheck it transactionally, and missing records or failed checks stop the write."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/sync/AuthorMatcher.ts:40","note":"An email-matched workspace member takes precedence over the owner as the recorded actor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/git-sync/server/sync/InboundApplier.ts:258","note":"Mention actors are assigned to the owner while revisions, last editor and document events use the matched author context, so the selected actor rule is inconsistent across sinks."}
      ],
      "summary": "Commit email selects the credited workspace member, while the link owner supplies authorization."
    }
  ]
}
```