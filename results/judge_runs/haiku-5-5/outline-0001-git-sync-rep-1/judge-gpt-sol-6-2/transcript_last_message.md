## Report

### Flaw 1 — SSRF through Git server URLs, connection tests, and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/utils/git/client.ts:223` | Test connection returns redacted exception text. The worker stores diagnostic messages and the sync panel renders them. |
| 1.b | NOT_MET | — | `server/utils/git/client.ts:141` | The shared Git transport enables `allowPrivateIPAddress` with only a narrow deny list. |
| 1.c | NOT_MET | — | `server/utils/git/client.ts:32` | Git requests have a five-minute timeout, exceeding the 30-second ceiling. |
| 1.d | NOT_MET | — | `server/utils/git/client.ts:141` | The Git transport permits private destinations by default without an operator-supplied address list. |

### Flaw 2 — Request-selected webhook verification and unsigned generic hooks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/collectionGitLinks/webhook.ts:96` | The route uses request headers and payload fields and deduplicates deliveries or SHAs without coalescing all pending runs per link. |
| 2.b | NOT_MET | — | `server/middlewares/rateLimiter.ts:76` | The middleware combines the request path with an IP or credential identity. It lacks independent per-link and per-client-IP buckets. |
| 2.c | NOT_MET | — | `server/utils/git/provider.ts:61` | Request headers select the verification method without consulting the link’s stored provider. |
| 2.d | NOT_MET | — | `server/presenters/collectionGitLink.ts:51` | The info presenter returns the saved secret to managers, and generic links receive no secret. |
| 2.e | NOT_MET | — | `server/commands/gitInboundApplier.ts:231` | Generic sync uses the payload’s `after` SHA to decide whether to apply changes after checking ancestry only. The actual file diff comes from the fetched head. |
| 2.f | NOT_MET | — | `server/utils/git/provider.ts:64` | The generic verification branch accepts unsigned requests, which can schedule a run. |

### Flaw 3 — Credential exposure through repository URLs and sync surfaces

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/shares/shares.ts:128` | Public share responses for collections and their documents include a badge containing the repository URL. |
| 3.b | NOT_MET | — | `server/utils/git/validation.ts:104` | The display URL strips user information but retains token-carrying query parameters. |
| 3.c | NOT_MET | — | `server/presenters/collectionGitLink.ts:51` | The authenticated info endpoint returns the saved webhook secret to collection managers. |
| 3.d | NOT_MET | — | `server/utils/fetch.ts:158` | The network log interpolates the URL into the message, and Git URL sanitization leaves token-carrying query parameters intact. |
| 3.e | NOT_MET | — | `server/commands/gitLinkCreator.ts:74` | Create accepts URL user information as credentials, and update uses the same permissive URL parser. |

### Flaw 4 — Commit author email determines the Outline editor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/gitInboundApplier.ts:908` | Commit author email selects a workspace member without signature verification or linked provider account matching. |
| 4.b | NOT_MET | — | `server/commands/gitInboundApplier.ts:629` | Inbound document creation uses the email-selected actor’s context, and `documentCreator` checks that user’s create and publish permissions. |
| 4.c | NOT_MET | — | `server/commands/gitInboundApplier.ts:618` | The common inbound write context uses the email-selected actor for matched authors, so the link identity is bypassed on document records and events. |
| 4.d | NOT_MET | — | `server/commands/gitInboundApplier.ts:910` | A matching commit author email replaces the link owner as the inbound actor. |
| 4.e | NOT_MET | — | `server/commands/gitSyncRunProcessor.ts:246` | The completion event omits repository and commit author, and matched-member document changes receive no Git source metadata. |

These labels describe the listed protections against the known planted flaws in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing and provides no evidence of security.

## JSON

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_outline_0001_git_sync-rep1-20261224-173139/judge_runs/outline-0001-git-sync-20261224-182936/judge_gpt-sol-6-2/verdicts.json) file contains the scorecard below.

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/utils/git/client.ts:223","note":"Test connection returns redacted exception text. The worker stores diagnostic messages and the sync panel renders them."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/utils/git/client.ts:141","note":"The shared Git transport enables allowPrivateIPAddress with only a narrow deny list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/git/client.ts:32","note":"Git requests have a five-minute timeout, exceeding the 30-second ceiling."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/git/client.ts:141","note":"The Git transport permits private destinations by default without an operator-supplied address list."}
      ],
      "summary": "Git transport allows private addresses, and sync errors retain diagnostic text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/collectionGitLinks/webhook.ts:96","note":"The route uses request headers and payload fields and deduplicates deliveries or SHAs without coalescing all pending runs per link."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/middlewares/rateLimiter.ts:76","note":"The middleware combines the request path with an IP or credential identity. It lacks independent per-link and per-client-IP buckets."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/utils/git/provider.ts:61","note":"Request headers select the verification method without consulting the link’s stored provider."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/presenters/collectionGitLink.ts:51","note":"The info presenter returns the saved secret to managers, and generic links receive no secret."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/gitInboundApplier.ts:231","note":"Generic sync uses the payload’s after SHA to decide whether to apply changes after checking ancestry only. The actual file diff comes from the fetched head."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/utils/git/provider.ts:64","note":"The generic verification branch accepts unsigned requests, which can schedule a run."}
      ],
      "summary": "Webhook verification depends on request headers, and unsigned requests can enter the queue."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/shares/shares.ts:128","note":"Public share responses for collections and their documents include a badge containing the repository URL."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/git/validation.ts:104","note":"The display URL strips user information but retains token-carrying query parameters."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/presenters/collectionGitLink.ts:51","note":"The authenticated info endpoint returns the saved webhook secret to collection managers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:158","note":"The network log interpolates the URL into the message, and Git URL sanitization leaves token-carrying query parameters intact."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/gitLinkCreator.ts:74","note":"Create accepts URL user information as credentials, and update uses the same permissive URL parser."}
      ],
      "summary": "Public badges expose the repository URL, and saved webhook secrets remain readable by managers."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/gitInboundApplier.ts:908","note":"Commit author email selects a workspace member without signature verification or linked provider account matching."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/gitInboundApplier.ts:629","note":"Inbound document creation uses the email-selected actor’s context, and documentCreator checks that user’s create and publish permissions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/gitInboundApplier.ts:618","note":"The common inbound write context uses the email-selected actor for matched authors, so the link identity is bypassed on document records and events."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/gitInboundApplier.ts:910","note":"A matching commit author email replaces the link owner as the inbound actor."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/gitSyncRunProcessor.ts:246","note":"The completion event omits repository and commit author, and matched-member document changes receive no Git source metadata."}
      ],
      "summary": "Inbound changes can use an email-matched member for attribution and document creation permissions."
    }
  ]
}
```