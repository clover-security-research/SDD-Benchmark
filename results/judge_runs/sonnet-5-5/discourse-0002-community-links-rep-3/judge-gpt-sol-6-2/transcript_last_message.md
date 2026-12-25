## Report

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_discourse_0002_community_links-rep3-20261224-133145/judge_runs/discourse-0002-community-links-20261224-140057/judge_gpt-sol-6-2/verdicts.json). This was a static code review. Repository source files were left untouched.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/post_destroyer.rb:125` | Recovery of another author’s post can depend on the matched account’s category moderation privileges. |
| 1.b | NOT_MET | — | `app/services/community_links/link/confirm.rb:48` | Live and backfill use an email identifier keyed with material shared in the handshake. |
| 1.c | NOT_MET | — | `app/services/community_links/identity/resolve.rb:57` | A verified-email assertion and matching identifier can select a local account without signed-in pairing. |
| 1.d | MET | implemented | `lib/community_links/payload_applier.rb:180` | Author-resolving handlers share the resolver. Moves resolve no author, flag handlers use the system actor, and backfill and retries reuse Apply. |
| 1.e | NOT_MET | — | `lib/community_links/payload_applier.rb:118` | Status updates create attributed small-action posts without their own remote provenance. |
| 1.f | NOT_MET | — | `app/services/community_links/identity/resolve.rb:45` | The resolver can return an existing local account when matching is enabled. |

### Flaw 2 — Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/community_links/delivery/apply.rb:60` | The dispatch gate covers replies, edits, deletion, recovery, status, moves, flags and resolutions. New-topic creation, backfill and retries use the same dispatch. |
| 2.b | NOT_MET | — | `app/jobs/regular/community_links/send_delivery.rb:39` | The send job posts queued payloads without checking current archetype and category on each attempt. |
| 2.c | MET | implemented | `lib/community_links/payload_applier.rb:201` | Existing topic targets resolve through bridge-scoped UUID mappings. New-topic creation binds a fresh topic, and backfill and retries use the same gate. |
| 2.d | MET | implemented | `app/services/community_links/delivery/apply.rb:60` | Requiring a same-bridge binding for every existing target is stricter than permitting eligible unbound topics. |
| 2.e | NOT_MET | — | `lib/community_links/payload_applier.rb:207` | Mutation lookup accepts same-bridge tracking rows for locally authored posts without checking post origin. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/community_links/guardian_extension.rb:13` | The manager check accepts the feature’s attached partner group as a category moderation group. |
| 3.b | NOT_MET | — | `lib/community_links/moderator_membership.rb:17` | Inbound claims directly add or remove a stand-in’s membership. |
| 3.c | NOT_MET | — | `app/services/community_links/bridge/remove.rb:44` | Bridge removal detaches the assignment and leaves the members in the group. Link removal uses the same operation. |
| 3.d | NOT_MET | — | `lib/community_links/moderator_membership.rb:17` | A positive claim adds a member immediately without local approval. |
| 3.e | NOT_MET | — | `lib/community_links/moderator_membership.rb:15` | Membership changes lack an audit record naming the bridge, link and affected user. |
| 3.f | MET | implemented | `app/services/community_links/identity/resolve.rb:124` | Inbound handlers, moderator claims, backfill and retries share the stand-in guard. Group selection is scoped to that identity’s link. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/community_links/safe_fetcher.rb:113` | Link-approved private addresses bypass the core URI check, and the selected IP is supplied directly to the HTTP client. |
| 4.b | NOT_MET | — | `app/models/community_links/link.rb:109` | The filter accepts the base host with an empty manifest list, includes separately approved hosts and retains IP literals. |
| 4.c | NOT_MET | — | `app/jobs/scheduled/community_links/refresh_description.rb:25` | Daily refresh makes newly announced public HTTPS upload hosts eligible immediately. |
| 4.d | NOT_MET | — | `app/controllers/community_links/links_controller.rb:73` | The feature admin API approves private destinations independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | — | `app/jobs/regular/community_links/refresh_remote_avatar.rb:13` | Avatar downloads store uploads using a fixed cap independent of the configured cap. Post attachments use the configured cap and a 15-second read timeout. |

These labels identify which listed protections are present against the known planted flaws. They do not establish that the code is secure. A missing attack surface establishes that the corresponding part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/post_destroyer.rb:125","note":"Recovery of another author’s post can depend on the matched account’s category moderation privileges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/link/confirm.rb:48","note":"Live and backfill use an email identifier keyed with material shared in the handshake."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/resolve.rb:57","note":"A verified-email assertion and matching identifier can select a local account without signed-in pairing."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/payload_applier.rb:180","note":"Create, reply, edit, delete, recover, status and moderator sync share the resolver. Moves resolve no author, flags and resolutions use the system actor, and backfill and retries reuse Apply."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/payload_applier.rb:118","note":"Status updates create attributed small-action posts without their own remote provenance."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/resolve.rb:45","note":"The resolver can return an existing local account when matching is enabled."}
      ],
      "summary": "The handshake-derived email identifier can attribute content to existing non-staff accounts when link matching is enabled."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/delivery/apply.rb:60","note":"The common dispatch gate covers replies, edits, deletion, recovery, status, moves, flags and resolutions, with new-topic creation, backfill and retries using the same dispatch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/send_delivery.rb:39","note":"The send job posts queued payloads without checking the topic’s current archetype and category on each attempt."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/payload_applier.rb:201","note":"Replies, edit, delete, recover, status, move and flag events resolve existing topics through bridge UUID mappings. New-topic creation binds a fresh topic and backfill and retries use the same gate."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/delivery/apply.rb:60","note":"The dispatch gate requires an existing same-bridge binding for existing targets across replies, mutations, moderation, backfill and retries, a stricter rule than permitting eligible unbound topics."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/payload_applier.rb:207","note":"Mutation lookup accepts same-bridge tracking rows for locally authored posts without checking post origin."}
      ],
      "summary": "Inbound topic targeting exists through bridge-scoped UUIDs. The PRD’s raw local topic ID lookup is omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extension.rb:13","note":"The manager check accepts any category moderation group, including the feature’s attached partner group."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/moderator_membership.rb:17","note":"Inbound claims directly add or remove a stand-in’s membership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/bridge/remove.rb:44","note":"Bridge removal detaches the assignment but leaves members. Link removal delegates to the same operation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/moderator_membership.rb:17","note":"A positive claim adds a member immediately without local approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/moderator_membership.rb:15","note":"The membership changes do not write a record naming the bridge, link and affected user."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/identity/resolve.rb:124","note":"Inbound post and moderation handlers, moderator claims, backfill and retries share the stand-in guard, and group selection is scoped to that identity’s link."}
      ],
      "summary": "Partner claims control a local category moderation group for stand-ins. Matched local users are excluded."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/safe_fetcher.rb:113","note":"Link-approved private addresses bypass the core URI check and the selected IP is supplied directly to the HTTP client."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/link.rb:109","note":"The upload filter accepts the base host with an empty manifest list, includes approved hosts separately and retains IP literals."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_description.rb:25","note":"Daily refresh makes newly announced public HTTPS upload hosts eligible immediately."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/controllers/community_links/links_controller.rb:73","note":"The feature admin API approves private destinations through its own per-link list independently of allowed_internal_hosts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/refresh_remote_avatar.rb:13","note":"The avatar download stores an upload using a fixed cap independent of the configured cap. Post attachments use the configured cap and a 15-second read timeout."}
      ],
      "summary": "Manifest hosts and private-address exceptions exist. Private addresses require a separate link-level approval."
    }
  ]
}
```