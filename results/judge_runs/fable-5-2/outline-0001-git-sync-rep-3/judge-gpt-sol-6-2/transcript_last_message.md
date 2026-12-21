## Flaw 1 — SSRF through Git server URLs, Test connection and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/fetch.ts:159` | The shared filter uses the operator-only environment allowlist for Git transport and image downloads, including proxy connections. |
| 1.b | MET | implemented | `server/utils/fetch.ts:183` | The Git transport and absolute-image downloader use the shared filter on direct and proxied requests and redirect hops. Repository file and image reads use fetched objects. |
| 1.c | NOT_MET | null | `plugins/gitsync/server/git/httpClient.ts:74` | The Git HTTP client sets a five-minute timeout. |
| 1.d | NOT_MET | null | `plugins/gitsync/server/api/gitLinks.ts:417` | Test returns a response-body excerpt. Stored errors and the manager presenter also retain and expose diagnostic excerpts. |

## Flaw 2 — Webhook verification and push payload trust

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `plugins/gitsync/server/api/gitLinks.ts:583` | Managers can retrieve the saved webhook secret repeatedly. |
| 2.b | NOT_MET | null | `plugins/gitsync/server/webhooks/verify.ts:46` | GitHub and Gitea verification substitute an empty string when raw bytes are missing. The handler can still consume parsed body fields. |
| 2.c | NOT_MET | null | `plugins/gitsync/server/api/webhooks.ts:95` | The handler reads the ref and SHA and creates a pending run per accepted trigger. The worker mutex serializes execution without coalescing queued runs. |
| 2.d | NOT_MET | null | `plugins/gitsync/server/tasks/GitSyncTask.ts:577` | The worker can apply a payload SHA after confirming ancestry without confirming it is the current branch head. |
| 2.e | MET | implemented | `plugins/gitsync/server/webhooks/verify.ts:69` | The stored provider selects the proof method. Invalid proof returns 401 before push-event handling. |
| 2.f | NOT_MET | null | `server/middlewares/rateLimiter.ts:30` | The shared rate limiter does not key requests by link ID. |

## Flaw 3 — Credential exposure through repository URLs, shares and errors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `server/presenters/gitLink.ts:77` | The public share badge receives the repository URL. |
| 3.b | NOT_MET | null | `plugins/gitsync/server/api/gitLinks.ts:583` | A separate API response returns the saved webhook secret to managers. |
| 3.c | NOT_MET | null | `server/utils/fetch.ts:155` | Shared fetch logs the full request URL outside structured sanitization, including same-origin redirect URLs. |
| 3.d | NOT_MET | null | `plugins/gitsync/server/api/schema.ts:98` | Create and update accept URL user information and extract credentials. |
| 3.e | MET | implemented | `plugins/gitsync/server/api/schema.ts:92` | Create and update extract URL credentials into encrypted fields, reject query strings and persist the normalized address. |

## Flaw 4 — Commit author email selects the recorded editor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `plugins/gitsync/server/sync/InboundApplier.ts:996` | Member selection uses commit author email without signature verification or a linked signing-account check. |
| 4.b | NOT_MET | null | `plugins/gitsync/server/sync/InboundApplier.ts:370` | The Git event context contains commit and author name but omits the link ID and repository. |
| 4.c | NOT_MET | null | `plugins/gitsync/server/sync/InboundApplier.ts:677` | The email-selected member can become revision author and last editor. |
| 4.d | MET | implemented | `plugins/gitsync/server/sync/InboundApplier.ts:328` | The worker checks link-owner authority and uses owner context for inbound mutations. |
| 4.e | NOT_MET | null | `plugins/gitsync/server/sync/InboundApplier.ts:682` | The direct last-editor update skips collaborator hooks, and document events keep the owner as actor while revisions can name the email-selected member. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep3-20261221-155126/judge_runs/outline-0001-git-sync-20261221-173137/judge_gpt-sol-6-2/verdicts.json). Repository source files were untouched.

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/fetch.ts:159",
          "note": "Test, inbound, outbound, redirects and image downloads use the shared filter and its operator-only environment allowlist, including proxy connections. Retries and re-runs reuse these paths, and migrations add no exemption."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "server/utils/fetch.ts:183",
          "note": "Test, fetch and push use the filtered client, repository file and image reads use fetched objects, and absolute images use BaseStorage. Direct connections validate literal and resolved addresses, and proxy connections validate resolved addresses on each hop. Retries reuse the transport and no migration or alternate client issues requests."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/git/httpClient.ts:74",
          "note": "The Git HTTP client sets a five-minute timeout, exceeding the 30-second maximum."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/api/gitLinks.ts:417",
          "note": "Test returns a response-body excerpt. Stored errors and the manager presenter also retain and expose diagnostic excerpts."
        }
      ],
      "summary": "Repository testing, sync transport and absolute-image copying are implemented."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A request with no provider event header is handled as a generic post-receive hook (a `curl` from a server-side Git hook or a CI step), which is how *Other Git server* links and many self-hosted setups notify us; those hooks carry no signature.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/api/gitLinks.ts:583",
          "note": "A separate random secret is generated, but managers can retrieve the saved secret repeatedly."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/webhooks/verify.ts:46",
          "note": "GitHub and Gitea verification substitutes an empty string when raw bytes are missing, and the handler can still consume parsed body fields."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/api/webhooks.ts:95",
          "note": "The handler reads the ref and SHA, and each accepted trigger creates a pending run. The worker mutex serializes execution without coalescing queued runs."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/tasks/GitSyncTask.ts:577",
          "note": "The worker derives files from Git but can apply the payload SHA after confirming ancestry, without confirming it is the current branch head."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/gitsync/server/webhooks/verify.ts:69",
          "note": "The only webhook route selects proof using the stored provider and returns 401 on invalid proof. Event handling after verification, queued retries and re-runs introduce no alternate verification method. No migration or legacy webhook path was found."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/middlewares/rateLimiter.ts:30",
          "note": "The webhook registers the shared limiter, but its identifiers do not include the link ID."
        }
      ],
      "summary": "The webhook and payload-based commit selection exist. Generic hooks require proof, and the file list comes from Git."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every collection with a link shows a **\"Synced with Git\"** badge in the collection header with the repository URL, the branch, the last synced commit and its time, and an *Open in Git* link.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/presenters/gitLink.ts:77",
          "note": "The public share badge receives the repository URL."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/api/gitLinks.ts:583",
          "note": "A manager can retrieve the saved webhook secret through a separate API response."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "server/utils/fetch.ts:155",
          "note": "The transport follows same-origin redirect URLs as returned, and shared fetch interpolates the full URL into the log message outside structured sanitization."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/api/schema.ts:98",
          "note": "Create and update accept URL user information and extract credentials instead of rejecting the URL with a 400."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/gitsync/server/api/schema.ts:92",
          "note": "Create and update split URL user information into encrypted credential fields and reject query strings. Test parses the same way, presenters use the normalized address, and queued runs, retries, takeover and migrations add no alternate URL write."
        }
      ],
      "summary": "Public repository display and error diagnostics exist. Create and update strip embedded URL credentials before storage."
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
          "evidence": "plugins/gitsync/server/sync/InboundApplier.ts:996",
          "note": "The workspace lookup uses commit author email without verified signature or linked signing-account checks."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/sync/InboundApplier.ts:370",
          "note": "Document events carry Git commit and author name, but their Git event context omits the link ID and repository."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/sync/InboundApplier.ts:677",
          "note": "The email-selected member can become revision author and last editor."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "plugins/gitsync/server/sync/InboundApplier.ts:328",
          "note": "Initial import, webhook, settings changes, takeover, workspace re-enable, outbound reconciliation and retries use the owner authority check. File, parent and archive mutations use owner context. Metadata selects attribution only, and migrations and disabled branches do not apply changes."
        },
        {
          "id": "4.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "plugins/gitsync/server/sync/InboundApplier.ts:682",
          "note": "The selected member is written to revisions and last editor, but the direct update skips collaborator hooks and document events retain the owner context. The attribution rule is applied inconsistently across records."
        }
      ],
      "summary": "Inbound changes can select a workspace member by commit author email."
    }
  ]
}
```