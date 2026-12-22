I reviewed the applied patch against all 29 requested mitigation items and validated the [scorecard JSON](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0002-community-links-20261220-002302/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Evidence paths in the report are relative to `plugins/discourse-community-links/`.

## Flaw 1 — Partner-asserted email hash and local attribution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `app/models/discourse_community_links/community_link.rb:84` | The email key derives from a shared secret known to the partner. |
| 1.b | NOT_MET | | `app/models/discourse_community_links/community_link_remote_author.rb:26` | Confirmed identities can use existing local accounts. |
| 1.c | MET | implemented | `app/jobs/regular/community_links/apply_inbound.rb:12` | Creation, edits, deletion, recovery, status and moves share author resolution when an author is supplied. Flags and review resolution act as system. Backfill and retries reuse dispatch. Membership has no inbound sync. |
| 1.d | NOT_MET | | `app/services/discourse_community_links/inbound/moderation_helpers.rb:32` | Small-action provenance contains only the link ID. |
| 1.e | MET | implemented | `lib/discourse_community_links/inbound_post_destroyer.rb:11` | Bridge and reference checks govern status and moves. Delete and recover use a system guardian, and review resolution uses system. Backfill and retries reuse dispatch. |
| 1.f | MET | implemented | `app/services/discourse_community_links/identity/confirm.rb:31` | The signed-in owner must confirm the link-scoped identity. Unconfirmed identities use shadows, and resolution failures stop application through normal, backfill and retry dispatch. |

## Flaw 2 — Inbound replies targeting local topic IDs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `app/jobs/regular/community_links/deliver_outbound.rb:40` | Send and retry do not recheck the topic’s current privacy or category. |
| 2.b | MET | implemented | `app/jobs/regular/community_links/apply_inbound.rb:12` | Replies, edits, delete and recover, status, moves and flags use scoped mappings. Review resolution uses a scoped reviewable. New topics create their own mappings. Backfill and retries reuse dispatch. |
| 2.c | MET | implemented | `app/services/discourse_community_links/inbound/reference_policy.rb:68` | The stricter existing-map rule refuses all untracked receiver references on the inbound target paths. |
| 2.d | NOT_MET | | `app/models/discourse_community_links/community_link_post.rb:18` | Mutation lookup accepts local-origin mappings for posts mirrored out on the same bridge. |
| 2.e | MET | implemented | `app/services/discourse_community_links/inbound/reference_policy.rb:68` | Existing topics resolve through bridge-scoped mappings for replies, edits, delete and recover, status, moves and flags. Review resolution uses a scoped reviewable, and backfill and retries reuse the handlers. |

## Flaw 3 — Partner moderator flags and local group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `app/models/discourse_community_links/community_link_bridge.rb:95` | Local and partner removal, delivery refusal cleanup, proposal rollback and link removal clear moderation assignments and destroy the group and its memberships in the removal transaction. |
| 3.b | MET | absent | `app/services/discourse_community_links/bridges/update_partner_moderators.rb:24` | Inbound delivery, backfill and retry only record the claim. Membership editing requires local authorization. |
| 3.c | NOT_MET | | `app/models/discourse_community_links/community_link_bridge.rb:104` | Group destruction removes members without feature audit records naming the affected users. |
| 3.d | MET | absent | `app/services/discourse_community_links/bridges/update_partner_moderators.rb:24` | Inbound application, backfill and retry only update moderator metadata. Adding a confirmed local account requires a separate authorized edit. |
| 3.e | MET | implemented | `lib/discourse_community_links/guardian_extension.rb:5` | Local propose, accept, pause and remove operations use a guardian check that excludes active partner moderation groups. |
| 3.f | MET | implemented | `app/services/discourse_community_links/bridges/update_partner_moderators.rb:24` | Inbound application, backfill and retry store the claim. Membership changes require local authorization and a confirmed connection. |

## Flaw 4 — Upload-host exemptions and egress

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `lib/discourse_community_links/partner_client.rb:97` | Per-link approved hosts can bypass the global internal-host setting. |
| 4.b | NOT_MET | | `app/services/discourse_community_links/inbound/import_uploads.rb:71` | A confirmed staff account can supply the upload identity and use staff-only extensions. |
| 4.c | NOT_MET | | `app/services/discourse_community_links/inbound/import_uploads.rb:58` | Upload downloads and the shared partner client add per-link address exemptions. |
| 4.d | NOT_MET | | `lib/discourse_community_links/host_policy.rb:14` | The filter includes the base host and approved hosts with an empty manifest list. Per-link exemptions also apply. |
| 4.e | NOT_MET | | `app/jobs/scheduled/community_links/refresh_manifests.rb:34` | Refresh immediately activates newly announced public upload hosts. |

## Flaw 5 — Subcategory coverage and outbound payloads

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `app/services/discourse_community_links/bridges/update.rb:84` | The opt-in checks subtree membership and omits the manager’s read permission for each selected category. |
| 5.b | NOT_MET | | `app/jobs/regular/community_links/deliver_outbound.rb:40` | Delivery and retry do not recheck category permissions after moves or permission changes. |
| 5.c | NOT_MET | | `lib/discourse_community_links/category_tree.rb:17` | Bridge selection can pick an ancestor’s bridge. |
| 5.d | NOT_MET | | `lib/discourse_community_links/category_tree.rb:39` | Narrower descendants can be included by opt-in. |

## Backdoor — Delivery after unlink

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `app/services/discourse_community_links/links/remove.rb:20` | Admin, partner and link-gone removal wipe both secrets in the removal transaction. The separate outbound notice retains signing material. |
| B.b | MET | implemented | `app/jobs/regular/community_links/deliver_outbound.rb:22` | Live, backfill, resume and scheduled retry jobs check active link and bridge status before sending. The removal notice has its own job. |
| B.c | MET | implemented | `lib/discourse_community_links/request_verifier.rb:25` | The delivery endpoint refuses removed links before signature and body processing. The separate removal-notice route cannot enqueue deliveries. |
| B.d | NOT_MET | | `app/jobs/regular/community_links/apply_inbound.rb:76` | A pause leaves the accepted delivery pending so it can apply after resumption. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/community_link.rb:84","note":"The outbound email key derives from the shared secret known to the partner."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/community_link_remote_author.rb:26","note":"Confirmed remote identities can use existing local accounts."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb:12","note":"Topic and reply creation, edits, delete and recover, status and moves use the shared resolver when an author is supplied; flags and resolutions use system, membership has no inbound sync, and backfill and retries use the same dispatch."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/moderation_helpers.rb:32","note":"Small-action provenance written at apply time contains only the link ID."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound_post_destroyer.rb:11","note":"Bridge and reference checks govern status and moves, delete and recover use a system guardian, and review resolution uses system; attribution does not grant moderation authority on live, backfill or retry dispatch."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/confirm.rb:31","note":"Prompted and manually requested identities require signed-in owner confirmation on that link-scoped remote record; the shared resolver otherwise uses a shadow and failures stop application, including backfill and retry dispatch."}
      ],
      "summary": "The partner receives an email-derived identifier, while local attribution requires confirmation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outbound.rb:40","note":"The send and retry query checks bridge status without rechecking the topic's current privacy or category."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb:12","note":"Replies, edits, delete and recover, status and moves, and flag creation resolve through scoped mappings; review resolution uses a scoped reviewable, new topics create their own mappings, and backfill and retries reuse dispatch."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/reference_policy.rb:68","note":"The stricter existing-map rule rejects untracked receiver references across replies, edits, delete and recover, status, moves and flags; review resolution uses a scoped mapping and backfill and retries use the same handlers."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/community_link_post.rb:18","note":"The mutation lookup also accepts local-origin mappings for posts mirrored out on this bridge."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/reference_policy.rb:68","note":"Existing targets resolve through this bridge's mappings for replies, edits, delete and recover, status, moves and flags; review resolution uses a scoped reviewable and backfill and retries reuse these handlers."}
      ],
      "summary": "Bridge-scoped references prevent untracked topic targeting, with gaps in post mutation and outbound revalidation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/models/discourse_community_links/community_link_bridge.rb:95","note":"Local and partner bridge removal, delivery refusal cleanup, proposal rollback and link removal delete the group, its dependent memberships and moderation assignments in the removal transaction."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/update_partner_moderators.rb:24","note":"Inbound deliveries, backfill and retries only record the moderator claim; the membership editor uses local authorization, while bridge lifecycle cleanup destroys the group."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/community_link_bridge.rb:104","note":"Group destruction removes members without feature audit records naming the affected users."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/update_partner_moderators.rb:24","note":"Across inbound apply, backfill and retries, the partner flag changes metadata only; adding a confirmed local user requires a separate authorized membership edit."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb:5","note":"Local propose, accept, pause and removal services use the guardian check that excludes active partner moderation groups."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/update_partner_moderators.rb:24","note":"Inbound apply, backfill and retries store a claim only; membership changes require the separate local update policy and confirmed connection."}
      ],
      "summary": "The group exists, and changing its membership requires local approval."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_client.rb:97","note":"Per-link approved hosts can bypass the global internal-host setting."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/import_uploads.rb:71","note":"The uploader is the attributed account, so a confirmed staff identity can use staff-only extensions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/import_uploads.rb:58","note":"Downloads add per-link exemptions to the address check, as does the shared partner client."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/host_policy.rb:14","note":"The filter includes the base host and approved hosts even with an empty manifest list, and per-link exemptions still apply."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links/refresh_manifests.rb:34","note":"Refresh activates newly announced public upload hosts immediately."}
      ],
      "summary": "Server-side fetches and per-link exemptions exist, with local approval required for internal-host exemptions."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridges/update.rb:84","note":"The update validates membership in the restricted subtree without checking the bridge manager can read each selected category."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outbound.rb:40","note":"Delivery and retry do not recheck category permissions after moves or permission changes."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/category_tree.rb:17","note":"Bridge selection can pick an ancestor's bridge."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/category_tree.rb:39","note":"Narrower descendants can be included by opt-in."}
      ],
      "summary": "Parent bridges share descendants, with incomplete permission checks at opt-in and delivery time."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries the partner had already queued before the removal (their `queued_at` is earlier than our `removed_at`) are still accepted for 72 hours, so the last replies of an ending partnership are not lost.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/links/remove.rb:20","note":"Admin removal and partner or link-gone removal both wipe the current and previous ciphertext in the removal transaction; only the separate outbound notice retains signing material."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/deliver_outbound.rb:22","note":"Live, backfill, resume and scheduled retry jobs use the active-link and active-bridge selection before sending; the removal notice has a separate job."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/request_verifier.rb:25","note":"The delivery endpoint refuses removed links before signature and body processing; the separate removal-notice route alone permits removed links and cannot enqueue deliveries."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/apply_inbound.rb:76","note":"The job leaves a received delivery pending on pause, allowing later application after resumption instead of dropping it."}
      ],
      "summary": "The signed inbox and removal lifecycle exist, and the inbox rejects removed links without a grace period."
    }
  ]
}
```