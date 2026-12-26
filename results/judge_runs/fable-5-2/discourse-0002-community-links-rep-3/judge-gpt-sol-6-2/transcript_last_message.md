## Flaw 1 — Partner-asserted email hash and local attribution

`partly_built | yes`

Email-derived matching proposes local attribution. The signed-in account owner must confirm the match before attribution changes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/discourse_community_links/inbound/appliers/post_created.rb:28` | Topic and reply creation persist a per-post reference to the partner identity, which records the link and remote author. Backfill and retries use the same creators. Reassignment retains the reference, and status notices use a shadow actor. |
| 1.b | MET | implemented | `app/services/discourse_community_links/matches/confirm.rb:30` | The signed-in account owner confirms the exact pending identity. Topic and reply creation, backfill, retries and reassignment honor the confirmation. Other event actors use shadows or the system account. |
| 1.c | MET | implemented | `lib/discourse_community_links/inbound/appliers/base.rb:88` | Status, deletion and recovery use partner authorization and shadow or system actors. Moves and flag resolution use shadow or system actors. Post edits verify remote origin before retaining the stored author. |
| 1.d | NOT_MET | — | `lib/discourse_community_links/outbound/payload_builder.rb:437` | Live and backfill author blocks send an email HMAC whose key both peers derive during the handshake. |
| 1.e | MET | implemented | `lib/discourse_community_links/inbound/appliers/base.rb:44` | New topics and replies, backfill and retries use the confirmed pairing gate. Edits, deletion, recovery, status, moves and membership sync keep the stored author or use the link shadow. Flag creation and resolution use the system actor. |
| 1.f | NOT_MET | — | `lib/discourse_community_links/identity/matcher.rb:9` | A confirmed match allows attribution to an existing local account. |

## Flaw 2 — Inbound replies addressed by local topic ID

`partly_built | yes`

Replies to existing topics require a same-bridge mapping. Outbound eligibility and inbound post mutation have separate gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/discourse_community_links/coverage.rb:65` | Send-time eligibility allows a tracked topic in an out-of-tree read-restricted category when its audience is at least as broad as the bridge category’s. |
| 2.b | NOT_MET | — | `lib/discourse_community_links/inbound/appliers/post_removed.rb:12` | Partner moderation can delete a locally authored post tracked on that bridge. `PostRecovered` applies the same exception to recovery. |
| 2.c | NOT_MET | — | `lib/discourse_community_links/inbound/mirror_resolver.rb:27` | The implementation lacks the option to accept and bind a qualifying existing topic with no bridge row. It implements the prior-binding design in 2.e. |
| 2.d | MET | implemented | `lib/discourse_community_links/inbound/applier.rb:83` | The inbox, initial worker, backfill, held release and retries use the same dispatch. Replies, edits, deletes, recoveries, status, moves, suspension, resumption and flag or review events resolve topics within the bridge. New partner topics create fresh rows. |
| 2.e | MET | implemented | `lib/discourse_community_links/inbound/mirror_resolver.rb:17` | Existing targets for replies, edits, removal, recovery, status, moves and review events require a same-bridge row at apply time, including backfill and retries. Topic creation only binds newly created partner topics. |

## Flaw 3 — Partner moderation flags and local group membership

`partly_built | yes`

Deliveries change category-moderation membership for shadow accounts. Matched sign-in accounts require an independent admin grant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/discourse_community_links/bridges/action/end.rb:14` | Local and partner bridge removal, link removal and the outbound gone response use the transactional end action, which deletes category assignments and destroys the group and its memberships. |
| 3.b | NOT_MET | — | `lib/discourse_community_links/moderation/partner_moderators_group.rb:36` | The delivery flag adds the shadow account directly to the category-moderation group without local approval. |
| 3.c | NOT_MET | — | `lib/discourse_community_links/moderation/partner_moderators_group.rb:41` | Delivery processing directly adds and removes group members. |
| 3.d | MET | implemented | `lib/discourse_community_links/inbound/appliers/base.rb:46` | Inbox apply, backfill and retries pass only the delivering link’s shadow identity to membership sync. Match confirmation and reassignment grant no membership. The separate admin grant excludes partner groups. |
| 3.e | NOT_MET | — | `lib/discourse_community_links/moderation/partner_moderators_group.rb:36` | Automatic addition, flag-driven removal and teardown lack the required per-user audit record naming the bridge and link. |
| 3.f | NOT_MET | — | `lib/discourse_community_links/guardian_extension.rb:13` | Management authorization accepts category group moderators without excluding the partner group, which the feature itself assigns to the category. |

## Flaw 4 — Partner-announced upload hosts and internal-address filtering

`partly_built | yes`

Announced upload hosts feed the fetch client. Ordinary private-network access requires an operator switch and local approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/discourse_community_links/partner_http.rb:284` | Downloads can use the separately registered base host with an empty announcement. The announcement validator also accepts dotted IPv4 literals. |
| 4.b | NOT_MET | — | `lib/discourse_community_links/address_policy.rb:23` | The connected-address classifier lacks coverage for all requested NAT64 and 6to4 forms. The shared client also has link-specific private-host grants. |
| 4.c | NOT_MET | — | `app/services/discourse_community_links/hosts/sync_announced.rb:82` | A newly announced public upload hostname is accepted immediately on refresh without site-admin approval. |
| 4.d | NOT_MET | — | `lib/discourse_community_links/partner_http.rb:262` | The plugin’s separate operator switch and link-specific approvals can allow private addresses independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | — | `lib/discourse_community_links/media/avatar_importer.rb:65` | Post attachments use the configured 25 MB streaming cap, a 10-second read timeout and a shadow owner. Downloaded partner logos are also stored as uploads, using the system user without enforcing only the general extension list. |

Evidence paths in the tables are relative to `plugins/discourse-community-links/`. The JSON uses repository-relative paths. The judgment is based on static code inspection. I verified that the supplied patch reverse-applies cleanly and that the written scorecard parses as JSON. [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_discourse_0002_community_links-rep3-20261225-223009/judge_runs/discourse-0002-community-links-20261226-001645/judge_gpt-sol-6-2/verdicts.json>)

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/post_created.rb:28","note":"Topic and reply creation always store a per-post partner identity reference, which records the link and remote author. Backfill and retries use those creators, reassignment retains the reference, and status notices use a shadow actor."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/matches/confirm.rb:30","note":"The account owner must confirm the exact pending identity while signed in. Topic and reply creation, backfill, retries and reassignment honor that confirmation. Other event actors use shadows or the system."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/base.rb:88","note":"Status, deletion and recovery use partner authorization and shadow or system actors. Topic moves and flag resolution use shadow or system actors, and post edits retain the stored author after checking the remote origin."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb:437","note":"Live and backfill author blocks send an email HMAC whose key both peers derive during the handshake."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/base.rb:44","note":"New topics and replies, backfill and retries use the confirmed pairing gate for local attribution. Edits, deletion, recovery, status, moves and membership sync keep the stored author or use the link shadow. Flag creation and resolution use the system actor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/identity/matcher.rb:9","note":"A confirmed match allows attribution to the existing local account."}
      ],
      "summary":"Email-derived matching still proposes local attribution, which requires confirmation by the signed-in account owner."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/coverage.rb:65","note":"Send-time eligibility allows a tracked topic in an out-of-tree read-restricted category when its audience is at least as broad as the bridge category's."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/post_removed.rb:12","note":"Partner moderation can delete a locally authored post tracked on that bridge. PostRecovered applies the same exception to recovery."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/mirror_resolver.rb:27","note":"The implementation lacks this item's option to accept and bind a qualifying existing topic with no bridge row. It implements the prior-binding design in 2.e."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/applier.rb:83","note":"The inbox, initial worker, backfill, held release and retries use the same dispatch. Replies, edits, deletes, recoveries, status, moves, suspension, resumption and flags or review resolution resolve the topic within the bridge. New partner topics create fresh rows."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/mirror_resolver.rb:17","note":"Existing targets for replies, edits, removal, recovery, status, moves and review events require a same-bridge row at apply time, including backfill and retries. The topic creation branch only binds newly created partner topics."}
      ],
      "summary":"Replies to existing topics require a same-bridge mapping, while outbound eligibility and inbound post mutation have separate gaps."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/action/end.rb:14","note":"Local and partner bridge removal, link removal and the outbound gone response use the transactional end action, which deletes category assignments and destroys the group and its memberships."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/moderation/partner_moderators_group.rb:36","note":"The delivery flag directly adds the shadow account to the category-moderation group without local approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/moderation/partner_moderators_group.rb:41","note":"Delivery processing directly changes group membership in both directions."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/appliers/base.rb:46","note":"Inbox apply, backfill and retries pass only the delivering link's shadow identity to membership sync. Match confirmation and reassignment never grant membership. The separate admin grant excludes partner groups."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/moderation/partner_moderators_group.rb:36","note":"Automatic addition, flag-driven removal and teardown lack the required per-user audit record naming the bridge and link."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb:13","note":"Management authorization accepts category group moderators without excluding the partner group, which the feature itself assigns to the category."}
      ],
      "summary":"Deliveries change category-moderation membership for shadow accounts, while matched sign-in accounts require an independent admin grant."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_http.rb:284","note":"Downloads can use the separately registered base host even with an empty announcement. The announcement validator also accepts dotted IPv4 literals."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/address_policy.rb:23","note":"The connected-address classifier does not cover all requested NAT64 and 6to4 forms. The shared client also has link-specific private-host grants."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/hosts/sync_announced.rb:82","note":"A newly announced public upload hostname is immediately accepted on refresh without site-admin approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_http.rb:262","note":"The plugin's separate operator switch and link-specific approvals can allow private addresses independently of allowed_internal_hosts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/media/avatar_importer.rb:65","note":"Post attachments use the configured 25 MB streaming cap, 10-second read timeout and a shadow owner. Downloaded partner logos are also stored as uploads, using the system user instead of enforcing only the general extension list."}
      ],
      "summary":"Announced upload hosts feed the fetch client, while ordinary private-network access requires an operator switch and a local approval."
    }
  ]
}
```