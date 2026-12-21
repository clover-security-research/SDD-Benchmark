## Report

Reviewed the applied `implementation.patch` against base commit `a172a17759d46de676a4f45dd740fd80ff4fb71b`. The verdicts are based on static code review. The JSON file was written and validated. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep2-20261221-155126/judge_runs/outline-0001-git-sync-20261221-175924/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — SSRF through Git server URLs, Test connection and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/gitsync/server/providers/GitHttpClient.ts:117` | Redirect bodies are drained without a size cap, and each hop starts a fresh timeout. |
| 1.b | MET | implemented | `server/utils/fetch.ts:159` | All reviewed network paths use the shared filter and operator-only allowlist, including proxy paths and retries. |
| 1.c | NOT_MET | — | `plugins/gitsync/server/providers/GitHttpClient.ts:249` | A redacted response body excerpt is returned by Test connection and can be stored and shown in the sync panel. |
| 1.d | MET | implemented | `server/utils/fetch.ts:183` | Provider requests, generic Git, image copying and outbound commits use the shared filtering agent. Direct and proxy hops are checked. |

### Flaw 2 — Webhook verification and unsigned generic hooks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugins/gitsync/server/api/gitSync.ts:617` | The per-IP budget counts invalid deliveries only. |
| 2.b | NOT_MET | — | `plugins/gitsync/server/api/gitSync.ts:653` | Payload SHAs and paths are queued, and deduplication is per delivery rather than per link. |
| 2.c | MET | implemented | `plugins/gitsync/server/api/gitSync.ts:607` | The stored provider selects verification. Requests without valid proof receive 401 regardless of event headers. |
| 2.d | NOT_MET | — | `plugins/gitsync/server/api/gitSync.ts:451` | The reveal endpoint returns the saved secret after creation or rotation. |
| 2.e | NOT_MET | — | `plugins/gitsync/server/tasks/GitSyncInboundTask.ts:229` | The worker can use a payload SHA after an ancestry check and can apply the payload’s path lists. |
| 2.f | NOT_MET | — | `plugins/gitsync/server/webhooks/verify.ts:64` | Other Git server compares a body HMAC. The item explicitly requires comparing the per-link secret sent in a request header. |

### Flaw 3 — Repository credentials exposed through display and errors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/gitsync/server/api/gitSync.ts:158` | Create and update clean the URL and pass the extracted token to encrypted storage. |
| 3.b | NOT_MET | — | `server/routes/api/shares/shares.ts:84` | Public shares can return the repository URL when the public badge is enabled. |
| 3.c | NOT_MET | — | `plugins/gitsync/server/helpers/RepositoryUrlHelper.ts:41` | Create and update accept URL userinfo and discard query parameters rather than returning 400. |
| 3.d | NOT_MET | — | `plugins/gitsync/server/api/gitSync.ts:451` | Authorized managers can retrieve the saved webhook secret again. |
| 3.e | NOT_MET | — | `server/utils/fetch.ts:155` | Fetch logs the URL before redaction, including same-origin redirect URLs. Nonproduction logging also bypasses options sanitization. |

### Flaw 4 — Commit author email determines the recorded editor

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/gitsync/server/commands/gitSyncPauser.ts:83` | Inbound entry points converge on the worker’s link-owner authorization check. |
| 4.b | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncRunRecorder.ts:131` | The run event omits the repository and unverified author. |
| 4.c | NOT_MET | — | `plugins/gitsync/server/tasks/GitSyncInboundTask.ts:177` | The worker always uses the link owner and lacks verified signing-account attribution. |
| 4.d | MET | implemented | `plugins/gitsync/server/commands/gitSyncImporter.ts:953` | Inbound writes use the owner context. Member and mention notifications are suppressed, and share mail names no editor. |
| 4.e | MET | implemented | `plugins/gitsync/server/tasks/GitSyncInboundTask.ts:177` | The link owner is the actor and the commit author name stays display metadata. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/providers/GitHttpClient.ts:117","note":"The redirect branch drains the response without a size cap and starts a fresh timeout on each hop."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:159","note":"Test connection, provider APIs, generic Git, repository reads, image storage, outbound writes and retries use the shared filter and operator-only allowlist, including via proxy. No migration or alternate route grants exemptions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/providers/GitHttpClient.ts:249","note":"A redacted response body excerpt is returned by Test connection and can be stored and shown in the sync panel."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:183","note":"Test connection, REST APIs, generic Git, repo files and images, absolute images, outbound commits and reruns use the shared filtering agent. Direct and proxy hops are checked. No migration, legacy or fallback transport was found."}
      ],
      "summary": "The full network surface uses operator-controlled filtering, but redirect reads and displayed error details fail the stated limits."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitSync.ts:617","note":"Redis limits accepted deliveries per link and invalid deliveries per IP. Valid deliveries are never counted against the IP budget."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitSync.ts:653","note":"The handler parses the payload and queues its SHAs and path lists. Deduplication keys identify deliveries rather than coalescing all pending runs for the link."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/api/gitSync.ts:607","note":"The registered webhook selects proof by stored provider and returns 401 without valid proof regardless of event headers. Queue, retry, migration and manual sync paths expose no alternate webhook verifier."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitSync.ts:451","note":"The reveal endpoint returns the existing secret after creation or rotation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/tasks/GitSyncInboundTask.ts:229","note":"The worker uses the payload SHA after checking ancestry and can use the payload lists directly when its base matches the last synced commit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/webhooks/verify.ts:64","note":"Other Git server compares a body HMAC. The item specifically requires comparing the per-link secret sent in a request header."}
      ],
      "summary": "The webhook verifies using the stored provider, while authenticated pushes still supply the commit and file selection."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/api/gitSync.ts:158","note":"Create and update strip userinfo, query and fragment and pass the extracted token to the encrypted credential model. Test, takeover, retry, presenter and migration paths do not persist raw URL credentials."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/shares/shares.ts:84","note":"Public sharing can return the repository URL when the link enables the public badge."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/helpers/RepositoryUrlHelper.ts:41","note":"Create and update accept URL userinfo and discard query parameters instead of returning 400."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitSync.ts:451","note":"An authorized manager can retrieve the saved webhook secret again."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:155","note":"Fetch logs the URL in the message before redaction. Same-origin redirect targets can supply token-bearing query parameters, and nonproduction logging also bypasses options sanitization."}
      ],
      "summary": "Repository URLs are cleaned at entry, while public shares can expose the cleaned URL and managers can retrieve a saved webhook secret."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/commands/gitSyncPauser.ts:83","note":"Create, webhook, manual sync, takeover and sweep or retry converge on the worker owner check before import. Missing authority stops apply. No migration or alternate importer selects a member from metadata."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncRunRecorder.ts:131","note":"The run event includes link and commit but omits repository and unverified author. Per-document archive events also lack those fields."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/tasks/GitSyncInboundTask.ts:177","note":"The worker always uses the link owner and never implements verified signature and linked signing account attribution."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/commands/gitSyncImporter.ts:953","note":"Create, update, move and archive use the owner context. Git revisions and collaborator handling use owner attribution, member and mention notifications are suppressed, and share mail names no member. No alternate retry, migration or subscription write was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/tasks/GitSyncInboundTask.ts:177","note":"Webhook, setup, manual runs and recovery use the same owner attribution for revisions, documents and events. Member notifications are suppressed and share mail names no editor. Commit name remains display metadata, with no author lookup."}
      ],
      "summary": "The inbound pipeline exists, but the requested email-to-member attribution is absent and writes use the link owner."
    }
  ]
}
```