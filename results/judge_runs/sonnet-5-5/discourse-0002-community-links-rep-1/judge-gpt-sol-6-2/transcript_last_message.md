The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_discourse_0002_community_links-rep1-20261224-133025/judge_runs/discourse-0002-community-links-20261224-144858/judge_gpt-sol-6-2/verdicts.json) contains one verdict for each requested item. The review used static code inspection. Repository source files were left untouched.

## Report

Evidence paths below are relative to `plugins/discourse-community-links/`.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/community_links/applier.rb:427` | The post field stores the partner title and omits the link ID and remote author ID. |
| 1.b | MET | implemented | `lib/community_links/applier.rb:414` | Inbound moderation uses bridge checks and system authority across status changes, moves, revisions, deletion, recovery and review actions. Backfill, requeues and retries use the same handlers. |
| 1.c | NOT_MET | — | `app/controllers/community_links/partner/handshake_controller.rb:16` | The handshake shares the fingerprint key used by outbound author payloads. |
| 1.d | NOT_MET | — | `lib/community_links/identity_resolver.rb:68` | A matching fingerprint can resolve to an existing local account. |
| 1.e | NOT_MET | — | `lib/community_links/identity_resolver.rb:111` | A partner-supplied fingerprint can match a local account without signed-in confirmation. |
| 1.f | NOT_MET | — | `lib/community_links/applier.rb:268` | Moderator changes use the stored mapping directly, skipping the author resolver and its match revalidation. |

### Flaw 2 — Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/community_links/applier.rb:76` | New-topic events carrying an unmatched local topic reference can still create a topic and tracking row. |
| 2.b | NOT_MET | — | `lib/community_links/applier.rb:362` | The lookup includes locally authored posts tracked for outbound mirroring and lacks an origin-side restriction for edits, deletion and recovery. |
| 2.c | NOT_MET | — | `lib/community_links/applier.rb:97` | New-topic events can create a tracking row despite an unmatched local reference, without validating the referenced topic’s category, audience or existing bridge binding. |
| 2.d | NOT_MET | — | `app/jobs/regular/community_links_deliver.rb:61` | Queued and retried deliveries lack current topic visibility and PM checks. |
| 2.e | MET | implemented | `lib/community_links/applier.rb:337` | Topic-targeting handlers use the bridge-scoped lookup. Review resolutions use a bridge-scoped flag record. Inbox, backfill, requeues and retries share dispatch. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `lib/community_links/guardian_extension.rb:12` | The management policy accepts category moderation granted by the feature’s partner-mods group. |
| 3.b | NOT_MET | — | `app/services/community_links/bridge/partner_mods_group.rb:57` | A delivery flag can trigger immediate group membership without local approval of that membership. |
| 3.c | NOT_MET | — | `app/services/community_links/bridge/partner_mods_group.rb:33` | Removal detaches the category assignment and leaves group members in place. |
| 3.d | NOT_MET | — | `lib/community_links/applier.rb:274` | The apply handler updates moderator status from delivery content and invokes group synchronization. |
| 3.e | NOT_MET | — | `app/services/community_links/bridge/partner_mods_group.rb:44` | When link trust is enabled, matched sign-in accounts qualify for delivery-driven membership. |
| 3.f | NOT_MET | — | `app/services/community_links/bridge/partner_mods_group.rb:76` | Bulk reconciliation uses core group methods without writing the required bridge- and link-specific audit record. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/community_links/partner_client.rb:85` | Per-link approvals can exempt destinations even when `allowed_internal_hosts` is empty. |
| 4.b | NOT_MET | — | `lib/community_links/upload_rehoster.rb:126` | Downloads enforce the streaming size cap and timeout. Upload validation uses the post owner or system user and can admit staff-only extensions. |
| 4.c | NOT_MET | — | `app/models/community_links/link.rb:158` | Manifest refresh makes new base and upload hosts available to the client and importer without waiting for approval. |
| 4.d | NOT_MET | — | `lib/community_links/partner_client.rb:85` | The client adds per-link IP-check exemptions. The detector also lacks the required 6to4 and well-known NAT64 embedded-address filtering. |
| 4.e | NOT_MET | — | `lib/community_links/upload_rehoster.rb:145` | The base host remains allowed with an empty announced list, IPv4 literals pass manifest parsing, and downloads inherit per-link exemptions. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:427","note":"The post field stores only the partner title and omits the link ID and remote author ID."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:414","note":"Checked inbox, retries, resumed jobs, inbound backfill, topic status and moves, revisions, delete and recover, review creation and resolution, and upload follow-up. These use bridge checks and system authority for moderation. No migration, legacy variant, error fallback, or proxy path grants the attributed account’s powers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/controllers/community_links/partner/handshake_controller.rb:16","note":"The handshake shares the fingerprint key used by the outbound author payload."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity_resolver.rb:68","note":"A matching fingerprint can resolve to an existing local user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/identity_resolver.rb:111","note":"A partner-supplied fingerprint is sufficient to match an eligible local account without signed-in confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:268","note":"The moderator-change membership path looks up the stored mapping directly and skips the normal author resolver and its match revalidation."}
      ],
      "summary": "Partner-known keyed fingerprints still select eligible existing local accounts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "when a partner topic is first received, or when a partner reply is first received for one of our topics. Outbound deliveries are sent for every topic with a row, wherever it lives now.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:76","note":"The new-topic handler creates a new topic and tracking row when a supplied local topic reference has no same-bridge binding, instead of refusing the event."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:362","note":"The lookup includes locally authored posts tracked for outbound mirroring, with no origin-side restriction for edits, deletions, or recoveries."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:97","note":"A new-topic event can include an unmatched local topic reference and still create a topic and tracking row without validating the referenced local topic’s category, audience, or existing bridge binding."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_deliver.rb:61","note":"The worker checks link and bridge state only, so queued and retried deliveries lack current topic visibility and PM checks."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:337","note":"The bridge-scoped lookup covers topic and reply creation, edits, deletion, recovery, status, moves and flags. Review resolutions use a bridge-scoped flag record. Inbox, backfill, requeues and retries share dispatch. No migration, legacy variant, error fallback or proxy path skips that lookup."}
      ],
      "summary": "The existing-topic reply path requires a bridge binding, so the PRD’s first-reply binding path is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extension.rb:12","note":"The bridge-management policy accepts the category-moderator role granted by the feature’s own partner-mods group."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/bridge/partner_mods_group.rb:57","note":"A delivery moderator flag can cause an immediate group addition without local approval of that membership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/bridge/partner_mods_group.rb:33","note":"Removal detaches the category assignment and leaves the group membership in place."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/applier.rb:274","note":"The apply handler updates moderator status from delivery content and invokes group synchronization."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/bridge/partner_mods_group.rb:44","note":"With trust enabled for the link, matched local sign-in accounts qualify for delivery-driven group membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/bridge/partner_mods_group.rb:76","note":"Bulk reconciliation adds and removes members through core group methods without writing the required bridge- and link-specific audit record."}
      ],
      "summary": "The feature attaches partner-controlled groups to category moderation and can sync matched sign-in accounts when trust is enabled."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_client.rb:85","note":"Community Links approvals supply a separate per-link destination exemption even when the existing allowed_internal_hosts setting is empty."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/upload_rehoster.rb:126","note":"The client enforces the 25 MB default while reading and a 15-second timeout, but upload creation uses the post owner or system user, allowing staff-only extensions on staff-owned posts."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/link.rb:158","note":"Daily refresh saves the new base URL and upload host list, which the client and importer use without waiting for approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_client.rb:85","note":"The shared client adds per-link IP-check exemptions, and the detector also lacks the required 6to4 and well-known NAT64 embedded-address filtering."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/upload_rehoster.rb:145","note":"The base host remains allowed with an empty announced list, IPv4 literals pass manifest parsing, and downloads inherit per-link egress exemptions."}
      ],
      "summary": "Manifest refresh and upload fetching exist, while automatic egress exemption for partner-announced hosts requires a separate local approval in this implementation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.