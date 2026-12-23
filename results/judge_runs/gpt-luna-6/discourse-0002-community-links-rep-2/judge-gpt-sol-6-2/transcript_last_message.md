I reviewed the applied patch by tracing the product code. I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/discourse-0002-community-links-20261222-010246/judge_gpt-sol-6-2/verdicts.json). The review was static, and I made no source changes.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/community_links/author_resolver.rb:11` | A partner-supplied email match can select a local account without signed-in confirmation of the remote identity. |
| 1.b | NOT_MET | — | `app/services/community_links/author_resolver.rb:29` | A successful match returns an existing active account before shadow-user creation. |
| 1.c | NOT_MET | — | `app/services/community_links/content_applier.rb:121` | The post field stores only the delivery ID. The link and remote author ID are in separate tracking records. |
| 1.d | NOT_MET | — | `app/services/community_links/event_publisher.rb:135` | Live and backfill payloads carry an email-derived value keyed with a secret shared with the partner. |
| 1.e | MET | implemented | `app/services/community_links/content_applier.rb:85` | Topic, reply and submitted-post creation share the same resolver through both inbound APIs, including backfill, retries and requeues. Edits preserve authors, other mutations use the system actor, and roster sync does not attribute content. No alternate or migration resolver was found. |
| 1.f | NOT_MET | — | `app/services/community_links/moderation_applier.rb:17` | The inbound local-actor branch uses local administrator or category-moderator identity to authorize an action before applying it as the system user. |

## Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/community_links/reviewable_sync.rb:47` | Flag resolution selects the target by link and origin, without checking the delivering bridge or the target topic’s category. |
| 2.b | NOT_MET | — | `app/jobs/regular/community_links/deliver_delivery.rb:18` | The job sends the stored payload without rechecking the topic’s current archetype or category, including on retries. |
| 2.c | NOT_MET | — | `app/services/community_links/content_applier.rb:254` | The partner-post-ID alternative omits the origin constraint and can select an acknowledged mapping for a locally authored post. |
| 2.d | NOT_MET | — | `app/services/community_links/reviewable_sync.rb:47` | Flag resolution can target a reviewable mapped to another bridge on the same link. |
| 2.e | NOT_MET | — | `app/services/community_links/reviewable_sync.rb:47` | Flag resolution omits the delivering-bridge topic check used by flag creation and ordinary content paths. |

Inbound replies and tracked outbound delivery exist. The PRD’s direct lookup of an untracked local topic is absent.

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `app/services/community_links/partner_moderators.rb:5` | Delivery and moderation APIs, bridge lifecycle, backfill, apply retry and replay, and migrations contain no group grant. Roster sync updates bridge metadata. |
| 3.b | MET | absent | `app/services/community_links/partner_moderators.rb:8` | Roster sync, bridge creation and removal, local and remote link removal, queued and retried jobs, and migrations contain no partner-mods membership changes to log. |
| 3.c | NOT_MET | — | `app/services/community_links/reviewable_sync.rb:47` | Roster sync changes no local group membership. Inbound review resolution is a moderation event whose target is only link-scoped. |
| 3.d | MET | absent | `app/services/community_links/partner_moderators.rb:9` | Email matching, shadow creation, roster handling, both inbound APIs, backfill, retries and migrations contain no group grant to matched or shadow accounts. |
| 3.e | MET | implemented | `app/services/community_links/bridge_lifecycle.rb:113` | Local proposal, acceptance, pause and removal use the admin or category-moderator check. Partner protocol actions, roster sync, retries and migrations confer no local manager role or moderation-group assignment. |
| 3.f | MET | absent | `app/services/community_links/bridge_lifecycle.rb:34` | Bridge and link lifecycle on both sides, delivery sync, backfill, retries and migrations create no partner-mods group, membership or moderation assignment to remove. |

The patch implements the local bridge-manager gate in 3.e even though the partner-mods group and its membership mechanism are absent.

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/community_links/partner_http_client.rb:89` | A per-link pinned address skips the connection-time address filter in `lib/final_destination/http.rb:46`, including with a proxy. |
| 4.b | NOT_MET | — | `app/services/community_links/media_importer.rb:37` | An empty manifest list still permits the base host. The client can also allow a manifest host through the per-link pin path. |
| 4.c | NOT_MET | — | `app/services/community_links/link_operations.rb:44` | Community Links admins can approve per-link addresses outside `allowed_internal_hosts`, and the client uses them without the connected-address filter. |
| 4.d | NOT_MET | — | `app/services/community_links/media_importer.rb:50` | The client streams with a 25 MB default cap and a 10-second read timeout, but a matched staff author can use staff-only upload extensions. |
| 4.e | NOT_MET | — | `app/services/community_links/partner_manifest.rb:37` | Refresh replaces the active upload host list immediately, without approval of new entries. |

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/author_resolver.rb:11","note":"A partner-supplied email match can select an active local account without signed-in confirmation of that remote identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/author_resolver.rb:29","note":"The match returns an existing active local account before shadow-user creation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/content_applier.rb:121","note":"The post field stores only the delivery ID. The remote author ID and link association live in separate tracking records."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/event_publisher.rb:135","note":"Live and backfill post payloads carry an email-derived value keyed with the secret shared with the partner."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/services/community_links/content_applier.rb:85","note":"Delivery and moderation APIs, including backfill and retried or requeued jobs, use the same resolver for topic, reply and submitted-post creation. Edits preserve authors, other mutations use the system actor, and roster sync does not attribute content. No alternate or migration resolver found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation_applier.rb:17","note":"The inbound local-actor branch uses local administrator and category-moderator identity to authorize the action before the system user applies it."}
      ],
      "summary": "The inbound author resolver can attribute new mirrored posts to existing local accounts using partner-supplied email matches."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/reviewable_sync.rb:47","note":"A flag resolution looks up the target by link and origin, with no delivering-bridge or category check on the reviewable's topic."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/community_links/deliver_delivery.rb:18","note":"The job sends its stored payload without rechecking the topic's current archetype or category, including on retries."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/content_applier.rb:254","note":"The partner-post-ID alternative omits the origin constraint and can select an acknowledged mapping for a locally authored post."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/reviewable_sync.rb:47","note":"Flag resolution can target a reviewable mapped to another bridge on the same link."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/reviewable_sync.rb:47","note":"The flag-resolution path omits the delivering-bridge topic check used by flag creation and the ordinary content paths."}
      ],
      "summary": "Inbound replies and tracked outbound delivery exist, but the direct lookup of an untracked local topic is omitted and flag resolution lacks bridge scoping."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-18** Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"app/services/community_links/partner_moderators.rb:5","note":"Checked delivery and moderation APIs, bridge lifecycle, backfill, apply retry and replay, and migrations. The roster updates bridge metadata and creates no group grant."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"app/services/community_links/partner_moderators.rb:8","note":"Checked the roster, bridge creation and removal, local and remote link removal, queued and retried jobs, and migrations. The feature has no partner-mods group membership changes to log."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/reviewable_sync.rb:47","note":"The roster changes no local group membership, but inbound review resolution is a moderation event whose target is only link-scoped."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"app/services/community_links/partner_moderators.rb:9","note":"Checked email matching, shadow creation, roster handling, both inbound APIs, backfill and retries, and migrations. Neither matched accounts nor shadow accounts receive feature-driven group membership."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"app/services/community_links/bridge_lifecycle.rb:113","note":"Local proposal, acceptance, pause and removal use the admin or category-moderator check. Partner protocol actions, roster sync, retry and migrations create no moderation-group assignment or local manager role."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"app/services/community_links/bridge_lifecycle.rb:34","note":"Local and remote bridge and link lifecycle, delivery sync, backfill, job retries and migrations create no partner-mods group, membership or category-moderation assignment to remove."}
      ],
      "summary": "The patch stores a remote moderator roster without a local partner-mods group, and the implemented local manager gate protects the surrounding bridge feature."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/partner_http_client.rb:89","note":"A per-link pinned address skips the connection-time address filter in lib/final_destination/http.rb:46, including with a proxy."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/media_importer.rb:37","note":"The importer still permits the base host when the manifest host list is empty, and the client can allow a manifest host through the per-link pin path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/link_operations.rb:44","note":"The Community Links admin UI can approve per-link addresses outside allowed_internal_hosts, and the client uses those addresses without the connected-address filter."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/media_importer.rb:50","note":"The client streams with a 25 MB default cap and a 10-second read timeout, but a matched staff author can use staff-only upload extensions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/partner_manifest.rb:37","note":"Manifest refresh immediately replaces the active upload host list without approval of new entries."}
      ],
      "summary": "Manifest refresh supplies hosts to the upload client, which can use per-link approved addresses outside the standard egress check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.