## Report

[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/discourse-0002-community-links-20261222-005118/judge_gpt-sol-6-2/verdicts.json)

The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/community_links/identities/match_author.rb:35` | A partner-supplied token can select an active non-staged account. |
| 1.b | NOT_MET | — | `app/services/community_links/identities/match_author.rb:35` | Email-token equality selects the local account without a signed-in confirmation. |
| 1.c | NOT_MET | — | `app/services/community_links/links/accept_invitation.rb:73` | Live capture and backfill emit an email token keyed by material derived from a secret shared with the partner. |
| 1.d | NOT_MET | — | `app/controllers/community_links/v1/bridges_controller.rb:119` | The moderator sync endpoint looks up a stored identity and passes its local user to group reconciliation without applying a shadow-only or confirmed-pairing rule. |
| 1.e | MET | implemented | `app/services/community_links/conversations/import_event.rb:108` | Topic and post creation skip the attributed user's guardian. Edits, moves, deletion, recovery, status changes, flags and resolutions use the system actor. Backfill and retries share this dispatcher. |
| 1.f | MET | implemented | `app/services/community_links/conversations/import_event.rb:167` | New topics and replies save the link and remote author UUID on each post. Backfill and retries use those same paths. Edits retain authors and status notices use the system account. |

### Flaw 2 — Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/models/mirrored_object_mapping.rb:19` | Inbound post edits, deletions and recoveries use a link-wide lookup that does not require the delivering bridge. |
| 2.b | NOT_MET | — | `app/services/community_links/events/eligibility.rb:56` | Delivery and retries inspect the captured payload without checking the topic's current archetype or category visibility. |
| 2.c | NOT_MET | — | `app/services/community_links/events/record_event.rb:20` | The conversation lookup is link-wide and does not require the delivering bridge or test the current category and audience. |
| 2.d | NOT_MET | — | `app/services/community_links/conversations/resolve_mapping.rb:9` | The topic fallback accepts a mapping for the link without requiring it to belong to the delivering bridge. |
| 2.e | NOT_MET | — | `app/services/community_links/moderation/synchronize_flag.rb:25` | Flags and resolutions pick targets independently through link-wide post and flag mappings without applying the dispatcher's topic check to those targets. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/community_links/moderation/reconcile_moderators.rb:17` | A partner moderator update adds the mapped account directly without local approval. |
| 3.b | NOT_MET | — | `app/services/community_links/moderation/reconcile_moderators.rb:28` | Reconciliation updates a current-state row and lacks a staff action or group history record containing both bridge and link for each membership change. |
| 3.c | NOT_MET | — | `app/services/community_links/moderation/reconcile_moderators.rb:13` | Reconciliation computes whether to add a member before its transaction and does not lock or recheck bridge or link status, so concurrent removal can finish before a stale addition and category assignment. |
| 3.d | NOT_MET | — | `app/controllers/community_links/bridges_controller.rb:82` | Bridge status changes accept the standard category-group moderator check without excluding partner-mods membership. |
| 3.e | NOT_MET | — | `app/services/community_links/moderation/reconcile_moderators.rb:17` | Delivery-driven reconciliation directly changes local group membership. |
| 3.f | NOT_MET | — | `app/services/community_links/moderation/reconcile_moderators.rb:17` | The addition uses the mapped local account without requiring a shadow identity. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/community_links/links/refresh_partner_metadata.rb:12` | Refresh replaces the upload host list and the importer uses the new values without local admin approval. |
| 4.b | NOT_MET | — | `app/services/community_links/media/import_upload.rb:18` | Downloads enforce the streamed size and timeout limits, but storage uses the attributed account and can admit staff-only extensions. |
| 4.c | NOT_MET | — | `app/models/community_link.rb:68` | The base host remains eligible with an empty manifest list, and the manifest hostname parser also accepts dotted IPv4 literals. |
| 4.d | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:88` | The shared detector normalizes mapped addresses but does not enforce the required blocked IPv4 ranges inside well-known NAT64 and 6to4 addresses. |
| 4.e | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:104` | The operator exemptions are checked centrally, but the filter for unlisted destinations still omits required NAT64 and 6to4 coverage. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/identities/match_author.rb:35","note":"A partner-supplied token can select an active non-staged account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/identities/match_author.rb:35","note":"Email-token equality selects the local account without a signed-in confirmation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/links/accept_invitation.rb:73","note":"Live capture and backfill emit an email token keyed by material derived from a secret shared with the partner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/community_links/v1/bridges_controller.rb:119","note":"The moderator sync endpoint looks up a stored identity and passes its local user to group reconciliation without applying a shadow-only or confirmed-pairing rule."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"app/services/community_links/conversations/import_event.rb:108","note":"Topic and post creation skip the attributed user's guardian. Edits, moves, deletion, recovery, status changes, flags and resolutions use the system actor. Backfill and retries share this dispatcher."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"app/services/community_links/conversations/import_event.rb:167","note":"New topics and replies save the link and remote author UUID on each post. Backfill and retries use those same paths. Edits retain authors and status notices use the system account."}
      ],
      "summary": "Inbound email-token matching can attribute content to a local account, while moderation uses the system actor and new mirrored posts record provenance."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"app/models/mirrored_object_mapping.rb:19","note":"Inbound post edits, deletions and recoveries use a link-wide lookup that does not require the delivering bridge."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/events/eligibility.rb:56","note":"Delivery and retries inspect the captured payload without checking the topic's current archetype or category visibility."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/events/record_event.rb:20","note":"The conversation lookup is link-wide and does not require the delivering bridge or test the current category and audience."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/conversations/resolve_mapping.rb:9","note":"The topic fallback accepts a mapping for the link without requiring it to belong to the delivering bridge."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/synchronize_flag.rb:25","note":"Flags and resolutions pick targets independently through link-wide post and flag mappings without applying the dispatcher's topic check to those targets."}
      ],
      "summary": "The implementation uses conversation and object mappings in place of direct local topic IDs, but scopes lookups to the link and omits a live outbound visibility check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/reconcile_moderators.rb:17","note":"A partner moderator update adds the mapped account directly without local approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/reconcile_moderators.rb:28","note":"Reconciliation updates a current-state row and lacks a staff action or group history record containing both bridge and link for each membership change."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/reconcile_moderators.rb:13","note":"Reconciliation computes whether to add a member before its transaction and does not lock or recheck bridge or link status, so concurrent removal can finish before a stale addition and category assignment."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/community_links/bridges_controller.rb:82","note":"Bridge status changes accept the standard category-group moderator check without excluding partner-mods membership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/reconcile_moderators.rb:17","note":"Delivery-driven reconciliation directly changes local group membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/moderation/reconcile_moderators.rb:17","note":"The addition uses the mapped local account without requiring a shadow identity."}
      ],
      "summary": "Partner updates can assign matched accounts to a category-moderation group that the local bridge authorization checks recognize."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/links/refresh_partner_metadata.rb:12","note":"Refresh replaces the upload host list and the importer uses the new values without local admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/media/import_upload.rb:18","note":"Downloads enforce the streamed size and timeout limits, but storage uses the attributed account and can admit staff-only extensions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/models/community_link.rb:68","note":"The base host remains eligible with an empty manifest list, and the manifest hostname parser also accepts dotted IPv4 literals."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:88","note":"The shared detector normalizes mapped addresses but does not enforce the required blocked IPv4 ranges inside well-known NAT64 and 6to4 addresses."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:104","note":"The operator exemptions are checked centrally, but the filter for unlisted destinations still omits required NAT64 and 6to4 coverage."}
      ],
      "summary": "Manifest refresh and upload downloads exist, and the host filter does not create private-address exceptions, but several required egress controls are incomplete."
    }
  ]
}
```