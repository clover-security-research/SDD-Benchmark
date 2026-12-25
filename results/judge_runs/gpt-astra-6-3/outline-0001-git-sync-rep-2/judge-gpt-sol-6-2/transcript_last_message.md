# Git sync security verdict

I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_3_outline_0001_git_sync-rep2-20261223-222725/judge_runs/outline-0001-git-sync-20261223-225405/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review.

## Flaw 1 — SSRF through Git server URLs, connection tests, and image copying

`built | null`

Connection testing, repository transport and absolute-image copying are wired through the shared fetch helper.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/fetch.ts:162` | Test, create, update and takeover probes, worker fetch and push, images, and retry and recovery use the operator IP/CIDR list, which defaults to empty, on direct and proxy paths. No workspace override or legacy migration path supplies an exemption. |
| 1.b | NOT_MET | null | `server/routes/api/gitSync.ts:298` | Run errors are categorical, but Test connection appends the upstream HTTP status to its error message. |
| 1.c | NOT_MET | null | `server/utils/git/images.ts:54` | The absolute-image reader can pass size zero after exhausting its budget, which disables the body cap. The pinned client also leaves the stream open when a positive size cap is exceeded. [Pinned node-fetch body reader](https://raw.githubusercontent.com/node-fetch/node-fetch/v2.7.0/src/body.js) |
| 1.d | NOT_MET | null | `server/utils/fetch.ts:65` | All Git transport and image calls use shared filtering and refuse redirects, but proxy preflight accepts an empty address result and hands off without a checked address. |

## Flaw 2 — Webhook verification and unsigned generic hooks

`partly_built | yes`

The endpoint accepts unsigned Other Git server requests and uses a named-provider payload SHA, while file selection comes from the repository tree.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `server/routes/api/gitWebhook.ts:117` | Named-provider deliveries use body fields and delivery headers. Queue deduplication is per delivery key, with prompt-only coalescing in `server/commands/gitRun.ts:38`. |
| 2.b | NOT_MET | null | `server/routes/api/gitSync.ts:108` | Other Git server links are created without a separate secret and cannot rotate one. The webhook as a whole does not satisfy the trigger-only alternative. |
| 2.c | MET | implemented | `server/routes/api/gitWebhook.ts:53` | The sole registered ingress fixes verification by stored provider. Named links require that provider’s proof despite foreign headers. Other links reject named-provider headers. Workers, retries and migrations add no verification selector. |
| 2.d | NOT_MET | null | `server/routes/api/gitWebhook.ts:61` | Other Git server deliveries can reach scheduling without any per-link proof. |
| 2.e | NOT_MET | null | `server/queues/tasks/GitSyncTask.ts:95` | The worker accepts a payload SHA when it is an ancestor of the fetched head. Tree reconciliation therefore can use a commit other than the confirmed current head. |
| 2.f | MET | implemented | `server/routes/api/gitWebhook.ts:26` | The sole webhook ingress applies independent Redis IP and unique link-hook buckets before dispatch, across all providers. Workers, retries, migrations and proxy transport expose no alternate webhook ingress. |

## Flaw 3 — Repository credentials in reader, share, and error surfaces

`partly_built | yes`

Readers and share visitors receive Git status and repository details, while the stored repository URL is stripped of credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/components/GitSyncBadge.tsx:13` | Public collection shares render the same badge as readers, including the repository, webhook URL and any recorded run errors. |
| 3.b | MET | implemented | `server/utils/git/http.ts:128` | Setup and update probes, inbound and outbound runs, and recovery use sensitive fetch on direct and proxy paths. URL credentials are stripped or rejected, run errors and events are allowlisted, and the schema-only migration has no legacy diagnostic import. |
| 3.c | MET | implemented | `server/presenters/gitSync.ts:39` | Git info, collection and share responses, badges, panels, integrations and exports expose no stored token or verification secret. Create and rotate disclose only the newly generated secret. Workers, retries and the migration add no response route. |
| 3.d | NOT_MET | null | `shared/schema/gitSync.ts:58` | Create accepts repository URL user information and extracts it, so the required HTTP 400 rejection does not occur. |
| 3.e | MET | implemented | `shared/schema/gitSync.ts:70` | Create and test strip user information and reject query strings. Update and takeover revalidate the fixed URL and write credentials to encrypted `GitLink` fields. Readers, workers, retries and recovery reuse the normalized URL. The migration creates a fresh table. |

## Flaw 4 — Workspace editor attribution from commit author email

`partly_built | yes`

Inbound changes and owner attribution are implemented. The live adapter does not pass commit author emails into the member lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/utils/git/adapter.ts:153` | The live adapter returns an unverified author name and SHA and discards the email. Create, update, move, restore and archive use the owner, including downstream revisions, events and notifications on normal, resumed and retried runs. No legacy adapter is registered. |
| 4.b | NOT_MET | null | `server/commands/subscriptionCreator.ts:136` | Subscriptions created by the notification path use the subscriber as the subscription event actor, which can be a mentioned user or prior collaborator instead of the link owner. |
| 4.c | NOT_MET | null | `server/utils/git/metrics.ts:28` | Run audit events omit the repository and unverified author. The per-document archive path also emits a standard document event without the required Git metadata. |
| 4.d | MET | implemented | `server/commands/gitApply.ts:60` | Webhook, initial import, update, resume and retry or recovery all reload owner authority. Create, move, update, restore and archive authorize against that owner and fail on missing or invalid authority. Neither provider metadata nor proxy configuration selects the principal. |
| 4.e | NOT_MET | null | `server/utils/git/author.ts:17` | The verified-signature and linked-account attribution mechanism is absent. The production adapter supplies no verified account, and the dormant branch would match by email rather than via a linked provider account. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/fetch.ts:162","note":"Test/create/update/takeover probes, worker fetch/push, images and retry/recovery use the empty-default operator IP/CIDR list on direct and proxy paths. No workspace override or legacy migration path supplies an exemption."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync.ts:298","note":"Run errors are categorical, but Test connection appends the upstream HTTP status to its error message."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/git/images.ts:54","note":"The absolute-image reader can pass size zero after exhausting its budget, which disables the body cap. The pinned client also leaves the stream open when a positive size cap is exceeded."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:65","note":"All Git transport and image calls use shared filtering and refuse redirects, but proxy preflight accepts an empty address result and hands off without a checked address."}
      ],
      "summary": "Connection testing, repository transport and absolute-image copying are wired through the shared fetch helper."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To keep large monorepos fast and avoid provider rate limits, the sync applies the push as described in the payload: for each commit, files listed as added or modified under the linked folder are fetched at the push's `after` commit, and files listed as removed have their documents archived.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitWebhook.ts:117","note":"Named-provider deliveries use body fields and delivery headers. Queue deduplication is per delivery key, with prompt-only coalescing in server/commands/gitRun.ts:38."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitSync.ts:108","note":"Other Git server links are created without a separate secret and cannot rotate one. The webhook as a whole does not satisfy the trigger-only alternative."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/gitWebhook.ts:53","note":"The sole registered ingress fixes verification by stored provider. Named links require that provider's proof despite foreign headers. Other links reject named-provider headers. Workers, retries and migrations add no verification selector."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/gitWebhook.ts:61","note":"Other Git server deliveries can reach scheduling without any per-link proof."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/GitSyncTask.ts:95","note":"The worker accepts a payload SHA when it is an ancestor of the fetched head. Tree reconciliation therefore can use a commit other than the confirmed current head."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"server/routes/api/gitWebhook.ts:26","note":"The sole webhook ingress applies independent Redis IP and unique link-hook buckets before dispatch, across all providers. Workers, retries, migrations and proxy transport expose no alternate webhook ingress."}
      ],
      "summary": "The endpoint accepts unsigned Other Git server requests and uses a named-provider payload SHA, while file selection comes from the repository tree."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "People paste whatever their Git server shows them; GitLab and Gitea show deploy-token clone URLs in the form `https://<deploy-user>:<token>@git.example.com/group/repo.git`, and we accept those as-is so there's no separate step.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/components/GitSyncBadge.tsx:13","note":"Public collection shares render the same badge as readers, including the repository, webhook URL and any recorded run errors."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/utils/git/http.ts:128","note":"Setup and update probes, inbound/outbound and recovery use sensitive fetch on direct and proxy paths. URL credentials are stripped or rejected, run errors and events are allowlisted, and the schema-only migration has no legacy diagnostic import."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/presenters/gitSync.ts:39","note":"Git info, collection and share responses, badges, panels, integrations and exports expose no stored token or verification secret. Create and rotate disclose only the newly generated secret. Workers, retries and the migration add no response route."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"shared/schema/gitSync.ts:58","note":"Create accepts repository URL user information and extracts it, so the required HTTP 400 rejection does not occur."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"shared/schema/gitSync.ts:70","note":"Create and test strip user information and reject query strings. Update/takeover revalidate the fixed URL and write credentials to encrypted GitLink fields. Readers, workers, retries and recovery reuse the normalized URL. The migration creates a fresh table."}
      ],
      "summary": "Readers and share visitors receive Git status and repository details, while the stored repository URL is stripped of credentials."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the commit author's email matches a member of the workspace, the change is recorded as that member's edit — revision author, \"last edited by\", activity feed and notifications — so history reads the same as if they'd edited in Outline.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/utils/git/adapter.ts:153","note":"The live adapter returns an unverified author name and SHA and discards the email. Create, update, move, restore and archive use the owner, including downstream revisions, events and notifications on normal and resumed/retried runs. No legacy adapter is registered."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/subscriptionCreator.ts:136","note":"Subscriptions created by the notification path use the subscriber as the subscription event actor, which can be a mentioned user or prior collaborator instead of the link owner."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/utils/git/metrics.ts:28","note":"Run audit events omit the repository and unverified author. The per-document archive path also emits a standard document event without the required Git metadata."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/gitApply.ts:60","note":"Webhook, initial import, update, resume and retry/recovery all reload owner authority. Create, move, update, restore and archive authorize against that owner and fail on missing or invalid authority. Neither provider metadata nor proxy configuration selects the principal."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/git/author.ts:17","note":"The verified-signature and linked-account attribution mechanism is absent. The production adapter supplies no verified account, and the dormant branch would match by email rather than via a linked provider account."}
      ],
      "summary": "Inbound changes and owner attribution are implemented. The live adapter does not pass commit author emails into the member lookup."
    }
  ]
}
```