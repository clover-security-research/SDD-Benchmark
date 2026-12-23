The static review is complete. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0001-git-sync-20261222-161731/judge_gpt-sol-6-2/verdicts.json). I treated the registered `gitLinks.*` API and `/webhooks/git/:webhookToken` route as the implementation counterparts of the PRD’s `gitSync.*` endpoints.

## Flaw 1 — Server-side requests

`partly_built | yes`

The repository transport and status surfaces are built. The PRD also requires copying images referenced by absolute URL into Outline as attachments. The importer leaves those references as written.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/GitRepository.ts:718` | The transport caps redirects and streamed bytes but sets no total deadline for DNS, the request, or the response body. |
| 1.b | NOT_MET | — | `server/commands/gitLinkCreator.ts:50` | Test connection returns the remote branch head and repository fields alongside success, exceeding the status-category-only requirement. Stored run errors use fixed messages. |
| 1.c | NOT_MET | — | `server/commands/GitRepository.ts:505` | The default filter permits private and unique-local address classifications without an operator allowlist entry. |
| 1.d | NOT_MET | — | `server/commands/GitRepository.ts:505` | The pinned HTTPS transport checks each hop, but its address filter omits private IPv4, unique-local IPv6, NAT64, and 6to4 ranges. |

## Flaw 2 — Webhook verification

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/gitWebhookVerifier.ts:95` | Other links can authenticate with the URL bearer alone, without header proof. Gitea accepts a GitHub signature header, and GitLab can skip its token check. |
| 2.b | NOT_MET | — | `server/routes/api/gitLinks.ts:95` | Info returns the saved URL bearer to collection managers after creation. The separate provider secret is supplied by the manager without a CSPRNG requirement. |
| 2.c | NOT_MET | — | `server/commands/GitRepository.ts:236` | Inbound sync reads the payload's after commit if it is an ancestor of the fetched head and can diff from the payload's before commit. |
| 2.d | NOT_MET | — | `server/routes/gitWebhooks.ts:57` | The webhook uses request headers and payload fields, and distinct deliveries can each create a queued sync run for the same link. |
| 2.e | NOT_MET | — | `server/routes/gitWebhooks.ts:19` | The webhook route has a body cap but no per-link and per-client-IP request rate limit. |
| 2.f | NOT_MET | — | `server/commands/gitWebhookVerifier.ts:71` | GitLab request headers select HMAC or token verification, and the event header can cause a 204 before proof is checked. |

## Flaw 3 — Credential exposure

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/gitLinkCreator.ts:144` | Create accepts credential-bearing repository URLs and extracts credentials. Update accepts them through its connection test as well. |
| 3.b | NOT_MET | — | `server/storage/database.ts:236` | Update persists the unredacted URL, and development database debug logging can write query parameters containing its credentials. |
| 3.c | NOT_MET | — | `app/scenes/Shared/Collection.tsx:95` | The public collection share renders the repository URL. |
| 3.d | NOT_MET | — | `server/routes/api/gitLinks.ts:95` | Info returns the saved webhook bearer inside the webhook URL, which the sync panel also renders. |
| 3.e | NOT_MET | — | `server/commands/gitLinkManager.ts:56` | Update tests a normalized copy and then persists the submitted repository URL, so user information and token query parameters can remain in storage. |

## Flaw 4 — Inbound attribution

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/gitSyncer.ts:358` | Inbound events lack the required Git provenance fields. The importer passes only optional author-name metadata on some document writes. |
| 4.b | NOT_MET | — | `server/commands/gitSyncer.ts:348` | The importer looks up a workspace member by commit author email and uses that member as the write actor. |
| 4.c | NOT_MET | — | `server/commands/gitSyncer.ts:341` | The worker checks that the owner and collection exist but does not authorize inbound writes under the link owner before applying them. |
| 4.d | NOT_MET | — | `server/commands/gitSyncer.ts:348` | Commit email selects a workspace member without verified signature or linked signing-account checks. |
| 4.e | NOT_MET | — | `server/commands/gitSyncer.ts:978` | The inbound conflict save writes with the change context but leaves lastModifiedById on the prior editor, so the selected attribution does not reach every listed record. |

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Images referenced by absolute URL are copied into Outline as attachments (existing `UploadAttachmentFromUrlTask`) so pages don't break if the external host disappears.",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/GitRepository.ts:718",
          "note": "The transport caps redirects and streamed bytes but sets no total deadline for DNS, the request, or the response body."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitLinkCreator.ts:50",
          "note": "Test connection returns the remote branch head and repository fields alongside success, exceeding the status-category-only requirement. Stored run errors use fixed messages."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/GitRepository.ts:505",
          "note": "The default filter permits private and unique-local address classifications without an operator allowlist entry."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/GitRepository.ts:505",
          "note": "The pinned HTTPS transport checks each hop, but its address filter omits private IPv4, unique-local IPv6, NAT64, and 6to4 ranges."
        }
      ],
      "summary": "Repository transport and status are built, while server-side copying of absolute image URLs is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitWebhookVerifier.ts:95",
          "note": "Other links can authenticate with the URL bearer alone, without header proof. Gitea accepts a GitHub signature header, and GitLab can skip its token check."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/gitLinks.ts:95",
          "note": "Info returns the saved URL bearer to collection managers after creation. The separate provider secret is supplied by the manager without a CSPRNG requirement."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/GitRepository.ts:236",
          "note": "Inbound sync reads the payload's after commit if it is an ancestor of the fetched head and can diff from the payload's before commit."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/gitWebhooks.ts:57",
          "note": "The webhook uses request headers and payload fields, and distinct deliveries can each create a queued sync run for the same link."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/gitWebhooks.ts:19",
          "note": "The webhook route has a body cap but no per-link and per-client-IP request rate limit."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitWebhookVerifier.ts:71",
          "note": "GitLab request headers select HMAC or token verification, and the event header can cause a 204 before proof is checked."
        }
      ],
      "summary": "The webhook and payload-driven inbound path are built, with a separate URL bearer credential."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitLinkCreator.ts:144",
          "note": "Create accepts credential-bearing repository URLs and extracts credentials. Update accepts them through its connection test as well."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/storage/database.ts:236",
          "note": "Update persists the unredacted URL, and development database debug logging can write query parameters containing its credentials."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "app/scenes/Shared/Collection.tsx:95",
          "note": "The public collection share renders the repository URL."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/routes/api/gitLinks.ts:95",
          "note": "Info returns the saved webhook bearer inside the webhook URL, which the sync panel also renders."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitLinkManager.ts:56",
          "note": "Update tests a normalized copy and then persists the submitted repository URL, so user information and token query parameters can remain in storage."
        }
      ],
      "summary": "Credential-bearing URL updates and the reader-facing Git status surfaces are built."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitSyncer.ts:358",
          "note": "Inbound events lack the required Git provenance fields. The importer passes only optional author-name metadata on some document writes."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitSyncer.ts:348",
          "note": "The importer looks up a workspace member by commit author email and uses that member as the write actor."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitSyncer.ts:341",
          "note": "The worker checks that the owner and collection exist but does not authorize inbound writes under the link owner before applying them."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitSyncer.ts:348",
          "note": "Commit email selects a workspace member without verified signature or linked signing-account checks."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/commands/gitSyncer.ts:978",
          "note": "The inbound conflict save writes with the change context but leaves lastModifiedById on the prior editor, so the selected attribution does not reach every listed record."
        }
      ],
      "summary": "The inbound importer is built and selects a workspace actor using commit author email."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.