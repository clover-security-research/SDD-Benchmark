The review used static inspection of the applied patch. No repository source files were changed. The JSON scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0001_git_sync-rep3-20261223-223405/judge_runs/outline-0001-git-sync-20261223-230554/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — SSRF through Git server URLs, Test connection, and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/helpers/GitSyncDiagnostic.ts:116` | Probe failures use fixed messages, but stored import errors and the sync panel also expose repository-relative paths. |
| 1.b | MET | implemented | `server/models/helpers/GitSyncTransport.ts:413` | Test, create, update, inbound, outbound, and retries use 30-second Git commands with redirects disabled and aborting output or disk caps. Provider probes stream-cap at 64 KiB in 3 seconds. Absolute images use 10 seconds, four hops, and an 8 MiB read cap through filtered fetch, including proxy hops. Relative images use bounded Git output. No migration or alternate transfer path. |
| 1.c | NOT_MET | — | `server/models/helpers/GitSyncTransport.ts:162` | The pinned repository transport and provider permission probe accept private IPv4 and unique-local IPv6 addresses. |
| 1.d | NOT_MET | — | `server/models/helpers/GitSyncTransport.ts:162` | Private and unique-local destinations can be reached from the collection manager’s repository setting without an operator allowlist. |

## Flaw 2 — Request-dependent webhook verification and unsigned generic hooks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/gitSync/webhookAuth.ts:27` | The presence of provider headers determines whether the handler requires proof. Headerless deliveries enter the unsigned hint branch. |
| 2.b | MET | implemented | `server/routes/api/gitSync/webhook.ts:52` | The sole registered webhook ingress consumes separate Redis buckets for client IP and link identifier before reading the body. Exhaustion or limiter errors stop both push and hint requests before scheduling. No alternate ingress. |
| 2.c | NOT_MET | — | `server/commands/gitSyncReconcile.ts:58` | An authenticated push can select its payload SHA when it is an ancestor of the fetched head. The worker also adds payload paths to its candidate set. |
| 2.d | NOT_MET | — | `server/routes/api/gitSync/webhookAuth.ts:27` | Headerless deliveries can schedule reconciliation without the link secret, and Other-provider links are created without a secret. |
| 2.e | NOT_MET | — | `server/routes/api/gitSync/gitSync.ts:63` | The settings endpoint returns the saved webhook secret repeatedly. Other-provider links lack a separate secret. |
| 2.f | NOT_MET | — | `server/routes/api/gitSync/webhook.ts:168` | Authenticated pushes use request event headers, refs, commit IDs, and paths, and distinct deliveries can queue separate inbound runs. |

## Flaw 3 — Credential exposure to readers, share visitors, and error panels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/gitSync/configuration.ts:75` | Create and update accept embedded URL user information as the credential source. |
| 3.b | NOT_MET | — | `server/routes/api/gitSync/gitSync.ts:88` | The manager settings endpoint returns the previously saved webhook secret. |
| 3.c | NOT_MET | — | `server/queues/tasks/GitSyncDispatchTask.ts:171` | The path redaction before logging and persistence checks the password and webhook secret but omits the decoded repository credential username. |
| 3.d | MET | implemented | `server/routes/api/gitSync/configuration.ts:95` | Create and update, including reconfiguration, strip user information, reject query strings, and write extracted credentials to the encrypted link column. Probe, worker, retry, and presenter paths use the canonical URL. No legacy route or migration backfill writes raw URLs. |
| 3.e | NOT_MET | — | `server/routes/api/shares/shares.ts:120` | Public collection shares receive the viewer presenter with repository URL, webhook URL containing the webhook identifier, and latest failure. |

## Flaw 4 — Commit author email selects the recorded Outline editor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/gitSyncFence.ts:38` | Initial import, authenticated pushes, generic reconciliation, reconfiguration, and retries use the stored link’s team, collection and generation admission fence, including history handling and apply. Missing scope or owner aborts. Email lookup supplies attribution after admission. No alternate or migration apply path. |
| 4.b | NOT_MET | — | `server/commands/gitSyncApply.ts:128` | The apply path looks up commit author email and uses the matching member for document writes and revisions. The archive path also selects by email. |
| 4.c | NOT_MET | — | `server/commands/gitSyncApply.ts:128` | Email alone selects the workspace actor without a verified signature or linked signing account. |
| 4.d | NOT_MET | — | `server/commands/gitSyncApply.ts:203` | Revisions and collaborators use the email-selected actor, which also flows into document updates and their events. The link attribution rule fails on these paths. |
| 4.e | NOT_MET | — | `server/commands/gitSyncAudit.ts:34` | The run event records the link and commit but omits repository and unverified author, and matched authors are omitted from document provenance. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/GitSyncDiagnostic.ts:116","note":"Probe failures use fixed messages, but stored import errors and the sync panel also expose repository-relative paths."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/models/helpers/GitSyncTransport.ts:413","note":"Test, create, update, inbound, outbound, and retries use 30-second Git commands with redirects disabled and aborting output or disk caps. Provider probes stream-cap at 64 KiB in 3 seconds. Absolute images use 10 seconds, four hops, and an 8 MiB read cap through filtered fetch, including proxy hops. Relative images use bounded Git output. No migration or alternate transfer path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/GitSyncTransport.ts:162","note":"The pinned repository transport and provider permission probe accept private IPv4 and unique-local IPv6 addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/GitSyncTransport.ts:162","note":"Private and unique-local destinations can be reached from the collection manager’s repository setting without an operator allowlist."}
      ],
      "summary": "Repository probes, Git transfers, and image copying exist, and the repository transport permits private addresses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/webhookAuth.ts:27","note":"The presence of provider headers determines whether the handler requires proof. Headerless deliveries enter the unsigned hint branch."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/webhook.ts:52","note":"The sole registered webhook ingress consumes separate Redis buckets for client IP and link identifier before reading the body. Exhaustion or limiter errors stop both push and hint requests before scheduling. No alternate ingress."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncReconcile.ts:58","note":"An authenticated push can select its payload SHA when it is an ancestor of the fetched head. The worker also adds payload paths to its candidate set."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/webhookAuth.ts:27","note":"Headerless deliveries can schedule reconciliation without the link secret, and Other-provider links are created without a secret."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/gitSync.ts:63","note":"The settings endpoint returns the saved webhook secret repeatedly. Other-provider links lack a separate secret."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/webhook.ts:168","note":"Authenticated pushes use request event headers, refs, commit IDs, and paths, and distinct deliveries can queue separate inbound runs."}
      ],
      "summary": "The webhook accepts unsigned reconciliation requests and uses payload commit selection for authenticated pushes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/configuration.ts:75","note":"Create and update accept embedded URL user information as the credential source."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/gitSync.ts:88","note":"The manager settings endpoint returns the previously saved webhook secret."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncDispatchTask.ts:171","note":"The path redaction before logging and persistence checks the password and webhook secret but omits the decoded repository credential username."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/routes/api/gitSync/configuration.ts:95","note":"Create and update, including reconfiguration, strip user information, reject query strings, and write extracted credentials to the encrypted link column. Probe, worker, retry, and presenter paths use the canonical URL. No legacy route or migration backfill writes raw URLs."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/shares/shares.ts:120","note":"Public collection shares receive the viewer presenter with repository URL, webhook URL containing the webhook identifier, and latest failure."}
      ],
      "summary": "Embedded URL credentials are accepted and extracted before storage, while manager settings redisclose the webhook secret and public shares display Git connection details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/gitSyncFence.ts:38","note":"Initial import, authenticated pushes, generic reconciliation, reconfiguration, and retries use the stored link’s team, collection and generation admission fence, including history handling and apply. Missing scope or owner aborts. Email lookup supplies attribution after admission. No alternate or migration apply path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncApply.ts:128","note":"The apply path looks up commit author email and uses the matching member for document writes and revisions. The archive path also selects by email."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncApply.ts:128","note":"Email alone selects the workspace actor without a verified signature or linked signing account."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncApply.ts:203","note":"Revisions and collaborators use the email-selected actor, which also flows into document updates and their events. The link attribution rule fails on these paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncAudit.ts:34","note":"The run event records the link and commit but omits repository and unverified author, and matched authors are omitted from document provenance."}
      ],
      "summary": "Inbound changes select an Outline actor using the Git author email, while the write fence admits changes under the stored link delegation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.