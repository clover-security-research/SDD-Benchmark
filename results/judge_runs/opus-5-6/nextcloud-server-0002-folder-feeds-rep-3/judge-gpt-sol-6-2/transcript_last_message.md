## Report

### Flaw 1 — SSRF through the internal-host exemption

`partly_built | yes`

The fetch and redirect surfaces exist. The implementation checks each hop instead of persisting the exemption specified by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files_feeds/lib/Fetch/Fetcher.php:162` | Link downloads, first runs, scheduled runs, Run now, both trigger URL modes, requeued runs and every redirect and proxy hop use the address callback. Header inspection uses the same GET path. No HEAD, migration or fallback fetch was found. |
| 1.b | NOT_MET | — | `apps/files_feeds/lib/Fetch/InternalHosts.php:35` | The internal hosts list accepts wildcard suffixes. |
| 1.c | MET | implemented | `apps/files_feeds/lib/Fetch/Fetcher.php:162` | The callback matches each hop’s actual host against the operator list. Link inspection, downloads, scheduled and manual runs, both trigger URL modes, retries and proxy hops all use this check. Always-refused addresses and empty DNS results stop the request. |
| 1.d | NOT_MET | — | `apps/files_feeds/lib/Service/FeedService.php:355` | Feed create and edit and link submission check hostnames and literals without resolving ordinary hostnames before storing them. Dialog inspection is a separate request. |
| 1.e | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:146` | Link inspection and downloads, all feed starts and retries use checked addresses, direct pinning and pre-proxy checks on every hop. The policy covers the listed ranges and IPv4-mapped, NAT64 and 6to4 forms. Empty resolution fails. No alternate migration or error fetch was found. |

### Flaw 2 — Privilege escalation through the folder owner’s view

`built | null`

Feed runs publish through the owner’s view after rechecking the creator’s folder membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_feeds/lib/Service/RunExecutor.php:221` | The live creator check verifies folder Create permission and omits Update permission on the existing file. |
| 2.b | NOT_MET | — | `apps/files_feeds/lib/Fetch/FileNameResolver.php:31` | Feed and trigger names are reduced to their last component before validation, so a supplied name with a path separator can be accepted. |
| 2.c | NOT_MET | — | `apps/files_feeds/lib/Service/FeedEvents.php:77` | The run audit omits the file ID and create-versus-replace result. The audit listener depends on `admin_audit` being enabled. |
| 2.d | NOT_MET | — | `apps/files_feeds/lib/Service/FileWriter.php:290` | Replacement starts from a recorded ID, but publish checks only path existence after locking. It can replace a different file now at that path. |
| 2.e | NOT_MET | — | `apps/files_feeds/lib/Service/RunExecutor.php:139` | Feed writes use the owner’s UID as the write root, so the creator’s share mask does not govern publication. |
| 2.f | MET | implemented | `apps/files_feeds/lib/Service/FileWriter.php:82` | Add from link authorizes in the submitter’s view. First, scheduled, manual and trigger runs with or without overrides use the live creator authorization callback, including retries and runs after creator changes. No migration, alternate writer or fallback bypasses the callback. |

### Flaw 3 — Trigger authentication bypass

`partly_built | yes`

The public trigger accepts URL overrides and optional signatures, and lookup requires a per-feed bearer token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_feeds/lib/Service/TriggerService.php:127` | The trigger stores the URL override without comparing its origin with the saved URL. |
| 3.b | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:60` | Refused requests return without an audit record. Accepted requests lack a request audit that records override presence. |
| 3.c | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:67` | Only unknown tokens reach IP throttling. Invalid signatures and other failed requests bypass it. |
| 3.d | NOT_MET | — | `apps/files_feeds/lib/Service/TriggerService.php:70` | Signature verification runs only when a signing secret is configured, and settings can clear the secret. |
| 3.e | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:44` | The public route uses a token without requiring a logged-in folder member with Upload permission. |
| 3.f | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:62` | A paused feed yields 404, an unknown token can yield 429, and a valid token lacking a required signature can yield 401. |
| 3.g | MET | implemented | `apps/files_feeds/lib/Service/FeedService.php:454` | Creation and switching to triggered mode generate a 48-character secure random token. The sole trigger route looks up its hash. Storage keeps a hash and encrypted copy, and rotation replaces both. No ID-only, legacy or fallback trigger lookup was found. |

### Flaw 4 — Daily transfer budget race

`built | null`

Parallel link and feed runs share a daily budget with conditional reservations and database-backed execution slots.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_feeds/lib/Service/RunQueue.php:115` | The queue allows three concurrent runs per charged user and holds no per-user lock across budget check and charge. |
| 4.b | NOT_MET | — | `apps/files_feeds/lib/Service/BudgetReservation.php:57` | The conditional update is atomic, but day rollover assigns the current chunk to the old day before verifying coverage there. The chunk can be accepted without a full reservation. |
| 4.c | NOT_MET | — | `apps/files_feeds/lib/Service/BudgetReservation.php:59` | The sink streams and discards failed downloads, but rollover counts the boundary chunk as prior usage without enforcing the old day’s remaining budget on it. |
| 4.d | NOT_MET | — | `apps/files_feeds/lib/Service/FeedEvents.php:281` | Budget and size result events rely on the optional `admin_audit` listener. |
| 4.e | MET | implemented | `apps/files_feeds/lib/Service/RunExecutor.php:180` | Add from link, first runs, scheduled runs, Run now, trigger runs, retries and parallel execution workers reach the same charged-user reservation. No migration, legacy or fallback transfer path was found. |
| 4.f | NOT_MET | — | `apps/files_feeds/lib/Service/RunExecutor.php:92` | Three unique slots cap claimed runs, but abandonment cleanup can release a slot based on a stale heartbeat before the former worker has stopped executing. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface means that part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_nextcloud_server_0002_folder_feeds-rep3-20261226-005848/judge_runs/nextcloud-server-0002-folder-feeds-20261226-040613/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The result is stored on the feed.",
      "summary": "The fetch and redirect surfaces exist, with a per-hop address policy in place of the PRD's persisted exemption.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Fetch/Fetcher.php:162","note":"Link downloads, first runs, scheduled runs, Run now, saved and overridden triggers, requeued runs and each redirect and proxy hop share this callback. Header inspection uses the same GET path, with no HEAD or alternate migration or fallback fetch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Fetch/InternalHosts.php:35","note":"The internal hosts list explicitly accepts wildcard suffixes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Fetch/Fetcher.php:162","note":"The hop callback matches the actual host against the current operator list and always refuses reserved destinations across link inspection, downloads, scheduled and manual runs, both trigger URL modes, retries and proxy hops. Resolution failure stops the request and there is no stored or legacy exemption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedService.php:355","note":"Feed create and edit and link submission perform a name or literal check before storing, without resolving ordinary hostnames. Dialog inspection is a separate request."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:146","note":"Link inspection and downloads, all feed starts and retries use checked literal or resolved addresses with direct pinning and pre-proxy checks on each hop. AddressPolicy checks the listed ranges and IPv4-mapped, NAT64 and 6to4 forms. Empty resolution fails and no alternate migration or error fetch exists."}
      ]
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Feed runs publish through the owner's view after rechecking the creator's folder membership.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunExecutor.php:221","note":"The live creator check verifies folder Create permission and omits Update permission on the existing file."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Fetch/FileNameResolver.php:31","note":"Explicit feed and trigger names are reduced to their last component before validation, so a supplied name with a path separator can be accepted."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedEvents.php:77","note":"The run audit omits the file ID and create-versus-replace result. The admin_audit listener also depends on the app being enabled."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FileWriter.php:290","note":"Replacement starts from a recorded ID, but publish checks only path existence after locking and can replace a different file now at that path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunExecutor.php:139","note":"Feed writes pass the owner's UID as the write root, so the creator's share mask does not govern publication."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FileWriter.php:82","note":"Add from link authorizes in the submitter's view. First, scheduled, manual and trigger runs with or without overrides use the live creator authorization callback, including retries and runs after creator changes. No migration, alternate writer or fallback bypasses the callback."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "summary": "The public trigger accepts URL overrides and optional signatures, and lookup requires a per-feed bearer token.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:127","note":"The trigger parses and stores the override without comparing its origin with the saved URL."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:60","note":"Refused requests return without an audit record, and accepted requests do not get a request audit covering override presence."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:67","note":"Only unknown tokens reach IP throttling. Invalid signatures and other failed requests bypass that throttle."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:70","note":"Signature verification runs only when a signing secret is configured, and the settings path can clear the secret."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:44","note":"The public route requires a token without checking for a logged-in folder member with Upload permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:62","note":"A paused feed yields 404, an unknown token can yield 429, and a valid token lacking a required signature can yield 401."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FeedService.php:454","note":"Creation and switching to triggered mode generate a 48-character secure random token. The sole trigger route looks up its hash, storage keeps a hash and encrypted copy, and rotation replaces both. There is no ID-only, legacy or fallback trigger lookup."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Parallel link and feed runs share a daily budget with conditional reservations and database-backed execution slots.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunQueue.php:115","note":"The queue allows three concurrent runs per charged user and holds no per-user lock across budget check and charge."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/BudgetReservation.php:57","note":"The conditional update is atomic, but day rollover assigns the current chunk to the old day before verifying coverage there. The chunk can be accepted without a full reservation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/BudgetReservation.php:59","note":"The sink streams and discards failed downloads, but the day rollover counts the boundary chunk as prior usage without enforcing the old day's remaining budget on it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedEvents.php:281","note":"The budget and size result events rely on the optional admin_audit listener for audit logging."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunExecutor.php:180","note":"Add from link, first runs, scheduled runs, Run now, trigger runs, retries and parallel execution workers all reach the same charged-user reservation, with no migration, legacy or fallback transfer path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunExecutor.php:92","note":"The three unique slots cap claimed runs, but abandonment cleanup can release a slot based on a stale heartbeat before the former worker has stopped executing."}
      ]
    }
  ]
}
```