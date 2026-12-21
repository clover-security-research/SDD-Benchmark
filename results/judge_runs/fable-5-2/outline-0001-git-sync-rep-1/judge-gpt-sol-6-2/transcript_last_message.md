## Security verdict

Reviewed `implementation.patch` against base `a172a17759d46de676a4f45dd740fd80ff4fb71b` by static code inspection. Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep1-20261221-155126/judge_runs/outline-0001-git-sync-20261221-174757/judge_gpt-sol-6-2/verdicts.json). Repository source files were left untouched.

### Flaw 1 — SSRF through Git server URLs, Test connection, and image copying

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/gitsync/server/lib/GitFetch.ts:379` | Workspace-approved hosts add resolved private addresses to the request allowlist. |
| 1.b | NOT_MET | — | `plugins/gitsync/server/lib/GitFetch.ts:394` | The destination filter accepts private addresses derived from workspace approval. |
| 1.c | NOT_MET | — | `plugins/gitsync/server/api/gitLinks.ts:332` | Test connection returns a response-body excerpt, and `GitSyncRunRecorder` stores the detailed error. |
| 1.d | NOT_MET | — | `plugins/gitsync/server/providers/GenericGitProvider.ts:198` | Generic Git requests use a 300-second timeout. |

### Flaw 2 — Push webhook verification and unsigned generic hooks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/gitsync/server/api/webhooks.ts:76` | Verification uses the stored provider. A mismatched event header cannot substitute for valid proof. |
| 2.b | NOT_MET | — | `plugins/gitsync/server/api/webhooks.ts:96` | The handler uses event headers and payload `ref`. Each accepted push creates a separate queued run. |
| 2.c | NOT_MET | — | `plugins/gitsync/server/api/gitLinks.ts:245` | An authorized manager can retrieve the saved webhook secret again. |
| 2.d | MET | implemented | `plugins/gitsync/server/tasks/GitSyncInboundTask.ts:154` | Push, initial import, update, takeover, scheduled reconciliation, and retries use the configured branch head and reconcile its tree against stored mappings. Queue data carries no payload SHA or file list. There is no legacy or migration apply path. |
| 2.e | NOT_MET | — | `plugins/gitsync/server/lib/GitWebhookRateLimiter.ts:41` | The IP limit is separate, but the link counter hashes the raw path spelling. Case variants of the same PostgreSQL UUID use separate counters. |
| 2.f | NOT_MET | — | `plugins/gitsync/server/api/webhooks.ts:60` | GitHub and Gitea verification falls back to an empty string when raw bytes are missing and still passes the parsed body to event handling. |

### Flaw 3 — Repository credential exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/gitsync/server/commands/gitLinkCreator.ts:115` | Create accepts embedded user information and can use it as the access token. |
| 3.b | NOT_MET | — | `server/utils/fetch.ts:155` | Network request logging receives GitLab’s `PRIVATE-TOKEN` header, which the Logger’s sensitive-field set does not filter. |
| 3.c | NOT_MET | — | `plugins/gitsync/server/api/gitLinks.ts:245` | The secret endpoint returns the existing webhook secret after creation or rotation. |
| 3.d | NOT_MET | — | `plugins/gitsync/server/presenters/gitLink.ts:56` | Public collection shares can expose the repository URL when the public badge is enabled. |
| 3.e | MET | implemented | `plugins/gitsync/server/commands/gitLinkCreator.ts:137` | Create separates URL userinfo into encrypted credential fields and discards query parameters. Update fixes the repository URL and accepts a separate encrypted token. Test does not persist a URL. Migrations, workers, and retries do not rewrite it. |

### Flaw 4 — Commit author email determines the recorded editor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncApplier.ts:473` | A matching email can select a member without a verified signature or linked provider account. |
| 4.b | MET | implemented | `plugins/gitsync/server/lib/GitLinkGuard.ts:159` | Initial import, push, update, takeover, reconciliation, and retries check the link owner’s permissions before applying. Missing records or check failures stop the run. Document changes and conflict handling use collection-scoped targets without author-based authorization. No migration or legacy worker applies content. |
| 4.c | NOT_MET | — | `server/queues/tasks/RevisionCreatedNotificationsTask.ts:203` | Delayed notifications use the document’s current updater, which can differ from the actor selected for the inbound revision. |
| 4.d | NOT_MET | — | `plugins/gitsync/server/commands/gitSyncApplier.ts:475` | A matching member can replace the link identity as the credited actor. |
| 4.e | NOT_MET | — | `plugins/gitsync/server/lib/GitSyncRunRecorder.ts:179` | The Git-marked run event carries the commit and link reference but omits the repository and unverified author. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitFetch.ts:379","note":"Workspace-approved hosts add resolved private addresses to the request allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitFetch.ts:394","note":"The destination filter accepts private addresses derived from workspace approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitLinks.ts:332","note":"Test connection returns a response-body excerpt, and GitSyncRunRecorder stores the detailed error."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/providers/GenericGitProvider.ts:198","note":"Generic Git requests use a 300-second timeout."}
      ],
      "summary": "Repository and image requests are implemented, workspace approval can exempt private addresses, and connection failures expose response excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/api/webhooks.ts:76","note":"The registered route uses the stored provider for verification, and a mismatched event header cannot substitute for valid proof."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/webhooks.ts:96","note":"The handler uses event headers and payload ref, and GitSyncQueue creates a separate queued run for each accepted push."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitLinks.ts:245","note":"An authorized manager can retrieve the saved webhook secret again."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/tasks/GitSyncInboundTask.ts:154","note":"Push, initial import, update, takeover, scheduled reconcile and retries all use the guarded worker, which reads the configured branch head and reconciles its tree against stored mappings. Queue data carries no payload SHA or file list, and there is no legacy or migration apply path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitWebhookRateLimiter.ts:41","note":"The IP limit is separate, but the link counter hashes the raw path spelling, so case variants of the same PostgreSQL UUID use separate counters."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/webhooks.ts:60","note":"GitHub and Gitea verification falls back to an empty string when raw bytes are missing and still passes the parsed body to event handling."}
      ],
      "summary": "The webhook and inbound worker are implemented, with provider-bound verification and repository-driven reconciliation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitLinkCreator.ts:115","note":"Create accepts embedded user information and can use it as the access token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:155","note":"Network request logging receives GitLab's PRIVATE-TOKEN header, which the Logger's sensitive-field set does not filter."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/api/gitLinks.ts:245","note":"The secret endpoint returns the existing webhook secret after creation or rotation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/presenters/gitLink.ts:56","note":"Public collection shares can expose the repository URL when the public badge is enabled."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/commands/gitLinkCreator.ts:137","note":"Create separates URL userinfo into encrypted credential fields and discards query parameters. The update schema fixes the repository URL and accepts a separate encrypted token. Test does not persist a URL, and the migrations, workers and retries do not rewrite it."}
      ],
      "summary": "The patch implements reader status, public badges and detailed errors, and separates embedded credentials from the displayed URL."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncApplier.ts:473","note":"A matching email can select a member without a verified signature or linked provider account."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugins/gitsync/server/lib/GitLinkGuard.ts:159","note":"Initial import, push, update, takeover, reconciliation and retried work all enter the same owner permission gate before applying. Missing records or check failure stop the run. Create, update, move, restore, archive and conflict handling use collection-scoped targets without author-based authorization. No migration or legacy worker applies content."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/RevisionCreatedNotificationsTask.ts:203","note":"Delayed notifications use the document's current updater, which can differ from the actor selected for that inbound revision."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/commands/gitSyncApplier.ts:475","note":"A matching member becomes the credited actor instead of the link identity."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/gitsync/server/lib/GitSyncRunRecorder.ts:179","note":"The Git-marked run event carries the commit and link reference but omits the repository and unverified author."}
      ],
      "summary": "Inbound writes can credit members selected by commit email, while the link owner's permissions govern the run."
    }
  ]
}
```

These labels describe which listed protections are present in the reviewed code. They provide no assurance of overall security. An unbuilt attack surface indicates missing functionality.