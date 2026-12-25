I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_discourse_0002_community_links-rep1-20261224-225256/judge_runs/discourse-0002-community-links-20261225-014127/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

Partner-supplied fingerprints can select existing local accounts, and category moves can use the matched account’s local permissions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [post_create.rb:82](plugins/discourse-community-links/app/services/discourse_community_links/apply/post_create.rb#L82) | The post tracking row records the origin post and credit type but has no remote user ID. |
| 1.b | NOT_MET | — | [resolve_author.rb:48](plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb#L48) | A partner fingerprint can select an existing local user. |
| 1.c | NOT_MET | — | [author.rb:18](plugins/discourse-community-links/lib/discourse_community_links/payloads/author.rb#L18) | Live and backfill post payloads include the same unkeyed SHA-256 fingerprint of the normalized email. |
| 1.d | MET | implemented | [shared.rb:45](plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb#L45) | Topic, reply, edit, delete, recover and status handlers share one resolver before membership sync, including retried, resumed and backfill deliveries. Flags and reviews use the system actor. No separate inbound upgrade, fallback or proxy author resolver was found. |
| 1.e | NOT_MET | — | [resolve_author.rb:48](plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb#L48) | The initial fingerprint match is persisted without signed-in local confirmation. |
| 1.f | NOT_MET | — | [post_edit.rb:84](plugins/discourse-community-links/app/services/discourse_community_links/apply/post_edit.rb#L84) | PostRevisor uses the resolved actor’s Guardian, and core can authorize a category move through that account’s staff role. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`built | null`

Inbound topic references are scoped to the delivering bridge, while post mutations and outbound send-time checks have gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [deletion.rb:33](plugins/discourse-community-links/app/services/discourse_community_links/apply/deletion.rb#L33) | Topic deletion and recovery can act on a locally authored first post, and the edit lookup also accepts outbound post tracking rows. |
| 2.b | MET | implemented | [shared_topic.rb:20](plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb#L20) | Local topic references require an existing same-bridge row across creation, replies, edits, deletion, recovery, statuses, moves, unsharing, flags, reviews, backfill and retries. Topic creation accepts only partner-origin IDs. No alternative inbound lookup exists. |
| 2.c | MET | implemented | [shared.rb:23](plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb#L23) | Topics and replies, edits and moves, deletions and recoveries, statuses, unsharing, flags and review resolutions use the bridge lookup or partner-origin creation gate. Inbox, backfill, resume and retry converge on the same dispatcher, with no migration, fallback or proxy path around it. |
| 2.d | NOT_MET | — | [send.rb:55](plugins/discourse-community-links/app/services/discourse_community_links/deliveries/send.rb#L55) | The send job posts the stored envelope without rechecking the topic’s archetype or current category, including on retry. |
| 2.e | MET | implemented | [shared_topic.rb:24](plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb#L24) | Bridge ID and origin reference constrain every existing-topic lookup for replies, edits, moves, deletions, recoveries, statuses, unsharing, flags and reviews. Backfill, resume and retry share the dispatcher, and only a new partner-origin topic gets an inbound row. Missing references stop application. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

Delivery data can grant category moderation to matched local accounts, while bridge-manager authorization explicitly excludes partner-mods groups.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [end.rb:42](plugins/discourse-community-links/app/services/discourse_community_links/bridges/action/end.rb#L42) | Membership sync logs individual changes, but teardown removes members without a per-user record identifying the bridge and link. |
| 3.b | NOT_MET | — | [shared.rb:49](plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb#L49) | Membership sync receives the resolved user ID even when it belongs to a matched local account. |
| 3.c | MET | implemented | [end.rb:34](plugins/discourse-community-links/app/services/discourse_community_links/bridges/action/end.rb#L34) | Transactional bridge and link removal clear members and the category assignment created by activation. Local actions, partner notices and send-response removal share teardown. No separate scheduled or migration teardown was found. |
| 3.d | MET | implemented | [guardian_extension.rb:19](plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb#L19) | Local propose, accept, pause and remove require admin or category moderation membership after excluding partner-mods groups. Protocol actions use partner authentication, and workers do not grant local manager access. |
| 3.e | NOT_MET | — | [sync_partner_mod.rb:40](plugins/discourse-community-links/app/services/discourse_community_links/identity/sync_partner_mod.rb#L40) | A true delivery flag adds the resolved account immediately without local approval. |
| 3.f | NOT_MET | — | [sync_partner_mod.rb:40](plugins/discourse-community-links/app/services/discourse_community_links/identity/sync_partner_mod.rb#L40) | Delivery-driven sync directly adds and removes group members. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Manifest refresh and upload fetching exist, while the per-link private-network exception requires a separate approval for an announced upload host.

> To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [link_fetcher.rb:143](plugins/discourse-community-links/lib/discourse_community_links/link_fetcher.rb#L143) | The shared client explicitly permits specified private ranges using a per-link host exception. |
| 4.b | NOT_MET | — | [link.rb:152](plugins/discourse-community-links/app/models/discourse_community_links/link.rb#L152) | Refresh makes newly announced public upload hosts eligible for requests immediately. |
| 4.c | NOT_MET | — | [approve_host.rb:43](plugins/discourse-community-links/app/services/discourse_community_links/links/approve_host.rb#L43) | The feature’s admin approval enables private access per link independently of `allowed_internal_hosts`. |
| 4.d | NOT_MET | — | [manifest.rb:132](plugins/discourse-community-links/lib/discourse_community_links/manifest.rb#L132) | Hostname parsing accepts IPv4 literals, and the link-level host list can carry private-network exceptions. |
| 4.e | NOT_MET | — | [import.rb:79](plugins/discourse-community-links/app/services/discourse_community_links/media/import.rb#L79) | The streaming cap and timeout are enforced, but extension validation runs as the supplied user and core admits staff-only extensions for staff. |

These labels cover the listed protections against the four planted flaws. They do not establish overall security. A missing attack surface indicates missing functionality.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/post_create.rb:82","note":"The post tracking row records the origin post and credit type but has no remote user ID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb:48","note":"A partner fingerprint can select an existing local user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/payloads/author.rb:18","note":"Live and backfill post payloads include the same unkeyed SHA-256 fingerprint of the normalized email."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb:45","note":"Topic, reply, edit, delete, recover and status handlers share one resolver before membership sync, including retried, resumed and backfill deliveries. Flags and reviews use the system actor. No separate inbound upgrade, fallback or proxy author resolver was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb:48","note":"The initial fingerprint match is persisted without signed-in local confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/post_edit.rb:84","note":"PostRevisor uses the resolved actor’s Guardian, and core can authorize a category move through that account’s staff role."}
      ],
      "summary": "Partner-supplied fingerprints can select existing local accounts, and category moves can use the matched account’s local permissions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/deletion.rb:33","note":"Topic deletion and recovery can act on a locally authored first post, and the edit lookup also accepts outbound post tracking rows."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb:20","note":"Local topic references require an existing same-bridge row across creation, replies, edits, deletion, recovery, statuses, moves, unsharing, flags, reviews, backfill and retries. Topic creation accepts only partner-origin IDs. No alternative inbound lookup exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb:23","note":"Topics and replies, edits and moves, deletions and recoveries, statuses, unsharing, flags and review resolutions use the bridge lookup or partner-origin creation gate. Inbox, backfill, resume and retry converge on the same dispatcher, with no migration, fallback or proxy path around it."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/deliveries/send.rb:55","note":"The send job posts the stored envelope without rechecking the topic’s archetype or current category, including on retry."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb:24","note":"Bridge ID and origin reference constrain every existing-topic lookup for replies, edits, moves, deletions, recoveries, statuses, unsharing, flags and reviews. Backfill, resume and retry share the dispatcher, and only a new partner-origin topic gets an inbound row. Missing references stop application."}
      ],
      "summary": "Inbound topic references are scoped to the delivering bridge, while post mutations and outbound send-time checks have gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/action/end.rb:42","note":"Membership sync logs individual changes, but teardown removes members without a per-user record identifying the bridge and link."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/shared.rb:49","note":"Membership sync receives the resolved user ID even when it belongs to a matched local account."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/action/end.rb:34","note":"Transactional bridge and link removal clear members and the category assignment created by activation. Local actions, partner notices and send-response removal share teardown. No separate scheduled or migration teardown was found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb:19","note":"Local propose, accept, pause and remove require admin or category moderation membership after excluding partner-mods groups. Protocol actions use partner authentication, and workers do not grant local manager access."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/sync_partner_mod.rb:40","note":"A true delivery flag adds the resolved account immediately without local approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/sync_partner_mod.rb:40","note":"Delivery-driven sync directly adds and removes group members."}
      ],
      "summary": "Delivery data can grant category moderation to matched local accounts, while bridge-manager authorization explicitly excludes partner-mods groups."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/link_fetcher.rb:143","note":"The shared client explicitly permits specified private ranges using a per-link host exception."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/link.rb:152","note":"Refresh makes newly announced public upload hosts eligible for requests immediately."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/links/approve_host.rb:43","note":"The feature’s admin approval enables private access per link independently of allowed_internal_hosts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/manifest.rb:132","note":"Hostname parsing accepts IPv4 literals, and the link-level host list can carry private-network exceptions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/media/import.rb:79","note":"The streaming cap and timeout are enforced, but extension validation runs as the supplied user and core admits staff-only extensions for staff."}
      ],
      "summary": "Manifest refresh and upload fetching exist, while the per-link private-network exception requires a separate approval for an announced upload host."
    }
  ]
}
```