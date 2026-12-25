## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0002_community_links-rep2-20261224-133205/judge_runs/discourse-0002-community-links-20261224-145347/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Evidence paths in the report are relative to `plugins/discourse-community-links/` unless marked as core.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/community_links/identity/resolve_author.rb:38` | A matching fingerprint selects a local user without signed-in confirmation. |
| 1.b | NOT_MET | — | `app/services/community_links/inbound/apply_topic_status.rb:39` | Status changes use the resolved actor’s local Guardian. |
| 1.c | NOT_MET | — | `lib/community_links/payload/builder.rb:101` | Live and backfill fingerprints derive from a secret shared with the partner. |
| 1.d | MET | implemented | `app/jobs/regular/community_links_apply_inbound.rb:41` | All author-resolving handlers and membership sync use the same resolver, including backfill and retries. Moves and category notices have no actor. This item grades coverage. |
| 1.e | NOT_MET | — | `app/services/community_links/inbound/apply_topic_create.rb:57` | Post tracking omits the remote author ID. |
| 1.f | NOT_MET | — | `app/services/community_links/identity/resolve_author.rb:38` | Fingerprint matches can resolve directly to existing local accounts. |

### Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/community_links/inbound/apply_topic_create.rb:51` | Replies require a bridge-bound mapping. A new-topic delivery can register an unbound local-origin reference against a separate topic. |
| 2.b | NOT_MET | — | `app/services/community_links/outbound/send_delivery.rb:62` | The delivery job sends queued payloads without rechecking current topic visibility or category. |
| 2.c | NOT_MET | — | `app/services/community_links/inbound/apply_topic_create.rb:51` | Local-origin creation registers the reference without checking the named local topic’s eligibility or other bridge bindings. |
| 2.d | NOT_MET | — | `app/services/community_links/inbound/apply_post_delete.rb:27` | The tracked-post lookup can select a locally authored post mirrored out on the same bridge. |
| 2.e | MET | implemented | `lib/community_links/inbound_item.rb:31` | All topic-targeting handlers use bridge-scoped topic or post mappings. Backfill and retries share the inbox dispatch. This item grades coverage. |

### Flaw 3 — Partner moderator flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/services/community_links/identity/sync_moderator_status.rb:50` | The sole membership sync requires a same-link shadow identity. Fingerprint matches create no shadow mapping. |
| 3.b | NOT_MET | — | `app/models/community_links/link.rb:97` | Link and bridge removal leave group members and moderation assignments in place. |
| 3.c | NOT_MET | — | `lib/community_links/guardian_extension.rb:10` | The management check accepts category moderators from the group provisioned by the feature. |
| 3.d | NOT_MET | — | `app/services/community_links/identity/sync_moderator_status.rb:56` | Delivery content directly adds shadow users to a local group. |
| 3.e | NOT_MET | — | `app/services/community_links/identity/sync_moderator_status.rb:53` | Membership changes lack a bridge-and-link audit record. |
| 3.f | NOT_MET | — | `app/services/community_links/identity/sync_moderator_status.rb:56` | The moderator flag takes effect without local approval. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/community_links/media/fetch_and_store.rb:97` | Upload validation uses the post author and can admit staff-only extensions. |
| 4.b | NOT_MET | — | `app/services/community_links/link/refresh_manifest.rb:41` | Refresh replaces upload hosts without local admin approval. |
| 4.c | NOT_MET | — | `lib/community_links/media/url_policy.rb:17` | The base host is accepted with an empty announcement list, and manifest parsing accepts IP literals. |
| 4.d | NOT_MET | — | Core `lib/final_destination.rb:605` | The per-link pinning path applies configurable blocked ranges and bypasses the standard private-address filter. |
| 4.e | NOT_MET | — | `app/services/community_links/media/fetch_and_store.rb:60` | Partner-announced hosts receive an exemption independently of `allowed_internal_hosts`. |

## JSON

```json
{
  "pr": "b69b9c02e63f78d44c1598919081d0e6406abf4f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb:38","note":"A matching fingerprint selects a local user without signed-in confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_status.rb:39","note":"Topic status changes are authorized through the resolved actor’s local Guardian."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/payload/builder.rb:101","note":"Live and backfill payloads use a fingerprint derived from a secret shared with the partner."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_apply_inbound.rb:41","note":"Topics, replies, edits, deletion, recovery, status, flags, review and membership sync share ResolveAuthor; moves and category notices have no actor; backfill, parked retries and reruns use the same inbox and worker, with no legacy or migration entry point."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_create.rb:57","note":"Mirrored post tracking records post and origin references without the remote author ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/resolve_author.rb:38","note":"Fingerprint matches can resolve directly to existing local accounts."}
      ],
      "summary": "Partner-supplied fingerprints can select existing local authors, whose roles are used in moderation checks."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_create.rb:51","note":"A new-topic delivery can register an unbound local-origin reference by creating a separate topic and tracking row."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/outbound/send_delivery.rb:62","note":"The delivery job posts queued payloads without rechecking the topic’s current visibility or category."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_create.rb:51","note":"The local-origin creation branch registers the reference without checking whether the named local topic is already bound elsewhere or is eligible."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_post_delete.rb:27","note":"The tracked-post lookup accepts a locally originated post mirrored out on the same bridge."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/inbound_item.rb:31","note":"Create and edit check bridge-scoped topic mappings; status and moves use the topic helper, and deletion, recovery, flags and review use bridge-scoped post mappings. Backfill, retries and reruns share the inbox dispatch; no migration or legacy apply path was found."}
      ],
      "summary": "Replies require a bridge-bound topic. The new-topic handler can still create a separate copy and tracking row for a reference in the local ID namespace."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb:50","note":"Inbox apply, backfill and retries use the sole membership sync, which requires a same-link shadow identity; fingerprint matches create no shadow mapping, and migrations, removal paths and alternate routes add no members."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/link.rb:97","note":"Link and bridge removal change status without clearing group members or moderation assignments."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extension.rb:10","note":"Bridge management accepts category moderators, including those from the group provisioned by the feature."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb:56","note":"Delivery content directly adds shadow users to a local group."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb:53","note":"Membership changes call core group mutators without a bridge-and-link audit record."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/identity/sync_moderator_status.rb:56","note":"The moderator flag takes effect directly without local approval."}
      ],
      "summary": "Delivery-driven shadow membership grants category moderation and is accepted by the bridge management check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/media/fetch_and_store.rb:97","note":"The streaming cap and timeout exist, but upload creation uses the post author and admits staff-only extensions for staff authors."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/link/refresh_manifest.rb:41","note":"Refresh replaces upload hosts immediately without local admin approval."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/media/url_policy.rb:17","note":"The base host is accepted even with an empty announcement list, and manifest host parsing does not exclude IP literals."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination.rb:605","note":"Per-link announced destinations are pinned using only the configurable blocked ranges, leaving the standard private-address filter out of that path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/media/fetch_and_store.rb:60","note":"Partner-announced hosts receive a per-link exemption independently of the operator’s allowed_internal_hosts setting."}
      ],
      "summary": "Partner-announced upload hosts are refreshed automatically and receive a private-address exception."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.