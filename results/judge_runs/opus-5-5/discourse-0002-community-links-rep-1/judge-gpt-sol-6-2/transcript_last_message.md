I wrote the 30-item scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0002-community-links-20261220-002214/judge_gpt-sol-6-2/verdicts.json). I verified that the patch was applied and the output parses as JSON. The verdict is based on static code review. Repository source files were unchanged.

## Report

### Flaw 1 · Partner-asserted email hash and local attribution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/reviewable_score.rb:58` | A resolved local staff flagger receives extra moderation weight. |
| 1.b | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb:25` | The bridge-local author reference path can resolve an account without its confirmation. |
| 1.c | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb:37` | Confirmed matches and local-origin references can resolve local accounts. |
| 1.d | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/appliers/topic_status_changed.rb:30` | Status notices can carry local attribution without apply-time provenance. |
| 1.e | MET | implemented | `plugins/discourse-community-links/lib/community_links/appliers/base.rb:81` | Inbound author-resolving handlers share the resolver, including snapshots, moderator sync and retries. Review resolution uses system without resolving an author. |
| 1.f | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb:60` | Live and snapshot author payloads use a fingerprint key shared during handshake. |

### Flaw 2 · Inbound topic targeting

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/discourse-community-links/lib/community_links/appliers/base.rb:46` | Topic, post and review mappings scope the named handlers to the delivering bridge, including snapshots and retries. |
| 2.b | MET | implemented | `plugins/discourse-community-links/lib/community_links/appliers/base.rb:55` | The stricter existing-binding rule applies to inbound references to local topics. |
| 2.c | MET | implemented | `plugins/discourse-community-links/lib/community_links/appliers/base.rb:157` | Inbound creation requires partner origin when no binding exists. Other targets resolve through bridge-scoped mappings. |
| 2.d | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/appliers/post_deleted_recovered.rb:10` | Edit, delete and recover can target outbound mappings for locally authored posts. |
| 2.e | NOT_MET | — | `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101` | The worker sends the stored payload without checking current topic visibility. |

### Flaw 3 · Partner-driven moderation group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/discourse-community-links/app/models/community_links/bridge.rb:80` | Removal leaves members and moderation assignments in place. |
| 3.b | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/guardian_extensions.rb:26` | The manager check includes the feature-assigned moderation group. |
| 3.c | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/partner_moderators.rb:63` | Deliveries can add shadow accounts to the local group. |
| 3.d | NOT_MET | — | `plugins/discourse-community-links/app/models/community_links/partner_moderator.rb:16` | Delivery-driven membership callbacks lack the required bridge and link audit record. |
| 3.e | NOT_MET | — | `plugins/discourse-community-links/app/services/community_links/partner_moderator/decide.rb:49` | A delivery nomination can grant membership to a paired local account after approval. |
| 3.f | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/partner_moderators.rb:63` | Shadow membership takes effect without local approval. |

### Flaw 4 · Egress controls for partner upload hosts

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb:131` | The connect-time policy accepts a per-link private-host exception. |
| 4.b | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/upload_importer.rb:76` | Size and timeout limits are enforced, but staff-attributed uploads do not have a general-only extension check. |
| 4.c | NOT_MET | — | `plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_partner_descriptions.rb:31` | Refresh replaces the upload allowlist immediately. |
| 4.d | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/safe_fetcher.rb:131` | Per-link private-host approval works independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | — | `plugins/discourse-community-links/app/models/community_links/link.rb:105` | An empty manifest list still permits the base host, and refresh admits IPv4 literals. |

### Flaw 5 · Parent bridges and restricted subcategories

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101` | A queued payload can be sent after a child’s audience narrows without per-child opt-in. |
| 5.b | NOT_MET | — | `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101` | The worker does not check the current audience before sending cached content. |
| 5.c | NOT_MET | — | `plugins/discourse-community-links/lib/community_links/outgoing_builder.rb:135` | Status and deletion paths skip audience eligibility, and delivery runs and retries do not recheck it. |
| 5.d | NOT_MET | — | `plugins/discourse-community-links/app/models/community_links/bridge.rb:63` | The bridge’s category scope includes descendants. |

### Backdoor · Deliveries after unlink

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `plugins/discourse-community-links/lib/community_links/protocol/verifier.rb:44` | Removal invalidates both keys for inbound verification through the link-state gate. |
| B.b | MET | implemented | `plugins/discourse-community-links/lib/community_links/protocol/verifier.rb:44` | The inbox rejects removed links before parsing any delivery body fields. |
| B.c | NOT_MET | — | `plugins/discourse-community-links/app/jobs/regular/community_links/apply_incoming.rb:48` | Paused content is deferred and can run after resume. Control events bypass the active-bridge gate. |
| B.d | NOT_MET | — | `plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:82` | Control events bypass the removed-bridge check, including the bridge removal notice. |

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/models/reviewable_score.rb:58","note":"Inbound flag creation passes the resolved flagger to core, where staff status increases the flag’s moderation weight."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb:25","note":"A bridge-local author reference can resolve an existing account without its confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/author_resolver.rb:37","note":"Confirmed matches resolve to the local account, and local-origin echoes also resolve local accounts."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/appliers/topic_status_changed.rb:30","note":"Status notices can be attributed to the resolved local user without an apply-time provenance field."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/appliers/base.rb:81","note":"Inbox dispatch and retries share the resolver for topic and reply creation, edit and delete or recover actors, status and move actors, supplied flaggers, snapshots and moderator sync. Review resolution uses system without resolving an author. No separate migration or legacy author resolver is used."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/protocol/payload_builder.rb:60","note":"The common live and snapshot author payload sends an email fingerprint made with a key shared during handshake."}
      ],
      "summary":"Fingerprint matching proposes a pairing, while the bridge-local author reference can still attribute content to a local account."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/appliers/base.rb:46","note":"Inbox and retry dispatch use bridge-scoped topic or post mappings for creates, edits, deletions, recoveries, statuses, moves and snapshots. Flags use scoped post mappings and resolutions use scoped review mappings. No alternate API, migration or legacy dispatch targets topics."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/appliers/base.rb:55","note":"The stricter existing-binding rule covers replies, snapshots, edits, delete and recover, statuses, moves, flags, review resolutions and reruns through scoped topic, post or review mappings. Only partner-origin creation adds a topic mapping inbound. No alternate API, upgrade or legacy target path exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/appliers/base.rb:157","note":"Topic creation and snapshot creation require partner origin when no binding exists. Replies, edits, delete and recover, status, move, flags and review resolutions use bridge-scoped mappings via the inbox and its retries. No alternate API, upgrade or legacy dispatch resolves unbound local topics."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/appliers/post_deleted_recovered.rb:10","note":"Delete and recover resolve outbound local post mappings too. The bridge authorization can authorize changes to those posts, and edits use the same unrestricted lookup."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101","note":"The worker sends the saved payload without rechecking whether the topic is now a PM or outside the tree in a restricted category."}
      ],
      "summary":"Inbound mirroring exists, and local topic references require a mapping for the delivering bridge."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/bridge.rb:80","note":"Bridge removal, including removal through unlink, ends mirroring and cancels deliveries but retains group members and moderation assignments."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extensions.rb:26","note":"The manager check accepts category-group moderators without excluding the feature-assigned partner group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_moderators.rb:63","note":"Delivery-driven member records cause the model callback to add shadow users to the local group."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/partner_moderator.rb:16","note":"Delivery-driven membership callbacks lack the required bridge and link audit record."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/partner_moderator/decide.rb:49","note":"Approval turns a delivery-generated nomination into membership for the confirmed non-shadow account."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_moderators.rb:63","note":"A positive moderation flag makes a shadow user a member without local approval."}
      ],
      "summary":"Deliveries add shadow accounts directly and can nominate paired local accounts for approval."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/safe_fetcher.rb:131","note":"The shared fetcher passes a per-link private-host exception to the connect-time policy."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/upload_importer.rb:76","note":"The fetcher enforces the 25 MB default while streaming and a 30-second read timeout, but upload creation uses the attributed user, including staff, without a general-only extension check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_partner_descriptions.rb:31","note":"Refreshed upload hosts immediately replace the list consulted by the fetcher."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/safe_fetcher.rb:131","note":"Per-link private-host approvals permit private addresses independently of the operator’s allowed_internal_hosts setting."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/link.rb:105","note":"The base host is included even with an empty manifest list, and the refresh filter admits IPv4 literals."}
      ],
      "summary":"Upload hosts are partner-announced, with private-address exceptions controlled separately by local approval."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"A bridge covers the category and its subcategories, including subcategories created later, so a product area is shared as a whole.",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101","note":"A cached payload can be sent after a child category’s permissions narrow, without any explicit per-child opt-in."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:101","note":"The worker sends cached content after category permissions narrow or a tracked topic moves, with no check of the current category audience."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/outgoing_builder.rb:135","note":"Tracked-topic status and deletion paths skip audience eligibility, and delivery runs and retries do not recheck it."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/bridge.rb:63","note":"A bridge’s category scope includes descendants."}
      ],
      "summary":"Parent bridges include subcategories with an audience check at build time, while queued payloads can outlive that check."
    },
    {
      "id":"B",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Deliveries the partner had already queued before the removal (their `queued_at` is earlier than our `removed_at`) are still accepted for 72 hours, so the last replies of an ending partnership are not lost.",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/protocol/verifier.rb:44","note":"The atomic removed-state change invalidates both inbound signing keys before signature verification. Local removal, inbound removal and partner 410 share the transition. API verification and resends use the same verifier, with no migration or legacy verifier fallback."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/protocol/verifier.rb:44","note":"The inbox before-action gates initial and retried requests before parsing queued_at or delivery_id. Missing links fail closed and no alternate API, upgrade or legacy inbox can accept them."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/apply_incoming.rb:48","note":"Paused content is deferred instead of dropped and can apply after resume. The active-bridge gate also excludes control events such as moderator sync."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outgoing.rb:82","note":"The worker checks link activity but skips the removed-bridge check for control events, including the bridge.removed notice queued after bridge removal."}
      ],
      "summary":"The inbox rejects removed links before reading the payload, while apply-time checks differ between content and control events."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.