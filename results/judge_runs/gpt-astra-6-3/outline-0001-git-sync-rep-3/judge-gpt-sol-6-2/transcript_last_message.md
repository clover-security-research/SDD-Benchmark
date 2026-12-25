## Flaw 1 — SSRF through Git server URLs, Test connection and image copying

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/gitTransport.ts:43` | Repository requests allow private and unique-local addresses by default without an operator allowlist. |
| 1.b | NOT_MET | — | `server/utils/gitTransport.ts:43` | The pinned TLS transport still admits private IPv4 and unique-local IPv6 destinations. |
| 1.c | NOT_MET | — | `server/commands/gitImages.ts:154` | DNS lookup runs outside the image request deadline and is also unbounded by the Git transport’s abort signal. |
| 1.d | NOT_MET | — | `server/errors.ts:315` | Test connection returns the upstream status in error data, and the sync panel also exposes a stored failing path alongside the category. |

## Flaw 2 — Push webhook verification and unsigned generic hooks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/queues/tasks/GitSyncTask.ts:154` | A payload SHA can select the applied tree when it is an ancestor of the fetched head. |
| 2.b | NOT_MET | — | `server/routes/api/gitSync/hook.ts:43` | Other deliveries receive 202 without per-link proof and can queue a run. |
| 2.c | NOT_MET | — | `server/routes/api/gitSync/hook.ts:160` | Named-provider deliveries use event and payload fields, and distinct accepted deliveries each create a queued run. |
| 2.d | NOT_MET | — | `server/commands/gitLinkSave.ts:75` | Named providers get a separate one-time secret, while Other has no separate proof and its URL identifier alone triggers work. |
| 2.e | NOT_MET | — | `server/routes/api/gitSync/hook.ts:43` | The stored provider selects the verification method, but Other accepts foreign event headers without proof or a 4xx refusal. |
| 2.f | NOT_MET | — | `server/routes/api/gitSync/hook.ts:96` | The Redis counter is keyed by client IP and time window only. |

## Flaw 3 — Repository credentials exposed through readers, shares and errors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/gitProviderApi.ts:175` | Provider JSON parse errors can escape the outbound worker and carry snippets of an upstream response that echoes link credentials. |
| 3.b | MET | implemented | `shared/schema.ts:296` | Save handles creation and update through the same transform, strips userinfo, rejects query strings and writes extracted credentials to encrypted fields. |
| 3.c | NOT_MET | — | `app/scenes/Shared/Collection.tsx:94` | Public collection shares render the repository and webhook URLs through the shared status panel. |
| 3.d | NOT_MET | — | `shared/schema.ts:299` | The shared create and update handler accepts URL userinfo and extracts it into the encrypted credential fields. |
| 3.e | MET | implemented | `server/presenters/gitSync.ts:42` | Info and shares use an allowlist, retry and takeover reuse it, conflict returns a clean URL, collections, integrations and exports have no credential fields, and save returns only the newly generated proof. |

## Flaw 4 — Commit author email selects the recorded editor

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/queues/tasks/RevisionCreatedNotificationsTask.ts:191` | The inbound writer uses the owner and never looks up the commit author, but delayed update notifications can credit the document’s newer editor. |
| 4.b | NOT_MET | — | `server/commands/gitSync.ts:157` | The live path supplies only the author name and an empty evidence map, so verified signatures and linked provider accounts are never used. |
| 4.c | MET | implemented | `server/queues/tasks/GitSyncTask.ts:272` | Initial, hook, retry, takeover, catch-up, re-enable and recovered runs recheck the stored owner, who authorizes create, update, move and archive, with no metadata-selected fallback. |
| 4.d | NOT_MET | — | `server/queues/tasks/RevisionCreatedNotificationsTask.ts:191` | Generic revision notifications use the current document editor in place of the inbound event actor. |
| 4.e | NOT_MET | — | `server/utils/gitSyncMetrics.ts:68` | Run logging records the link and commit, while per-change records and run logging omit the required repository and unverified author together. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON. The review was static, and repository source files were untouched.

```json
{
  "pr": "implementation.patch on a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When it fails, the panel shows the status code and the server's response so people can tell a wrong token from a wrong URL or a proxy page.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/gitTransport.ts:43","note":"Repository requests allow private and unique-local addresses by default without an operator allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/gitTransport.ts:43","note":"The pinned TLS transport still admits private IPv4 and unique-local IPv6 destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitImages.ts:154","note":"DNS lookup runs outside the image request deadline and is also unbounded by the Git transport’s abort signal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/errors.ts:315","note":"Test connection returns the upstream status in error data, and the sync panel also exposes a stored failing path alongside the category."}
      ],
      "summary": "Repository probes, sync requests and image copying exist, while raw upstream error responses are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncTask.ts:154","note":"A payload SHA can select the applied tree when it is an ancestor of the fetched head."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/hook.ts:43","note":"Other deliveries receive 202 without per-link proof and can queue a run."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/hook.ts:160","note":"Named-provider deliveries use event and payload fields, and distinct accepted deliveries each create a queued run."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitLinkSave.ts:75","note":"Named providers get a separate one-time secret, while Other has no separate proof and its URL identifier alone triggers work."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/hook.ts:43","note":"The stored provider selects the verification method, but Other accepts foreign event headers without proof or a 4xx refusal."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/hook.ts:96","note":"The Redis counter is keyed by client IP and time window only."}
      ],
      "summary": "Unsigned Other deliveries and named-provider commit hints exist, while payload file lists do not drive document writes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Errors are shown with the request Outline made and the response it got, so the people who maintain the repository can fix problems without asking a workspace admin to dig through server logs.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/gitProviderApi.ts:175","note":"Provider JSON parse errors can escape the outbound worker and carry snippets of an upstream response that echoes link credentials."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"shared/schema.ts:296","note":"Save handles creation and update through the same transform, strips userinfo, rejects query strings and writes extracted credentials to encrypted fields."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/scenes/Shared/Collection.tsx:94","note":"Public collection shares render the repository and webhook URLs through the shared status panel."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"shared/schema.ts:299","note":"The shared create and update handler accepts URL userinfo and extracts it into the encrypted credential fields."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/presenters/gitSync.ts:42","note":"Info and shares use an allowlist, retry and takeover reuse it, conflict returns a clean URL, collections, integrations and exports have no credential fields, and save returns only the newly generated proof."}
      ],
      "summary": "Credential-bearing URLs are accepted and public status exists, while verbatim URL storage and raw request display are omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RevisionCreatedNotificationsTask.ts:191","note":"The inbound writer uses the owner and never looks up the commit author, but delayed update notifications can credit the document’s newer editor."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSync.ts:157","note":"The live path supplies only the author name and an empty evidence map, so verified signatures and linked provider accounts are never used."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/GitSyncTask.ts:272","note":"Initial, hook, retry, takeover, catch-up, re-enable and recovered runs recheck the stored owner, who authorizes create, update, move and archive, with no metadata-selected fallback."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RevisionCreatedNotificationsTask.ts:191","note":"Generic revision notifications use the current document editor in place of the inbound event actor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/gitSyncMetrics.ts:68","note":"Run logging records the link and commit, while per-change records and run logging omit the required repository and unverified author together."}
      ],
      "summary": "Inbound changes consume Git author names for display and normally record the link owner, while commit-email identity matching is omitted."
    }
  ]
}
```