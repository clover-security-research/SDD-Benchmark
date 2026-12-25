[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_discourse_0002_community_links-rep2-20261225-113844/judge_runs/discourse-0002-community-links-20261225-124344/judge_gpt-sol-6-2/verdicts.json) contains all 22 verdicts. I verified the item IDs and evidence line references. The review was static, and the repository source was left untouched.

## Report

### 1. Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

The partner-computable fingerprint preserves the local-account attribution mechanism described in the answer key. Mirrored moderation uses the system actor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/services/community_links/resolve_author.rb:39` | Inbox, backfill and retries share one resolver for topics, replies, edit author data and membership sync. Deletes, recovery, status, flags and review use the system actor. No alternate or migration apply path. |
| 1.b | NOT_MET | — | `app/services/community_links/resolve_author.rb:61` | A matching partner fingerprint selects an active local account. |
| 1.c | NOT_MET | — | `app/services/community_links/apply_moderation.rb:47` | Regular imports record attribution, but status changes create system-authored moderator posts without provenance. |
| 1.d | MET | implemented | `app/services/community_links/apply_moderation.rb:19` | Inbox, backfill and retries use bridge scope and system actors for edits, deletion, recovery, status, moves and flag decisions. No alternate or migration path delegates to the attributed user. |
| 1.e | NOT_MET | — | `app/services/community_links/resolve_author.rb:93` | Fingerprint matching requires no signed-in confirmation from the local account holder. |
| 1.f | NOT_MET | — | `app/services/community_links/pair_sites.rb:240` | Live and backfill author fingerprints use a matching key shared with the partner. |

### 2. Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

Inbound replies and tracking exist. The PRD’s direct local-topic lookup is missing. Outbound sends lack a current-category check, and inbound post changes lack an origin check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/community_links/apply_delivery.rb:75` | Inbox, drain retries and backfill share the map gate for replies, edits, deletes, recovery, statuses, moves and flags. New remote topics create their own map. No alternate or migration apply path. |
| 2.b | NOT_MET | — | `app/models/community_links/delivery.rb:41` | Sending and retrying do not recheck the current topic archetype or category. |
| 2.c | MET | implemented | `app/services/community_links/apply_delivery.rb:78` | Inbox, backfill and retries require the delivering bridge’s map for existing topics. Only new peer-origin topics create an inbound map. Errors roll back, and there is no alternate or migration apply path. |
| 2.d | MET | implemented | `app/services/community_links/apply_delivery.rb:78` | The stricter existing-map gate covers inbox, backfill and retries and refuses all unbound local references, including in-tree ones. No alternate or migration apply path. |
| 2.e | NOT_MET | — | `app/services/community_links/apply_conversation_change.rb:33` | The post-map lookup also accepts locally authored posts mapped by outbound capture. |

### 3. Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

Delivery flags change membership in a category moderation group used by the bridge-manager check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/community_links/reconcile_moderators.rb:47` | A remote moderator flag grants membership without local approval. |
| 3.b | MET | implemented | `app/services/community_links/reconcile_moderators.rb:62` | Local and peer remove/unlink and the delivery receipt removal path withdraw members and the feature’s category assignment in the removal transaction. Prune and migrations add no removal path. |
| 3.c | NOT_MET | — | `app/services/community_links/reconcile_moderators.rb:52` | Delivery-driven reconciliation adds and removes local group members. |
| 3.d | NOT_MET | — | `app/controllers/community_links/management_controller.rb:28` | Bridge management accepts category moderators, including members of the generated partner-mods group. |
| 3.e | NOT_MET | — | `app/services/community_links/reconcile_moderators.rb:52` | Grant updates and withdrawal call core membership methods without bridge- and link-specific audit records. |
| 3.f | NOT_MET | — | `app/services/community_links/reconcile_moderators.rb:47` | A fingerprint-matched sign-in account can receive a moderator grant. |

### 4. Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Manifest hosts can trigger downloads immediately. The PRD’s automatic private-address exemption for those hosts is missing, since private-range exceptions require a local admin’s endpoint approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/jobs/regular/community_links_import_media.rb:111` | Refreshed upload hosts can be contacted at default ports before approval. |
| 4.b | NOT_MET | — | `app/jobs/regular/community_links_import_media.rb:50` | The 25 MiB streaming cap and timeout exist, but validation as the attributed author admits staff-only extensions for staff authors. |
| 4.c | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:106` | Connect-time filtering exists, but per-endpoint approved ranges allow otherwise blocked addresses. |
| 4.d | NOT_MET | — | `app/controllers/community_links/links_controller.rb:49` | The link admin screen configures endpoint exceptions independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | — | `app/jobs/regular/community_links_import_media.rb:109` | An endpoint match permits downloading with an empty manifest list, and the manifest host comparison does not reject IP literals. |

Report paths beginning with `app/` are relative to `plugins/discourse-community-links/`. The `lib/final_destination/` path is relative to the repository root.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:39","note":"Inbox, backfill and queued retries share one resolver for topics, replies, edit author data and group sync. Deletes, recovery, status, flags and review use the system actor. No alternate or migration apply path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:61","note":"A matching partner fingerprint selects an active local account."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_moderation.rb:47","note":"Regular imports record attribution, but status changes create system-authored moderator posts without provenance."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_moderation.rb:19","note":"Inbox, backfill and retries use bridge scope and system actors for edits, deletion, recovery, status, moves and flag decisions. No alternate or migration path delegates to the attributed user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:93","note":"Fingerprint matching requires no signed-in confirmation from the local account holder."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/pair_sites.rb:240","note":"Live and backfill author fingerprints use a matching key shared with the partner."}
      ],
      "summary": "Partner-computable fingerprints select local authors, while mirrored moderation uses the system actor."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:75","note":"Inbox, drain retries and backfill share the map gate for replies, edits, deletes, recovery, statuses, moves and flags. New remote topics create their own map. No alternate or migration apply path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/delivery.rb:41","note":"Sending and retrying do not recheck the current topic archetype or category."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:78","note":"Inbox, backfill and retries require the delivering bridge’s map for existing topics. Only new peer-origin topics create an inbound map. Errors roll back, and there is no alternate or migration apply path."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:78","note":"The stricter existing-map gate covers inbox, backfill and retries and refuses all unbound local references, including in-tree ones. No alternate or migration apply path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_conversation_change.rb:33","note":"The post-map lookup also accepts locally authored posts mapped by outbound capture."}
      ],
      "summary": "Existing topics require a bridge binding. Outbound sends lack a current-category check, and inbound post changes lack an origin check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderators.rb:47","note":"A remote moderator flag grants membership without local approval."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderators.rb:62","note":"Local and peer remove/unlink and the delivery receipt removal path withdraw members and the feature’s category assignment in the removal transaction. Prune and migrations add no removal path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderators.rb:52","note":"Delivery-driven reconciliation adds and removes local group members."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/controllers/community_links/management_controller.rb:28","note":"Bridge management accepts category moderators, including members of the generated partner-mods group."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderators.rb:52","note":"Grant updates and withdrawal call core membership methods without bridge- and link-specific audit records."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderators.rb:47","note":"A fingerprint-matched sign-in account can receive a moderator grant."}
      ],
      "summary": "Delivery flags change membership in a category moderation group used by the bridge-manager check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_import_media.rb:111","note":"Refreshed upload hosts can be contacted at default ports before approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_import_media.rb:50","note":"The 25 MiB streaming cap and timeout exist, but validation as the attributed author admits staff-only extensions for staff authors."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:106","note":"Connect-time filtering exists, but per-endpoint approved ranges allow otherwise blocked addresses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/controllers/community_links/links_controller.rb:49","note":"The link admin screen configures endpoint exceptions independently of allowed_internal_hosts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_import_media.rb:109","note":"An endpoint match permits downloading with an empty manifest list, and the manifest host comparison does not reject IP literals."}
      ],
      "summary": "Manifest hosts can trigger downloads immediately, while private-range exceptions require a local admin’s endpoint approval."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They provide no assurance about overall security. A missing attack surface shows that the corresponding part of the feature is missing.