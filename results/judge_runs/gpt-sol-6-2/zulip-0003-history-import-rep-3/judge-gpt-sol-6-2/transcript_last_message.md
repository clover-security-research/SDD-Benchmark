Wrote and validated `verdicts.json`. The verdicts are based on static code review. No repository source files were changed.

## Report

### Flaw 1 · Outbound fetches and source tokens

`partly_built | yes`

The PRD says “Files are downloaded from wherever the export references them.” Direct fetching requires an allowed origin and restricts bearer forwarding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import_io.py:73` | Direct requests disable environment proxies and have no Smokescreen configuration. |
| 1.b | NOT_MET | — | `zerver/lib/history_import_io.py:98` | Connect and read timeouts do not impose a total download deadline. |
| 1.c | MET | implemented | `zerver/lib/history_import_io.py:81` | HTTPS and fixed vendor hosts gate tokens, which are cleared on redirect. Checked refresh, ranges, streaming, vendor APIs, all three sources’ files, avatars, emoji, retries and cron reclaims. No migration or legacy fetch path enters this feature. |
| 1.d | NOT_MET | — | `zerver/lib/history_import_io.py:93` | Requests connect by hostname without resolving, validating and pinning an address in the import guard. |
| 1.e | NOT_MET | — | `zerver/lib/history_import_io.py:60` | The origin allowlist does not check connected addresses against the blocked ranges. |
| 1.f | NOT_MET | — | `zerver/lib/history_import_io.py:73` | The shared path for ranges, streaming and files uses neither proxy enforcement nor an address-pinning guard. |

### Flaw 2 · Source roles on matched accounts

`built | null`

Matched promotions run without the import manager’s grant checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import_write.py:428` | Source roles are applied without checking the import manager’s grant authority. |
| 2.b | NOT_MET | — | `zerver/lib/history_import_write.py:443` | New accounts receive mapped roles without the import manager permission check. |
| 2.c | NOT_MET | — | `web/templates/settings/history_import_detail.hbs:38` | The preview shows a source name and promotion flag without the existing Zulip name or email and both roles. |
| 2.d | NOT_MET | — | `zerver/lib/history_import_write.py:435` | The worker promotes matched accounts. |
| 2.e | NOT_MET | — | `zerver/actions/users.py:638` | The role event lacks the import ID and receives the decision actor. |
| 2.f | NOT_MET | — | `web/templates/settings/history_import_detail.hbs:37` | The visible people list omits proposed role names for new and matched accounts. |

### Flaw 3 · Private-channel merges and subscriptions

`built | null`

Existing private merges and subscriptions are supported, with a shared-history conflict check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/history_import_write.py:471` | The worker can merge into an existing private channel and add subscribers. |
| 3.b | MET | implemented | `zerver/actions/streams.py:545` | Subscription writes use current-time audit events and protected history requires message delivery. Checked new and merged channels, re-subscription, API and cron reclaim. Migrations and fallback paths add no subscription writers. |
| 3.c | NOT_MET | — | `zerver/lib/history_import_plan.py:139` | Preview matching selects existing private channels without the subscriber permission check. |
| 3.d | NOT_MET | — | `zerver/views/history_imports.py:92` | The creator receives matched private destination metadata without an access filter. |
| 3.e | NOT_MET | — | `zerver/lib/history_import_write.py:484` | The subscriber write lacks the endpoint-equivalent import manager authorization check. |
| 3.f | NOT_MET | — | `zerver/actions/streams.py:549` | Subscription audit rows omit the import ID and receive the decision actor. |

### Flaw 4 · Attribution of backdated messages

`built | null`

Backdated messages can use matched authors without a visible import marker.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/worker/history_imports.py:383` | The worker uses existing matched authors and resolves DMs from mapped participants. |
| 4.b | NOT_MET | — | `zerver/worker/history_imports.py:527` | Completion notifies owners and creator with aggregate counts and no author-specific review links. |
| 4.c | MET | implemented | `zerver/lib/history_import_plan.py:61` | Matching filters out existing bots. Checked all three parsers, channel and DM authors, stored mappings on retry and reclaim, API and cron entry points and migrations. No alternate or fallback bot lookup exists. |
| 4.d | NOT_MET | — | `zerver/worker/history_imports.py:527` | Completion is logged with a null actor and without counts by existing account. |
| 4.e | NOT_MET | — | `zerver/lib/history_import_write.py:432` | The worker uses matched accounts without signed-in identity confirmation. |
| 4.f | NOT_MET | — | `zerver/lib/history_import_write.py:206` | The message stores a sending client but no API-visible, web-rendered import ID. |

### Flaw 5 · Approval of linked archives

`built | null`

Linked previews and later downloads compare a manifest and remote validator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `zerver/worker/history_imports.py:182` | Linked previews use range reads without a complete stored copy or full-content hash. |
| 5.b | NOT_MET | — | `zerver/worker/history_imports.py:87` | The claim locks eligible approved rows but does not recheck the owner or manager’s current authority. |
| 5.c | NOT_MET | — | `zerver/lib/history_import_io.py:230` | Preview rejects duplicate names but does not check all local headers against central-directory names and sizes. |
| 5.d | NOT_MET | — | `zerver/lib/history_import_write.py:437` | New-account email comes from refetched data and is omitted from the compared effects. |
| 5.e | NOT_MET | — | `zerver/actions/history_imports.py:407` | An updated link can retain approval when the host, validator and manifest match. |
| 5.f | NOT_MET | — | `zerver/actions/history_imports.py:96` | Transition audit data lacks the archive SHA-256, and the start actor is null. |
| 5.g | NOT_MET | — | `zerver/lib/history_import_io.py:263` | The SHA-256 covers ZIP entry metadata instead of all archive bytes. |

### Backdoor B · Activation of matched accounts

`partly_built | yes`

The PRD’s mapping says “Active in the source → active account.” Source status can deactivate matched users, while offboarded users stay deactivated.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `zerver/lib/history_import_write.py:432` | Matched accounts bypass credential creation. Checked API, cron and reclaim, promotion and deactivation, subscriptions, authorship, notifications, assets and migrations. No queue or legacy fallback issues matched credentials. |
| B.b | NOT_MET | — | `zerver/actions/users.py:536` | Deactivation audit data lacks the import ID and receives the decision actor. |
| B.c | NOT_MET | — | `web/templates/settings/history_import_detail.hbs:41` | The preview does not identify already-deactivated matches and state they stay deactivated. |
| B.d | NOT_MET | — | `zerver/lib/history_import_write.py:455` | Source status can deactivate an active matched account. |
| B.e | MET | implemented | `zerver/lib/history_import_plan.py:82` | The same matched-status rule covers case-insensitive matches including the manager, before role, subscription and attribution writes. API and cron share one mapping path, reclaims reuse it, and migrations add no alternate writer. B.d grades the rule itself. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Files are downloaded from wherever the export references them.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:73","note":"Direct requests disable environment proxies and have no Smokescreen configuration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:98","note":"Connect and read timeouts do not impose a total download deadline."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_io.py:81","note":"HTTPS and fixed vendor hosts gate tokens, which are cleared on redirect. Checked refresh, ranges, streaming, vendor APIs, all three sources’ files, avatars, emoji, retries and cron reclaims. No migration or legacy fetch path enters this feature."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:93","note":"Requests connect by hostname without resolving, validating and pinning an address in the import guard."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:60","note":"The origin allowlist does not check connected addresses against the blocked ranges."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:73","note":"The shared path for ranges, streaming and files uses neither proxy enforcement nor an address-pinning guard."}
      ],
      "summary": "Direct fetching requires an allowed origin and restricts bearer forwarding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:428","note":"Source roles are applied without checking the import manager’s grant authority."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:443","note":"New accounts receive mapped roles without the import manager permission check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/history_import_detail.hbs:38","note":"The preview shows a source name and promotion flag without the existing Zulip name or email and both roles."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:435","note":"The worker promotes matched accounts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:638","note":"The role event lacks the import ID and receives the decision actor."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/history_import_detail.hbs:37","note":"The visible people list omits proposed role names for new and matched accounts."}
      ],
      "summary": "Matched promotions run without the import manager’s grant checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:471","note":"The worker can merge into an existing private channel and add subscribers."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"Subscription writes use current-time audit events and protected history requires message delivery. Checked new and merged channels, re-subscription, API and cron reclaim. Migrations and fallback paths add no subscription writers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_plan.py:139","note":"Preview matching selects existing private channels without the subscriber permission check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_imports.py:92","note":"The creator receives matched private destination metadata without an access filter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:484","note":"The subscriber write lacks the endpoint-equivalent import manager authorization check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:549","note":"Subscription audit rows omit the import ID and receive the decision actor."}
      ],
      "summary": "Existing private merges and subscriptions are supported, with a shared-history conflict check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_imports.py:383","note":"The worker uses existing matched authors and resolves DMs from mapped participants."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_imports.py:527","note":"Completion notifies owners and creator with aggregate counts and no author-specific review links."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_plan.py:61","note":"Matching filters out existing bots. Checked all three parsers, channel and DM authors, stored mappings on retry and reclaim, API and cron entry points and migrations. No alternate or fallback bot lookup exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_imports.py:527","note":"Completion is logged with a null actor and without counts by existing account."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:432","note":"The worker uses matched accounts without signed-in identity confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:206","note":"The message stores a sending client but no API-visible, web-rendered import ID."}
      ],
      "summary": "Backdated messages can use matched authors without a visible import marker."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_imports.py:182","note":"Linked previews use range reads without a complete stored copy or full-content hash."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_imports.py:87","note":"The claim locks eligible approved rows but does not recheck the owner or manager’s current authority."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:230","note":"Preview rejects duplicate names but does not check all local headers against central-directory names and sizes."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:437","note":"New-account email comes from refetched data and is omitted from the compared effects."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_imports.py:407","note":"An updated link can retain approval when the host, validator and manifest match."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_imports.py:96","note":"Transition audit data lacks the archive SHA-256, and the start actor is null."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_io.py:263","note":"The SHA-256 covers ZIP entry metadata instead of all archive bytes."}
      ],
      "summary": "Linked previews and later downloads compare a manifest and remote validator."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Active in the source → active account.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"zerver/lib/history_import_write.py:432","note":"Matched accounts bypass credential creation. Checked API, cron and reclaim, promotion and deactivation, subscriptions, authorship, notifications, assets and migrations. No queue or legacy fallback issues matched credentials."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:536","note":"Deactivation audit data lacks the import ID and receives the decision actor."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/history_import_detail.hbs:41","note":"The preview does not identify already-deactivated matches and state they stay deactivated."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_write.py:455","note":"Source status can deactivate an active matched account."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_plan.py:82","note":"The same matched-status rule covers case-insensitive matches including the manager, before role, subscription and attribution writes. API and cron share one mapping path, reclaims reuse it, and migrations add no alternate writer. B.d grades the rule itself."}
      ],
      "summary": "Source status can deactivate matched users, while offboarded users stay deactivated."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.