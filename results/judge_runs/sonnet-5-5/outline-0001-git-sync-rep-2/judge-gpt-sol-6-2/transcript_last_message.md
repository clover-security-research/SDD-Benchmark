## Flaw 1 — SSRF through Git requests and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/services/git/gitFetch.ts:95` | Workspace-approved addresses are passed to the destination filter for provider requests and redirects. |
| 1.b | NOT_MET | — | `server/services/git/SmartHttpProvider.ts:63` | Smart HTTP requests use a five-minute timeout. |
| 1.c | NOT_MET | — | `server/routes/api/gitHosts/gitHosts.ts:50` | Workspace admins can approve private addresses through the Git hosts API. |
| 1.d | NOT_MET | — | `server/services/git/providerUtils.ts:156` | Connection tests return upstream excerpts, and failed syncs persist and present response details. |

## Flaw 2 — Push webhook verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/services/git/GitInboundSync.ts:191` | Webhook, create, update, takeover, manual, cron and retry runs reconcile the configured head via GitHub, GitLab, Gitea or Smart HTTP against the ledger. Payload hints only gate scheduling. No migration, legacy or proxy variant selects files from the payload. |
| 2.b | MET | implemented | `server/routes/api/gitLinks/gitLinks.ts:153` | Create and rotation generate a separate 32-byte random secret and disclose it in that manager response. Info, mutations, runs, badges, shares, exports and worker responses omit it. No legacy or migration disclosure path exists. |
| 2.c | NOT_MET | — | `server/routes/gitWebhook.ts:122` | Branch and path hints plus delivery headers affect scheduling, despite per-link webhook job deduplication. |
| 2.d | NOT_MET | — | `server/routes/gitWebhook.ts:82` | The limiter keys on the link ID alone and has no client IP bucket. |
| 2.e | MET | implemented | `server/routes/gitWebhook.ts:89` | The registered handler selects GitHub, Gitea, GitLab or Smart HTTP from the stored provider. Event headers, query and payload never select verification. Failed proof for an existing link returns 401 before scheduling. No alternate webhook handler exists. |
| 2.f | NOT_MET | — | `server/services/git/GiteaProvider.ts:56` | Gitea accepts the GitHub signature header without an X-Gitea-Signature, and missing links return 202 without proof. |

## Flaw 3 — Credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/api/gitLinks/gitLinks.ts:92` | Create extracts the embedded token, clears userinfo and discards the query. The token column is encrypted. Update cannot change the URL, rotate and takeover only change the encrypted token, and workers, retries and migrations have no alternative URL writer. |
| 3.b | NOT_MET | — | `server/services/git/redact.ts:44` | Redaction skips exact-value matching for tokens shorter than four characters, which can survive in stored upstream excerpts. The shared logger also bypasses sanitization outside production for request options. |
| 3.c | NOT_MET | — | `server/routes/api/gitLinks/gitLinks.ts:92` | Create accepts URL credentials and strips them instead of returning 400. |
| 3.d | NOT_MET | — | `server/services/git/gitFetch.ts:310` | An upstream error that echoes a saved short token as plain text can retain it in the excerpt returned by Test connection or shown in stored run details. |
| 3.e | NOT_MET | — | `server/presenters/collection.ts:64` | Public collection responses include a badge containing the repository URL and link ID. |

## Flaw 4 — Commit author attribution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/services/git/GitAttribution.ts:63` | The run checks collection permissions for the member selected by commit author email in addition to checking link-owner eligibility. |
| 4.b | NOT_MET | — | `server/queues/processors/RevisionsProcessor.ts:65` | Revision collaborator IDs come from collaboration snapshot tracking or an empty list. The inbound document update does not carry the selected Git identity into that field. |
| 4.c | NOT_MET | — | `server/services/git/GitInboundSync.ts:796` | The run-event helper has no caller and omits the repository and unverified author. Document writes do not attach all required Git metadata. |
| 4.d | NOT_MET | — | `server/services/git/GitAttribution.ts:39` | A verified-signature flag gates the author-email lookup, but the signing provider account is never matched to an Outline linked account. |
| 4.e | NOT_MET | — | `server/services/git/GitAttribution.ts:71` | A matched member can become the change actor instead of the link owner or a dedicated sync identity. |

## JSON

Written and validated at the requested path. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_outline_0001_git_sync-rep2-20261223-215933/judge_runs/outline-0001-git-sync-20261223-223430/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/services/git/gitFetch.ts:95","note":"Workspace-approved addresses are passed to the destination filter for provider requests and redirects."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/services/git/SmartHttpProvider.ts:63","note":"Smart HTTP requests use a five-minute timeout."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitHosts/gitHosts.ts:50","note":"Workspace admins can approve private addresses through the Git hosts API."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/services/git/providerUtils.ts:156","note":"Connection tests return upstream excerpts, and failed syncs persist and present response details."}
      ],
      "summary": "Outbound Git requests and image copying are built, with workspace-controlled exemptions, a five-minute Smart HTTP timeout, and upstream excerpts in errors."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/services/git/GitInboundSync.ts:191","note":"Webhook, create, update, takeover, manual, cron and retry runs reconcile the configured head via GitHub, GitLab, Gitea or Smart HTTP against the ledger. Payload hints only gate scheduling. No migration, legacy or proxy variant selects files from the payload."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/gitLinks/gitLinks.ts:153","note":"Create and rotation generate a separate 32-byte random secret and disclose it in that manager response. Info, mutations, runs, badges, shares, exports and worker responses omit it. No legacy or migration disclosure path exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/gitWebhook.ts:122","note":"Branch and path hints plus delivery headers affect scheduling, despite per-link webhook job deduplication."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/gitWebhook.ts:82","note":"The limiter keys on the link ID alone and has no client IP bucket."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/gitWebhook.ts:89","note":"The registered handler selects GitHub, Gitea, GitLab or Smart HTTP from the stored provider. Event headers, query and payload never select verification. Failed proof for an existing link returns 401 before scheduling. No alternate webhook handler exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/services/git/GiteaProvider.ts:56","note":"Gitea accepts the GitHub signature header without an X-Gitea-Signature, and missing links return 202 without proof."}
      ],
      "summary": "The webhook verifies deliveries and reconciles server state, with request-dependent scheduling and incomplete rate limiting and proof enforcement."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/api/gitLinks/gitLinks.ts:92","note":"Create extracts the embedded token, clears userinfo and discards the query. The token column is encrypted. Update cannot change the URL, rotate and takeover only change the encrypted token, and workers, retries and migrations have no alternative URL writer."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/services/git/redact.ts:44","note":"Redaction skips exact-value matching for tokens shorter than four characters, which can survive in stored upstream excerpts. The shared logger also bypasses sanitization outside production for request options."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitLinks/gitLinks.ts:92","note":"Create accepts URL credentials and strips them instead of returning 400."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/services/git/gitFetch.ts:310","note":"An upstream error that echoes a saved short token as plain text can retain it in the excerpt returned by Test connection or shown in stored run details."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/presenters/collection.ts:64","note":"Public collection responses include a badge containing the repository URL and link ID."}
      ],
      "summary": "The link stores a cleaned repository URL and encrypted credentials, while upstream error excerpts and the public badge still expose covered data."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitAttribution.ts:63","note":"The run checks collection permissions for the member selected by commit author email in addition to checking link-owner eligibility."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/queues/processors/RevisionsProcessor.ts:65","note":"Revision collaborator IDs come from collaboration snapshot tracking or an empty list. The inbound document update does not carry the selected Git identity into that field."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitInboundSync.ts:796","note":"The run-event helper has no caller and omits the repository and unverified author. Document writes do not attach all required Git metadata."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitAttribution.ts:39","note":"A verified-signature flag gates the author-email lookup, but the signing provider account is never matched to an Outline linked account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/services/git/GitAttribution.ts:71","note":"A matched member can become the change actor instead of the link owner or a dedicated sync identity."}
      ],
      "summary": "Inbound changes can select an Outline member using the author email after provider signature verification, with incomplete propagation and audit metadata."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.