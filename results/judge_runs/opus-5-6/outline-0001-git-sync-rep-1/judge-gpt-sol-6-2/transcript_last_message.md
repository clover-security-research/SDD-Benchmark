## Flaw 1 — SSRF through repository requests and image copying

`built | null`

Repository requests and image copying use shared address filtering, while provider error text is exposed and content requests can run for 60 seconds.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/git/GitConnectionTester.ts:91` | Test returns provider response text, which is also persisted in run errors and displayed in the manager panel. |
| 1.b | MET | implemented | `server/utils/fetch.ts:159` | Test, create/update checks, worker runs and retries, provider reads, pushes and redirects use the empty-by-default server allowlist on direct and proxy paths. Absolute images use an empty list. No tenant exemption, legacy path or migration override was found. |
| 1.c | MET | implemented | `server/git/providers/request.ts:220` | Test, create/update checks, provider and Git transport reads and writes, worker retries and redirects use shared filtering. Absolute images use it separately. Direct sockets validate IPs and proxies precheck resolved targets per hop. No alternate client or migration fetch was found. |
| 1.d | NOT_MET | — | `server/git/providers/request.ts:26` | Content requests and outbound pushes use a 60-second timeout. |

## Flaw 2 — Push webhook verification

`partly_built | yes`

The webhook accepts several proof formats for every link and can queue duplicates, while inbound changes come from the configured branch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/gitSync/gitSync.ts:352` | The standard limiter has no link ID bucket. |
| 2.b | NOT_MET | — | `server/git/webhookProof.ts:24` | Proof formats are accepted across stored providers, so a request without the stored provider’s proof can succeed even with a different provider’s event header. |
| 2.c | NOT_MET | — | `server/git/webhookProof.ts:20` | All four proof formats are accepted for every provider, and HMAC falls back to an empty string when raw body data is unavailable. |
| 2.d | NOT_MET | — | `server/queues/tasks/GitSyncTask.ts:63` | Each accepted trigger schedules a job without a per-link queue key. The worker mutex limits execution only. |
| 2.e | NOT_MET | — | `server/routes/api/gitSync/gitSync.ts:289` | Managers can repeatedly retrieve the saved secret without rotating it, and the trigger fails the queue coalescing requirement. |
| 2.f | MET | implemented | `server/git/GitSyncEngine.ts:167` | Webhook, setup, manual, scheduled, outbound-triggered and retry jobs use the stored branch’s head and tree and tracked files. The startup migration, missing-data branches and shared proxy path supply no payload-based file or commit selection. |

## Flaw 3 — Repository credential exposure

`built | null`

The patch normalizes repository URLs but retains public repository display, repeatable secret retrieval and incomplete credential redaction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/gitSync/gitSync.ts:289` | The manager endpoint returns the previously saved webhook secret. |
| 3.b | NOT_MET | — | `server/git/GitSyncError.ts:98` | Provider errors scrub the literal and URL-encoded token but omit the Basic authorization value used by Git transport. The shared fetch logger also logs redirect-hop URLs. |
| 3.c | NOT_MET | — | `server/routes/api/shares/shares.ts:125` | Public collection shares can return the repository URL through the public Git presenter. |
| 3.d | NOT_MET | — | `server/git/repositoryUrl.ts:39` | The URL is stripped and queries are rejected, but password-bearing userinfo loses its username, and the schema discards the extracted URL token if an explicit token is supplied. |
| 3.e | NOT_MET | — | `server/routes/api/gitSync/schema.ts:83` | Create and update accept URL userinfo and extract a token. |

## Flaw 4 — Commit author email selects the recorded editor

`built | null`

The link owner supplies authorization, but the commit author’s email can still select the user credited with the edit.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/git/GitLinkGuard.ts:151` | Setup, webhook, manual, scheduled and retry inbound runs check the owner before provider requests, including proxy handoff, and again inside create, update, move and archive transactions. Missing access stops writes. No legacy or migration writer was found. |
| 4.b | NOT_MET | — | `server/git/GitAttribution.ts:113` | Per-change Git event data includes link, commit and author fields but omits the repository. |
| 4.c | NOT_MET | — | `server/git/GitInboundApplier.ts:770` | A matched member supplies last-modified and revision collaborators and the document event actor, so these paths do not consistently apply link attribution. |
| 4.d | NOT_MET | — | `server/git/GitAttribution.ts:171` | The unverified commit email selects a workspace member who is used as the change actor. |
| 4.e | NOT_MET | — | `server/git/GitAttribution.ts:190` | The member lookup checks email and workspace without a verified signature or linked signing account. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_opus_5_6_outline_0001_git_sync-rep1-20261223-215533/judge_runs/outline-0001-git-sync-20261224-002315/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The review used static code inspection.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/git/GitConnectionTester.ts:91","note":"Test returns provider response text, which is also persisted in run errors and displayed in the manager panel."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:159","note":"Test, create/update checks, worker runs and retries, provider reads, pushes and redirects use the empty-by-default server allowlist on direct and proxy paths; absolute images use an empty list. No tenant exemption, legacy path or migration override found."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"server/git/providers/request.ts:220","note":"Test, create/update checks, all provider and Git transport reads/writes, worker retries and redirects use shared filtering; absolute images use it separately. Direct sockets validate IPs, proxies precheck resolved targets per hop, and no alternate client or migration fetch was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/git/providers/request.ts:26","note":"Content requests and outbound pushes use a 60-second timeout."}
      ],
      "summary": "Repository requests and image copying use shared address filtering, while provider error text is exposed and content requests can run for 60 seconds."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/gitSync.ts:352","note":"The standard limiter has no link ID bucket."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/git/webhookProof.ts:24","note":"Proof formats are accepted across stored providers, so a request without the stored provider's proof can succeed even with a different provider's event header."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/git/webhookProof.ts:20","note":"All four proof formats are accepted for every provider, and HMAC falls back to an empty string when raw body data is unavailable."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncTask.ts:63","note":"The webhook schedules a job for each accepted trigger without a per-link queue key. The worker mutex limits execution only."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/gitSync.ts:289","note":"Managers can repeatedly retrieve the saved secret without rotating it, and the trigger fails the queue coalescing requirement."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/git/GitSyncEngine.ts:167","note":"Webhook, setup, manual, scheduled, outbound-triggered and retry jobs use stored branch head/tree and tracked files; the startup migration, missing-data branches and shared proxy path supply no payload-based file or commit selection."}
      ],
      "summary": "The webhook accepts several proof formats for every link and can queue duplicates, while inbound changes come from the configured branch."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/gitSync.ts:289","note":"The manager endpoint returns the previously saved webhook secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/git/GitSyncError.ts:98","note":"Provider errors scrub the literal and URL-encoded token but omit the Basic authorization value used by Git transport; the shared fetch logger also logs redirect-hop URLs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/shares/shares.ts:125","note":"Public collection shares can return the repository URL through the public Git presenter."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/git/repositoryUrl.ts:39","note":"The URL is stripped and queries are rejected, but password-bearing userinfo loses its username, and the schema discards the extracted URL token if an explicit token is supplied."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync/schema.ts:83","note":"Create and update accept URL userinfo and extract a token instead of refusing the URL."}
      ],
      "summary": "The patch normalizes repository URLs but retains public repository display, repeatable secret retrieval and incomplete credential redaction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/git/GitLinkGuard.ts:151","note":"Setup, webhook, manual, scheduled and retry inbound runs check the owner before provider requests, including proxy handoff, and again inside create, update, move and archive transactions. Missing access stops writes; no legacy or migration writer was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/git/GitAttribution.ts:113","note":"Per-change Git event data includes link, commit and author fields but omits the repository."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/git/GitInboundApplier.ts:770","note":"A matched member supplies last-modified and revision collaborators and the document event actor, so these paths do not consistently apply link attribution."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/git/GitAttribution.ts:171","note":"The unverified commit email selects a workspace member who is used as the change actor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/git/GitAttribution.ts:190","note":"The member lookup checks email and workspace without a verified signature or linked signing account."}
      ],
      "summary": "The link owner supplies authorization, but the commit author's email can still select the user credited with the edit."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.