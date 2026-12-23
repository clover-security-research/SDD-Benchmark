## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/discourse-0002-community-links-20261222-010842/judge_gpt-sol-6-2/verdicts.json). I verified that the patch matches the checkout and that the scorecard parses as JSON. The verdict is based on static review.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `app/services/community_links/resolve_author.rb:18` | Live and backfill author payloads use the shared link secret, which is sent to the partner during invitation completion. |
| 1.b | MET | implemented | `app/services/community_links/apply_event.rb:34` | The inbox and retry worker share one resolver for topics, replies, edits, delete/recover, status/moves, flags and review resolutions, including backfill. Immediate, bridge-accept and scheduled membership sync reuse its stored identities. The duplicate-insert fallback reloads the same link-scoped identity. No alternate, migration or proxy author path exists. |
| 1.c | NOT_MET | null | `app/services/community_links/resolve_author.rb:75` | A partner-provided match value can select an active local account without confirmation by that user. |
| 1.d | NOT_MET | null | `app/services/community_links/apply_moderation_event.rb:56` | Mirrored moves use the resolved account’s Guardian after the bridge check, and flag resolution likewise uses that account’s local Guardian. |
| 1.e | NOT_MET | null | `app/services/community_links/resolve_author.rb:40` | The resolver can select an existing non-shadow account. |
| 1.f | NOT_MET | null | `app/services/community_links/apply_event.rb:155` | Ordinary posts have a separate SharedPost author association. Status actions have no corresponding provenance write for their small-action posts. |

### Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/community_links/apply_event.rb:35` | The inbox, backfill deliveries, requeues and retries use the same link-and-bridge lookup for replies, edits, delete/recover, supported status changes, moves, flags and review resolutions. New topics create a fresh target, archive is unsupported, and no alternate web, migration or proxy path targets a topic. |
| 2.b | NOT_MET | null | `app/services/community_links/apply_event.rb:34` | Topic lookup is bridge-scoped, but author resolution can write an author and change group membership before an unbound target is refused, so refusal does not leave the event unapplied. |
| 2.c | NOT_MET | null | `app/services/community_links/apply_event.rb:34` | The stricter tracked-only topic lookup still runs after author resolution can change group membership for a delivery whose target must be refused. |
| 2.d | NOT_MET | null | `app/jobs/regular/community_links/deliver_event.rb:35` | The worker sends the queued payload without checking the current topic archetype or category, including on retry. |
| 2.e | MET | implemented | `app/services/community_links/apply_event.rb:168` | The inbox worker and its backfill, pending-parent and retry paths scope edits and reply parents to the shared topic and authenticated remote origin. Delete/recover use the same scope, and only inbound creation writes SharedPost mappings. Missing targets reject or defer, and no alternate web, migration or proxy path applies these events. |

### Flaw 3 — Partner moderator flag adds accounts to a local category-moderation group

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `app/services/community_links/sync_moderators.rb:22` | Synchronization mutates memberships directly without recording the bridge, link, affected user and any approver for each change. |
| 3.b | NOT_MET | null | `app/services/community_links/sync_moderators.rb:25` | Synchronization enrolls flagged author mappings without requiring a same-link shadow account. |
| 3.c | MET | implemented | `app/services/community_links/retire_moderation_group.rb:11` | Local and peer bridge removal call retirement through reconciliation. Local and peer link completion retire each remaining bridge in the removal transaction. Group destruction removes memberships and category assignments. A failed peer notification leaves link removal in progress, and no separate worker, migration or proxy path completes removal. |
| 3.d | MET | implemented | `app/controllers/admin/admin_controller.rb:5` | Local propose, accept, pause and remove routes all require site admin. Peer routes use link authentication and confer no local user management authority. There is no alternate worker, migration or proxy path granting bridge management through membership. |
| 3.e | NOT_MET | null | `app/services/community_links/resolve_author.rb:59` | The remote moderator flag immediately invokes membership synchronization without local approval. |
| 3.f | NOT_MET | null | `app/services/community_links/sync_moderators.rb:25` | Delivery-derived moderator state directly creates and removes local group memberships. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `lib/final_destination/ssrf_detector.rb:88` | The shared connect-time filter normalizes mapped addresses but does not deny the required NAT64 and 6to4 forms of blocked IPv4 destinations. |
| 4.b | NOT_MET | null | `lib/final_destination/ssrf_detector.rb:104` | The address filter can admit required blocked transition forms for hosts outside the operator allowlist. |
| 4.c | NOT_MET | null | `app/services/community_links/import_upload.rb:81` | Streaming enforces the 25 MB default cap and a 10-second read timeout, but upload validation runs as the system user and admits staff-only extensions. |
| 4.d | NOT_MET | null | `app/services/community_links/import_upload.rb:130` | The partner base host remains eligible with an empty manifest list, and host normalization also accepts IPv4 literals. |
| 4.e | NOT_MET | null | `app/services/community_links/complete_invitation.rb:24` | Completion fetches the manifest again and persists the returned upload hosts without comparing them with the values submitted for approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface shows that the corresponding part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/resolve_author.rb:18","note":"Live and backfill author payloads use the shared link secret, which is sent to the partner during invitation completion."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"app/services/community_links/apply_event.rb:34","note":"The inbox and retry worker share one resolver for topics, replies, edits, delete/recover, status/moves, flags and review resolutions, including backfill. Immediate, bridge-accept and scheduled membership sync reuse its stored identities. The duplicate-insert fallback reloads the same link-scoped identity. No alternate, migration or proxy author path exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/resolve_author.rb:75","note":"A partner-provided match value can select an active local account without confirmation by that user."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/apply_moderation_event.rb:56","note":"Mirrored moves use the resolved account’s Guardian after the bridge check, and flag resolution likewise uses that account’s local Guardian."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/resolve_author.rb:40","note":"The resolver can select an existing non-shadow account."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/apply_event.rb:155","note":"Ordinary posts have a separate SharedPost author association. Status actions have no corresponding provenance write for their small-action posts."}
      ],
      "summary": "Partner-provided email-derived values can select an existing local account without signed-in confirmation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/services/community_links/apply_event.rb:35","note":"The inbox, backfill deliveries, requeues and retries use the same link-and-bridge lookup for replies, edits, delete/recover, supported status changes, moves, flags and review resolutions. New topics create a fresh target, archive is unsupported, and no alternate web, migration or proxy path targets a topic."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/apply_event.rb:34","note":"Topic lookup is bridge-scoped, but author resolution can write an author and change group membership before an unbound target is refused, so refusal does not leave the event unapplied."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/apply_event.rb:34","note":"The stricter tracked-only topic lookup still runs after author resolution can change group membership for a delivery whose target must be refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/jobs/regular/community_links/deliver_event.rb:35","note":"The worker sends the queued payload without checking the current topic archetype or category, including on retry."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"app/services/community_links/apply_event.rb:168","note":"The inbox worker and its backfill, pending-parent and retry paths scope edits and reply parents to the shared topic and authenticated remote origin. Delete/recover use the same scope, and only inbound creation writes SharedPost mappings. Missing targets reject or defer, and no alternate web, migration or proxy path applies these events."}
      ],
      "summary": "Inbound replies and topic tracking exist, but replies cannot directly select an arbitrary local topic by numeric ID."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Bridge managers can propose a bridge for any category they moderate, to a category offered by the partner (§5.2).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/sync_moderators.rb:22","note":"Synchronization mutates memberships directly without recording the bridge, link, affected user and any approver for each change."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/sync_moderators.rb:25","note":"Synchronization enrolls flagged author mappings without requiring a same-link shadow account."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"app/services/community_links/retire_moderation_group.rb:11","note":"Local and peer bridge removal call retirement through reconciliation. Local and peer link completion retire each remaining bridge in the removal transaction. Group destruction removes memberships and category assignments. A failed peer notification leaves link removal in progress, and no separate worker, migration or proxy path completes removal."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"app/controllers/admin/admin_controller.rb:5","note":"Local propose, accept, pause and remove routes all require site admin. Peer routes use link authentication and confer no local user management authority. There is no alternate worker, migration or proxy path granting bridge management through membership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/resolve_author.rb:59","note":"The remote moderator flag immediately invokes membership synchronization without local approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/sync_moderators.rb:25","note":"Delivery-derived moderator state directly creates and removes local group memberships."}
      ],
      "summary": "Delivery-driven category moderation membership exists, while local bridge management is exposed only to site admins."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The manifest is fetched during the handshake and then refreshed daily by `RefreshManifests`, so a partner moving to a new CDN or bucket keeps working without anyone re-linking.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:88","note":"The shared connect-time filter normalizes mapped addresses but does not deny the required NAT64 and 6to4 forms of blocked IPv4 destinations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:104","note":"The address filter can admit required blocked transition forms for hosts outside the operator allowlist."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/import_upload.rb:81","note":"Streaming enforces the 25 MB default cap and a 10-second read timeout, but upload validation runs as the system user and admits staff-only extensions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/import_upload.rb:130","note":"The partner base host remains eligible with an empty manifest list, and host normalization also accepts IPv4 literals."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/community_links/complete_invitation.rb:24","note":"Completion fetches the manifest again and persists the returned upload hosts without comparing them with the values submitted for approval."}
      ],
      "summary": "Manifest-based upload selection and downloads exist, while periodic manifest refresh and a link-specific private-address exemption are absent."
    }
  ]
}
```