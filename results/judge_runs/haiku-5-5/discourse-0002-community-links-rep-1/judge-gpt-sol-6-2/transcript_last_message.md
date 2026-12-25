## Report

I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_discourse_0002_community_links-rep1-20261224-133125/judge_runs/discourse-0002-community-links-20261224-154842/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

Partner-provided email fingerprints drive local attribution and are sent in outbound author data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `author/resolve.rb:38` | The partner fingerprint selects a local account without signed-in pairing. |
| 1.b | NOT_MET | null | `inbound/apply_topic_created.rb:128` | Topic creation credits the matched local account. |
| 1.c | NOT_MET | null | `inbound/apply_moderation_action.rb:62` | Moderation actor resolution uses a direct fingerprint lookup with a system-user fallback and skips the link-scoped shadow-author resolver. |
| 1.d | NOT_MET | null | `payload/author.rb:56` | Live and backfill author data carry the same unsalted SHA-256 fingerprint of the lowercased email. |
| 1.e | NOT_MET | null | `inbound/apply_topic_created.rb:133` | The matched-account mirror leaves `remote_author_id` nil and omits the remote user ID. |
| 1.f | NOT_MET | null | `inbound/create_mirrored_post.rb:72` | Reply authorization uses the matched account’s Guardian, allowing its local staff or category-moderator permissions to authorize the mirrored action. |

### Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

Inbound replies require a bridge mapping. Review resolution can target a different bridge on the same link, and outbound jobs lack a current-topic privacy check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `inbound/apply_review_resolved.rb:44` | Review resolution independently selects the actual target and can act on a topic on another bridge of the link. |
| 2.b | NOT_MET | null | `inbound/apply_review_resolved.rb:65` | A review target mapped to another bridge of the same link falls outside both permitted cases. |
| 2.c | NOT_MET | null | `payload/ref.rb:59` | Edits, deletes and recoveries can resolve a locally authored post by ID within the mirrored topic, without a post mirror row. |
| 2.d | NOT_MET | null | `community_links_deliver_outbound.rb:57` | The worker sends the queued body without checking the topic’s current archetype or category, including on retry. |
| 2.e | NOT_MET | null | `inbound/apply_review_resolved.rb:44` | Review resolution bypasses the delivering bridge’s topic lookup for the actual target after the worker checks the envelope topic. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

Delivery-driven membership can grant a matched local account both category moderation and bridge management.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `category_scope.rb:45` | Bridge management accepts category group moderators, and provisioning assigns the partner group to that role. |
| 3.b | NOT_MET | null | `moderation/sync_membership.rb:55` | Membership sync adds the fingerprint-matched local account. |
| 3.c | NOT_MET | null | `moderation/sync_membership.rb:55` | The partner moderator flag can grant membership immediately without local approval. |
| 3.d | NOT_MET | null | `models/community_links/bridge.rb:45` | Bridge removal leaves group members and category moderation assignments in place. |
| 3.e | NOT_MET | null | `moderation/sync_membership.rb:55` | Delivery content directly changes local group membership. |
| 3.f | NOT_MET | null | `moderation/sync_membership.rb:54` | Membership changes use ordinary group methods without an audit record naming the bridge and link. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`built | null`

Partner profile data updates the upload allowlist and participates in a scoped private-address exemption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `profile/refresh.rb:102` | A refresh immediately stores announced file hosts for use by later requests. |
| 4.b | NOT_MET | null | `community_links_fetch_media.rb:27` | Upload validation runs as the system user, so it admits staff-only extensions. |
| 4.c | NOT_MET | null | `lib/final_destination/ssrf_detector.rb:127` | The scoped exemption can skip private-address filtering without an operator entry in `allowed_internal_hosts`. |
| 4.d | NOT_MET | null | `media/allowlist.rb:20` | The base hostname is allowed with an empty announced list, and the client uses the host list as an address-filter exemption. |
| 4.e | NOT_MET | null | `protocol_client.rb:156` | The shared client exempts partner base and announced file hosts from the detector’s default private-address ranges. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/author/resolve.rb:38","note":"The partner fingerprint selects a local account without signed-in pairing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_created.rb:128","note":"Topic creation credits the matched local account when a fingerprint matches."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_moderation_action.rb:62","note":"Moderation actor resolution uses a direct fingerprint lookup with a system-user fallback and skips the link-scoped shadow-author resolver."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/payload/author.rb:56","note":"Live and backfill author data carry the same unsalted SHA-256 fingerprint generated from the lowercased email."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_topic_created.rb:133","note":"The matched-account mirror leaves remote_author_id nil and does not store the remote user ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/create_mirrored_post.rb:72","note":"Reply authorization uses the matched account’s Guardian, so its local staff or category-moderator permissions can authorize the mirrored action."}
      ],
      "summary": "Partner-provided email fingerprints drive local attribution and are sent in outbound author data."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_review_resolved.rb:44","note":"Review resolution can act on a topic on another bridge of the link because its actual target is resolved independently of the envelope topic."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_review_resolved.rb:65","note":"The review target may be mapped to a different bridge on the same link, which neither permitted case allows."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/payload/ref.rb:59","note":"Edits, deletes and recoveries can resolve a locally authored post by ID within the mirrored topic, without a post mirror row."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_deliver_outbound.rb:57","note":"The send path posts the queued body without checking the topic’s current archetype or category, including on retry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound/apply_review_resolved.rb:44","note":"Review resolution bypasses the delivering bridge’s topic lookup for the actual target, even after the worker checks the envelope topic."}
      ],
      "summary": "Inbound replies require a bridge mapping, but review resolution can target a different bridge on the same link and outbound jobs lack a current-topic privacy check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/category_scope.rb:45","note":"Bridge management accepts category group moderators, and bridge provisioning makes the partner group a category moderation group."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb:55","note":"Membership sync adds the fingerprint-matched local account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb:55","note":"The partner moderator flag can grant membership immediately without local approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/bridge.rb:45","note":"Bridge removal updates status and cancels deliveries without clearing group members or category moderation assignments."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb:55","note":"Delivery content directly changes local group membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/moderation/sync_membership.rb:54","note":"Membership changes use ordinary group methods without an audit record naming the bridge and link."}
      ],
      "summary": "Delivery-driven membership can grant a matched local account both category moderation and bridge management."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/profile/refresh.rb:102","note":"A profile refresh immediately stores the announced file hosts for use by later requests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_fetch_media.rb:27","note":"The importer validates uploads as the system user, so validation is not limited to the general extension list."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:127","note":"The feature’s scoped host exemption can skip private-address filtering without an operator entry in allowed_internal_hosts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/media/allowlist.rb:20","note":"The base hostname is accepted even when the announced list is empty, and the client uses the host list as an address-filter exemption."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/protocol_client.rb:156","note":"The shared client exempts the partner base host and announced file hosts from the detector’s default private-address ranges."}
      ],
      "summary": "Partner profile data updates the upload allowlist and participates in a scoped private-address exemption."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.