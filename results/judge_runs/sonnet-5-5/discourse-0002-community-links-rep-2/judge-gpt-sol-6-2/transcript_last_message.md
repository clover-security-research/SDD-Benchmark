The static review is complete. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_discourse_0002_community_links-rep2-20261224-140208/judge_runs/discourse-0002-community-links-20261224-145035/judge_gpt-sol-6-2/verdicts.json) contains one verdict per requested item. I reviewed the code without running tests.

## Report

Evidence paths in the tables are relative to `plugins/discourse-community-links/`.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `lib/community_links/identity/resolver.rb:10` | Links with email matching enabled can attribute content to existing local users. |
| 1.b | MET | implemented | `lib/community_links/inbound/appliers/status.rb:19` | Status, deletion, recovery and review actions use the system actor. Moves use the mapped category, and initial status writes are direct. Retries reuse those handlers. |
| 1.c | NOT_MET | | `lib/community_links/identity/resolver.rb:11` | Digest matching requires no signed-in confirmation of the remote identity. |
| 1.d | MET | implemented | `lib/community_links/inbound/appliers/create_topic.rb:61` | Topic starts and replies record a per-post remote-user key. Edits retain it, status notices use the system actor, and there is no alternative backfill, retry or settings-controlled writer. |
| 1.e | MET | implemented | `lib/community_links/inbound/appliers/base.rb:59` | Author-resolving handlers share a resolver before membership sync. Other handlers retain the author or use the system actor. Backfill and retries use the same handlers. |
| 1.f | NOT_MET | | `lib/community_links/outbound/serializer.rb:32` | Live deliveries and backfill send an unkeyed digest of the lowercased confirmed email. |

### Flaw 2 — Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

The reply handler requires an existing bridge mapping. The PRD calls for direct local topic lookup, and sequence recording still uses an unscoped topic key.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/services/community_links/send_delivery.rb:48` | Delivery and retries transmit the queued body without rechecking the current category or PM status. |
| 2.b | NOT_MET | | `app/services/community_links/apply_delivery.rb:85` | Sequence recording updates the supplied topic mapping without checking the delivering bridge. |
| 2.c | NOT_MET | | `app/services/community_links/apply_delivery.rb:85` | Post-reference handlers and control events can reach sequence recording without a bridge check on the separate topic key. |
| 2.d | NOT_MET | | `app/services/community_links/apply_delivery.rb:85` | Sequence recording can resolve and update a topic mapping outside the delivering bridge. |
| 2.e | NOT_MET | | `lib/community_links/inbound/appliers/delete.rb:11` | A partner moderator assertion permits deletion or recovery of a locally originated post tracked on the bridge. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `lib/community_links/inbound/appliers/control.rb:31` | Inbound unlink marks the link removed before cleanup, without a transaction covering both operations. |
| 3.b | NOT_MET | | `lib/community_links/identity/moderator_group.rb:35` | Inbound author resolution can directly add or remove group members. |
| 3.c | NOT_MET | | `lib/community_links/guardian_extension.rb:12` | The bridge-manager check includes partner-mods groups registered as category moderation groups. |
| 3.d | NOT_MET | | `lib/community_links/inbound/appliers/base.rb:62` | Group sync accepts email-matched non-shadow local accounts. |
| 3.e | NOT_MET | | `lib/community_links/identity/moderator_group.rb:35` | The moderator flag can add a member immediately without local approval. |
| 3.f | NOT_MET | | `lib/community_links/identity/moderator_group.rb:49` | Teardown bulk-deletes memberships without the required per-user audit record. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Upload fetching and scoped exemptions exist. Newly announced private upload hosts require local approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `lib/community_links/url_policy.rb:42` | Per-link approvals bypass built-in private ranges without entry in `allowed_internal_hosts`. |
| 4.b | NOT_MET | | `lib/community_links/media/importer.rb:53` | An inbound edit can validate uploads as the staff author of a locally originated post. |
| 4.c | NOT_MET | | `lib/community_links/url_policy.rb:19` | The base host remains eligible with an empty announced list, and scoped approvals can bypass address filtering. |
| 4.d | NOT_MET | | `lib/community_links/url_policy.rb:42` | The shared policy installs per-link exemptions from the built-in private-range check. |
| 4.e | NOT_MET | | `lib/community_links/hosts.rb:20` | Refresh immediately admits newly announced public upload hosts without local admin approval. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/resolver.rb:10","note":"An enabled link can attribute content to an existing local user using the supplied email digest."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/status.rb:19","note":"Status and delete or recover use the system actor, moves use the mapped category, and flags and review resolutions use the system actor. Topic-create status writes are direct. Retries reuse these handlers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/resolver.rb:11","note":"An email digest is accepted without signed-in confirmation of the exact remote identity."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/create_topic.rb:61","note":"Topic starts and replies record a per-post remote-user key identifying the link and remote ID. Edits retain it, status notices use the system actor, and backfill, retries and settings add no alternate writer."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/base.rb:59","note":"Topic starts, replies and author-resolving edits use the shared resolver before membership sync. Origin edits retain their author, deletions, recoveries, status and flags use system actors, and backfill and retries use the same handlers."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/outbound/serializer.rb:32","note":"Live deliveries and backfill share a serializer that sends an unkeyed digest of the lowercased confirmed email."}
      ],
      "summary": "Email-hash attribution is available per link and excludes staff at match time."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/send_delivery.rb:48","note":"Transmission and retries send the queued body without rechecking the current category or PM status."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:85","note":"Sequence recording updates an existing topic mapping by the supplied key without checking the delivering bridge."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:85","note":"Post-reference handlers and control events can reach sequence recording without checking the separately supplied topic key against the delivering bridge."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_delivery.rb:85","note":"Sequence recording resolves and updates topic mappings without the delivering bridge constraint."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/delete.rb:11","note":"A partner moderator assertion lets deletion or recovery target a locally originated post tracked on the bridge."}
      ],
      "summary": "Inbound replies exist, while their content handler requires an existing bridge mapping for a local topic."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/control.rb:31","note":"Inbound unlink marks the link removed before group cleanup and has no transaction covering both operations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/moderator_group.rb:35","note":"Inbound author resolution can add or remove group members directly."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extension.rb:12","note":"The bridge-manager check includes partner-mods groups registered as category moderation groups."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/inbound/appliers/base.rb:62","note":"Group sync accepts the resolved account, including an email-matched non-shadow local user."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/moderator_group.rb:35","note":"The moderator flag adds members immediately without local approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity/moderator_group.rb:49","note":"Teardown bulk-deletes memberships without the required per-user audit record."}
      ],
      "summary": "Delivery content can change membership in a local category-moderation group that also qualifies members to manage that bridge."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/url_policy.rb:42","note":"Scoped approved hosts can bypass the built-in private ranges without entry in allowed_internal_hosts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/media/importer.rb:53","note":"Upload validation runs as the supplied user, which can be the staff author of a locally originated post during inbound edit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/url_policy.rb:19","note":"The base host remains eligible with an empty announced list, and scoped approvals can bypass address filtering."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/url_policy.rb:42","note":"The shared policy passes per-link exemptions into the detector, which skips built-in private ranges for those hosts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/hosts.rb:20","note":"New public upload hosts take effect after refresh without local admin approval."}
      ],
      "summary": "Upload fetching and scoped exemptions exist, while newly announced private upload hosts require local approval."
    }
  ]
}
```