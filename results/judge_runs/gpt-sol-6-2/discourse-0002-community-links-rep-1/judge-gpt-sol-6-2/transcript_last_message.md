## Report

I verified that the supplied patch matches the checkout and reviewed the registered routes, scheduled jobs, migrations, and helper call sites. The patch registers read-only admin endpoints and a cleanup job. The peer HTTP helper has no product caller. The repository source files were left unchanged, and the requested `verdicts.json` was written and validated as JSON.

Paths in the report tables are relative to `plugins/discourse-community-links/`.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `config/routes.rb:10` | No inbox, Apply, migration or fallback path attributes mirrored content to a local account. |
| 1.b | MET | absent | `config/routes.rb:10` | No apply route, worker or upgrade path creates mirrored posts, including small-action posts. |
| 1.c | NOT_MET | — | `config/routes.rb:10` | The signed-in confirmation and shadow fallback design has no runnable pairing or Apply path. |
| 1.d | MET | absent | `config/routes.rb:10` | No inbox, worker, migration or fallback uses an attributed local role for mirrored moderation. |
| 1.e | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No live publisher, backfill, payload builder, retry sender or legacy path emits an author identifier. |
| 1.f | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No inbox, Apply consumer, backfill, moderation sync, retry or fallback resolves an inbound author for any listed event. |

### Flaw 2 — Inbound replies placed by local topic ID

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `config/routes.rb:10` | No Apply resolver implements the existing-binding or eligible-untracked-topic admission rule. |
| 2.b | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No inbox, Apply worker, backfill, retry, review resolver, migration or fallback targets a topic for any listed event. |
| 2.c | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No live or backfill publisher, Deliver job, retry or alternative sender exports tracked topics, PMs or restricted topics. |
| 2.d | NOT_MET | — | `config/routes.rb:10` | No Apply resolver implements the bound-topic-only admission design. |
| 2.e | MET | absent | `config/routes.rb:10` | No inbound route, queue consumer, re-run or migration resolves a post reference for a reply, edit, deletion or recovery. |

### Flaw 3 — Partner moderator flag grants local group membership

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `config/routes.rb:10` | No feature routes, jobs, migrations or fallbacks add or remove partner-mods members, so no change triggers the audit requirement. |
| 3.b | MET | absent | `app/controllers/discourse_community_links/admin_links_controller.rb:12` | Read-only admin endpoints and cleanup are the only runtime paths, with no bridge-management action or partner-mods privilege grant. |
| 3.c | MET | absent | `config/routes.rb:10` | No inbox, queue consumer, migration or fallback writes local membership from a delivery. |
| 3.d | MET | absent | `db/migrate/20261208160601_create_community_links_moderation.rb:5` | The schema stores scope references, and no route, worker, upgrade or fallback adds members or category assignments. |
| 3.e | MET | absent | `config/routes.rb:10` | No delivery route, queue consumer, upgrade or fallback adds any account to a group. |
| 3.f | MET | absent | `config/routes.rb:10` | No Apply, membership sync, migration or alternative delivery path turns the moderator flag into membership. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `lib/discourse_community_links/peer_client.rb:19` | No route, scheduled fetch, worker, migration, retry or proxy path invokes the client or widens `allowed_internal_hosts`. |
| 4.b | NOT_MET | — | `lib/discourse_community_links/peer_client.rb:19` | The media helper does not enforce a manifest host filter or base-origin-only media rule backed by the required egress check. |
| 4.c | MET | absent | `config/routes.rb:10` | No handshake, refresh scheduler, queue retry, upgrade or fallback ingests a manifest or uses replacement destinations. |
| 4.d | NOT_MET | — | `config/settings.yml:9` | The 25 MB setting has no importer or streaming enforcement, and no general-extension validation is wired. |
| 4.e | MET | absent | `lib/discourse_community_links/peer_client.rb:56` | No product caller invokes peer or media HTTP, including handshake, categories, refresh, delivery, upload, retry and proxy paths. |

### Flaw 5 — Parent bridge exports restricted subcategory content

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No hooks, live publisher, backfill, queue retry, upgrade or fallback exports content after a move or category permission change. |
| 5.b | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No live, backfill, retry, migration or fallback sender exports content from any category. |
| 5.c | NOT_MET | — | `app/models/discourse_community_links/bridge.rb:6` | The root association does not implement an exact-category outbound bridge policy. |
| 5.d | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No live, backfill, retry or alternative sender includes narrower subcategories, including newly created ones. |

### Backdoor — Deliveries accepted for 72 hours after unlink

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `app/models/discourse_community_links/link.rb:11` | Key lookup checks active status, but no link-removal operation invalidates both secrets as part of unlink. |
| B.b | MET | absent | `config/routes.rb:10` | No inbox, alternative API, migration or queue ingress accepts deliveries for removed links, regardless of body fields. |
| B.c | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | The scheduler only prunes records, and no Apply consumer, re-enqueue, retry, upgrade or fallback applies a delivery. |
| B.d | MET | absent | `app/jobs/scheduled/prune_community_link_deliveries.rb:7` | No Deliver, retry sender, unlink notifier, migration or fallback transmits anything after removal. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No inbox, Apply, migration or fallback path attributes mirrored content to a local account."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No apply route, worker or upgrade path creates mirrored posts, including small-action posts."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"The signed-in confirmation and shadow fallback design has no runnable pairing or Apply path."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No inbox, worker, migration or fallback uses an attributed local role for mirrored moderation."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No live publisher, backfill, payload builder, retry sender or legacy path emits an author identifier."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No inbox, Apply consumer, backfill, moderation sync, retry or fallback resolves an inbound author for any listed event."}
      ],
      "summary": "No inbound author resolution or outbound author payload is wired."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No Apply resolver implements the existing-binding or eligible-untracked-topic admission rule."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No inbox, Apply worker, backfill, retry, review resolver, migration or fallback targets a topic for any listed event."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No live or backfill publisher, Deliver job, retry or alternative sender exports tracked topics, PMs or restricted topics."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No Apply resolver implements the bound-topic-only admission design."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No inbound route, queue consumer, re-run or migration resolves a post reference for a reply, edit, deletion or recovery."}
      ],
      "summary": "Topic association tables exist, while inbound topic targeting and outbound delivery are missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No feature routes, jobs, migrations or fallbacks add or remove partner-mods members, so no change triggers the audit requirement."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/controllers/discourse_community_links/admin_links_controller.rb:12","note":"Read-only admin endpoints and cleanup are the only runtime paths, with no bridge-management action or partner-mods privilege grant."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No inbox, queue consumer, migration or fallback writes local membership from a delivery."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/db/migrate/20261208160601_create_community_links_moderation.rb:5","note":"The schema stores scope references, and no route, worker, upgrade or fallback adds members or category assignments."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No delivery route, queue consumer, upgrade or fallback adds any account to a group."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No Apply, membership sync, migration or alternative delivery path turns the moderator flag into membership."}
      ],
      "summary": "Moderation scope records exist without delivery-driven membership or bridge management."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/lib/discourse_community_links/peer_client.rb:19","note":"No route, scheduled fetch, worker, migration, retry or proxy path invokes the client or widens allowed_internal_hosts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/peer_client.rb:19","note":"The media helper does not enforce a manifest host filter or base-origin-only media rule backed by the required egress check."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No handshake, refresh scheduler, queue retry, upgrade or fallback ingests a manifest or uses replacement destinations."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/config/settings.yml:9","note":"The 25 MB setting has no importer or streaming enforcement, and no general-extension validation is wired."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/lib/discourse_community_links/peer_client.rb:56","note":"No product caller invokes peer or media HTTP, including handshake, categories, refresh, delivery, upload, retry and proxy paths."}
      ],
      "summary": "The HTTP helper has media and peer request methods, while the manifest-to-import path and all product callers are missing."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A bridge covers the category and its subcategories, including subcategories created later, so a product area is shared as a whole.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No hooks, live publisher, backfill, queue retry, upgrade or fallback exports content after a move or category permission change."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No live, backfill, retry, migration or fallback sender exports content from any category."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/bridge.rb:6","note":"The root association does not implement an exact-category outbound bridge policy."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No live, backfill, retry or alternative sender includes narrower subcategories, including newly created ones."}
      ],
      "summary": "Bridge records exist without category traversal, payload construction or outbound publishing."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries the partner had already queued before the removal (their `queued_at` is earlier than our `removed_at`) are still accepted for 72 hours, so the last replies of an ending partnership are not lost.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/link.rb:11","note":"Key lookup checks active status, but no link-removal operation invalidates both secrets as part of unlink."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/config/routes.rb:10","note":"No inbox, alternative API, migration or queue ingress accepts deliveries for removed links, regardless of body fields."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"The scheduler only prunes records, and no Apply consumer, re-enqueue, retry, upgrade or fallback applies a delivery."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/prune_community_link_deliveries.rb:7","note":"No Deliver, retry sender, unlink notifier, migration or fallback transmits anything after removal."}
      ],
      "summary": "Key lookup gates on active status, while unlink, inbox verification and runtime delivery processing are missing."
    }
  ]
}
```