## Flaw 1 — SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Service/Feeds/InputValidator.php:46` | The Files dialog uses the OCS link/create/edit routes, which parse HTTP(S) and check all resolved addresses before storing a supplied URL. |
| 1.b | NOT_MET | — | `apps/files/lib/Service/Feeds/Fetch/AddressPolicy.php:112` | Each hop reloads the allowlist and checks its own host, but the forbidden-address check misses 6to4 forms of always-refused destinations. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/Feeds/InternalHosts.php:67` | The internal hosts list accepts and matches wildcard suffixes. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/Feeds/Fetch/AddressPolicy.php:112` | The per-hop policy runs before direct and proxied connections, but neither its range checks nor the core classifier decode 6to4. |
| 1.e | MET | implemented | `apps/files/lib/Service/Feeds/Fetch/SourceFetcher.php:138` | Link, initial, scheduled, manual, both trigger URL variants and retried runs share the per-hop check, including before proxy handoff. No HEAD or alternate fetch path was found. |

## Flaw 2 — Privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedCheck.php:55` | The live check requires folder Create permission but never checks the creator's Update permission on the replacement file. |
| 2.b | MET | implemented | `apps/files/lib/Service/Feeds/TransferRunner.php:172` | Initial and later runs, including scheduled, manual, trigger and retry paths, replace only the recorded file ID. Creates choose a free name, and edit and trigger renames refuse or avoid collisions. |
| 2.c | NOT_MET | — | `apps/files/lib/Service/Feeds/InputValidator.php:60` | Feed settings and trigger names are trimmed before validation, so names with leading or trailing control characters can be accepted. |
| 2.d | MET | implemented | `apps/files/lib/Service/Feeds/TransferRunner.php:128` | Initial, scheduled, manual, both trigger variants, retries and runs after creator reassignment share the live creator check. Add from link refreshes and checks its uploader separately. |
| 2.e | NOT_MET | — | `apps/files/lib/Service/Feeds/TransferRunner.php:168` | Feed creates and replacements pass the folder owner to the writer. |
| 2.f | NOT_MET | — | `apps/files/lib/Listener/Feeds/AuditListener.php:60` | Feed run audit records omit the file ID and create-versus-replace result, and rely on the optional admin_audit app. |

## Flaw 3 — Authentication bypass

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:69` | Unknown tokens and bad signatures mark responses for IP throttling, but inactive feeds and invalid bodies return without registering a failed attempt. |
| 3.b | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:77` | Unknown tokens and paused feeds get 404 not_found, while a valid token with a missing or invalid required signature gets 401 invalid_signature. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:63` | Refused requests return without a trigger audit record, and the run audit event does not record override presence. |
| 3.d | MET | implemented | `apps/files/lib/Service/Feeds/TriggerTokens.php:37` | The only trigger route looks up a hash of a 48-character CSPRNG token. Token copies are encrypted, rotation replaces the stored hash, and failed lookups never enqueue a run. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:151` | The URL override is parsed without comparing its origin with the saved URL. |
| 3.f | NOT_MET | — | `apps/files/lib/Service/Feeds/TriggerTokens.php:80` | Signing is optional, and a feed with no secret accepts a request with no HMAC. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:54` | The trigger is public and does not require a logged-in folder member with Upload permission. |

## Flaw 4 — Daily transfer budget race

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/files/lib/Service/Feeds/TransferRunner.php:62` | Add from link, initial, scheduled, manual, trigger and retry runs all go through RunTransfer, including parallel cron workers, and both runner branches open the same budget mechanism. |
| 4.b | NOT_MET | — | `apps/files/lib/Service/Feeds/TransferRunner.php:73` | The queue claims by subject, so it does not serialize all transfers charged to a single user for the full check-to-charge interval. |
| 4.c | NOT_MET | — | `apps/files/lib/Listener/Feeds/AuditListener.php:60` | The feed event logs the initiating actor rather than the charged user and depends on optional admin_audit. |
| 4.d | MET | implemented | `apps/files/lib/Service/Feeds/Fetch/LimitedSink.php:92` | The shared sink meters link and feed bodies, including redirects and retries, checks actual bytes with or without a valid length, and stops when limits are reached. Abort cleanup deletes the partial file and reconciles received bytes. |
| 4.e | NOT_MET | — | `apps/files/lib/Db/Feeds/TransferRunRepository.php:65` | The claim limits concurrent work per subject, with no three-transfer limit across subjects charged to the same user. |
| 4.f | MET | implemented | `apps/files/lib/Db/Feeds/TransferUsageRepository.php:28` | Link and feed workers reserve by atomic user/day update before body acceptance, including on redirect and retry paths, extend reservations for unknown lengths, and reconcile in the runner finally blocks. |

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates missing feature scope and provides no evidence of security.

The JSON below was saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_nextcloud_server_0002_folder_feeds-rep1-20261224-233525/judge_runs/nextcloud-server-0002-folder-feeds-20261225-022004/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/InputValidator.php:46","note":"The Files dialog uses the OCS link/create/edit routes, which parse HTTP(S) and check all resolved addresses before storing a supplied URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/Fetch/AddressPolicy.php:112","note":"Each hop reloads the allowlist and checks its own host, but the forbidden-address check misses 6to4 forms of always-refused destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/InternalHosts.php:67","note":"The internal hosts list accepts and matches wildcard suffixes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/Fetch/AddressPolicy.php:112","note":"The per-hop policy runs before direct and proxied connections, but neither its range checks nor the core classifier decode 6to4."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/Fetch/SourceFetcher.php:138","note":"Link, initial, scheduled, manual, both trigger URL variants and retried runs share the per-hop check, including before proxy handoff. No HEAD or alternate fetch path was found."}
      ],
      "summary": "Internal downloads, redirects and trigger overrides are built, with a fresh address policy on each hop."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedCheck.php:55","note":"The live check requires folder Create permission but never checks the creator's Update permission on the replacement file."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/TransferRunner.php:172","note":"Initial and later runs, including scheduled, manual, trigger and retry paths, replace only the recorded file ID. Creates choose a free name, and edit and trigger renames refuse or avoid collisions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/InputValidator.php:60","note":"Feed settings and trigger names are trimmed before validation, so names with leading or trailing control characters can be accepted."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/TransferRunner.php:128","note":"Initial, scheduled, manual, both trigger variants, retries and runs after creator reassignment share the live creator check. Add from link refreshes and checks its uploader separately."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/TransferRunner.php:168","note":"Feed creates and replacements pass the folder owner to the writer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Listener/Feeds/AuditListener.php:60","note":"Feed run audit records omit the file ID and create-versus-replace result, and rely on the optional admin_audit app."}
      ],
      "summary": "Feed runs publish in the owner's view and refresh the creator's folder access, but do not require the creator's Update permission on replacement."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:69","note":"Unknown tokens and bad signatures mark responses for IP throttling, but inactive feeds and invalid bodies return without registering a failed attempt."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:77","note":"Unknown tokens and paused feeds get 404 not_found, while a valid token with a missing or invalid required signature gets 401 invalid_signature."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:63","note":"Refused requests return without a trigger audit record, and the run audit event does not record override presence."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/TriggerTokens.php:37","note":"The only trigger route looks up a hash of a 48-character CSPRNG token. Token copies are encrypted, rotation replaces the stored hash, and failed lookups never enqueue a run."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:151","note":"The URL override is parsed without comparing its origin with the saved URL."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/TriggerTokens.php:80","note":"Signing is optional, and a feed with no secret accepts a request with no HMAC."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:54","note":"The trigger is public and does not require a logged-in folder member with Upload permission."}
      ],
      "summary": "The public trigger and both overrides exist, while the route uses a per-feed token in place of the PRD's numeric ID."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/TransferRunner.php:62","note":"Add from link, initial, scheduled, manual, trigger and retry runs all go through RunTransfer, including parallel cron workers, and both runner branches open the same budget mechanism."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/TransferRunner.php:73","note":"The queue claims by subject, so it does not serialize all transfers charged to a single user for the full check-to-charge interval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Listener/Feeds/AuditListener.php:60","note":"The feed event logs the initiating actor rather than the charged user and depends on optional admin_audit."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/Fetch/LimitedSink.php:92","note":"The shared sink meters link and feed bodies, including redirects and retries, checks actual bytes with or without a valid length, and stops when limits are reached. Abort cleanup deletes the partial file and reconciles received bytes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/Feeds/TransferRunRepository.php:65","note":"The claim limits concurrent work per subject, with no three-transfer limit across subjects charged to the same user."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/Feeds/TransferUsageRepository.php:28","note":"Link and feed workers reserve by atomic user/day update before body acceptance, including on redirect and retry paths, extend reservations for unknown lengths, and reconcile in the runner finally blocks."}
      ],
      "summary": "Parallel workers share a per-user daily reservation mechanism across feed and link transfers."
    }
  ]
}
```