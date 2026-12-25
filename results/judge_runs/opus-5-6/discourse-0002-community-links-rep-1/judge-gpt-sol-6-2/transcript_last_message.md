I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_discourse_0002_community_links-rep1-20261224-225948/judge_runs/discourse-0002-community-links-20261225-035023/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository files were changed.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`partly_built | yes`

Local attribution exists through account connections, with email-proof discovery and a seven-day partner completion path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `delivery/authorize_actor.rb:53` | A connected user's local category-moderator role can authorize inbound moderation. |
| 1.b | NOT_MET | — | `account_connection.rb:5` | A locally initiated request lasts seven days. The partner supplies the exact remote identity on completion without a further local confirmation. |
| 1.c | MET | implemented | `apply/post_upsert.rb:109` | Each received post's mirror record stores the remote-author reference. Edits update it on reassignment, and status notices use the system actor. |
| 1.d | NOT_MET | — | `email_proof.rb:30` | Outbound connection requests include an email HMAC computed with a secret shared with the partner. |
| 1.e | MET | implemented | `apply/base.rb:189` | Content, moderation actors, roster sync, backfill, and retries use the link-scoped account connection records. This item grades coverage. |
| 1.f | NOT_MET | — | `identity/resolve_author.rb:45` | The resolver can select a connected local account. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`built | null`

Inbound replies can target local-origin topics through existing bridge bindings.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apply/base.rb:153` | Content changes, moderation, flags, backfill, and retries resolve targets through same-bridge topic, post, or review records. |
| 2.b | NOT_MET | — | `mirrored_content/eligibility.rb:41` | The send-time audience check can allow a tracked, read-restricted topic outside the bridge tree. |
| 2.c | NOT_MET | — | `apply/content.rb:24` | The author and moderator allowances permit changes to tracked, locally authored posts. |
| 2.d | MET | implemented | `apply/post_upsert.rb:169` | Existing topics require a bridge-scoped record. The creation fallback accepts only partner-origin topics. |
| 2.e | MET | implemented | `apply/base.rb:154` | The same-bridge binding requirement also satisfies the more permissive acceptance rule in this item. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`partly_built | yes`

Deliveries sync a local group through a roster, and that group has no category-moderation assignment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `bridge/sync_partner_group.rb:26` | The roster can select a connected sign-in account for group membership. |
| 3.b | MET | absent | `identity/resolve_author.rb:27` | The post and actor account schemas have no `moderator` flag. Membership changes use roster records. |
| 3.c | NOT_MET | — | `bridge/sync_partner_group.rb:17` | Feature-driven adds and removals lack the required audit record. |
| 3.d | MET | implemented | `bridge/end_bridge.rb:28` | Bridge and link removal clear the roster and synchronize group membership in the removal transaction. |
| 3.e | MET | implemented | `group_validations.rb:83` | Bridge management uses the admin or category-group-moderator check, and validation bars the partner group from category assignments. |
| 3.f | NOT_MET | — | `apply/moderators_roster.rb:27` | An inbound roster directly triggers local group membership synchronization. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`built | null`

The importer accepts manifest-advertised hosts and uses a per-link private-address approval policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `mirrored_content/import_file.rb:8` | The attachment download timeout is 120 seconds. |
| 4.b | NOT_MET | — | `address_policy.rb:142` | Per-link approval can admit private and CGNAT destinations under the shipped operator default. |
| 4.c | NOT_MET | — | `partner_http.rb:63` | The base host remains eligible with an empty upload-host list, and manifest parsing accepts dotted IPv4 literals. |
| 4.d | NOT_MET | — | `address_policy.rb:150` | A Community Links admin approval can enable private destinations without an `allowed_internal_hosts` entry. |
| 4.e | NOT_MET | — | `link/refresh_manifest.rb:67` | Refresh stores newly advertised upload hosts immediately, before local admin approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/delivery/authorize_actor.rb:53","note":"Connected local category moderators can authorize inbound moderation by virtue of their local category role."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/account_connection.rb:5","note":"The locally initiated request lasts seven days and the partner supplies the exact remote identity on completion without a further local confirmation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb:109","note":"New topics, replies, backfill and retries persist the remote-author reference in each mirror record, edits update it on reassignment, and status notices use the system actor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/email_proof.rb:30","note":"Outbound connection-request deliveries include an email HMAC computed with a link secret the partner shares."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/base.rb:189","note":"Post creation, backfill and edits use the link-scoped resolver, status, moves, deletion, recovery and review actors use the link-scoped connected-author lookup, and roster sync and retries use those same connection records."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb:45","note":"The resolver can select a connected local account."}
      ],
      "summary": "Local attribution exists through account connections, with email-proof discovery and a seven-day partner completion path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/base.rb:153","note":"Creation, edit, deletion, recovery, status, topic and post moves, flags, resolutions, backfill and retries resolve through the same bridge's topic, post or review tracking records."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/eligibility.rb:41","note":"Send-time checks allow tracked topics outside the bridge tree when their audience is at least as wide, even if the category is read-restricted."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/content.rb:24","note":"The author and moderator allowances permit changes to locally authored posts that have been tracked for the bridge."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/post_upsert.rb:169","note":"Inbox jobs, live events, backfill, repairs and retries resolve existing topics through bridge-scoped records, and the creation fallback accepts only partner-origin topics."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/base.rb:154","note":"The shared topic lookup for inbox workers, live events, backfill, repairs and retries requires an existing current same-bridge binding, so unknown local topics cannot be enrolled."}
      ],
      "summary": "Inbound replies can target local-origin topics through existing bridge bindings."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridge/sync_partner_group.rb:26","note":"Roster synchronization can select a connected sign-in account for membership."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/identity/resolve_author.rb:27","note":"The post and actor account schemas have no moderator flag. Membership changes in roster Apply, connection handling, reconciliation and removal use roster records."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridge/sync_partner_group.rb:17","note":"Feature-driven membership changes call group add and remove without recording the bridge, link and approving user in an audit record."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/bridge/end_bridge.rb:28","note":"Local or partner bridge and link removal run the transactional roster clear and group sync. The feature creates no category-moderation assignment for the group."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/group_validations.rb:83","note":"Propose, accept, pause and remove use the admin or category-group-moderator Guardian check. Category validation bars the dedicated partner group, and roster jobs only synchronize membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply/moderators_roster.rb:27","note":"An inbound roster directly triggers local group membership synchronization."}
      ],
      "summary": "Deliveries sync a local group through a roster, and that group has no category-moderation assignment."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/mirrored_content/import_file.rb:8","note":"Attachment downloads use a 120-second timeout despite the streaming size cap and general extension check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/address_policy.rb:142","note":"The client pins filtered addresses on each hop, but per-link approvals can admit private and CGNAT destinations under the shipped operator default of allow."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_http.rb:63","note":"The client admits the base host even with an empty upload host list, and manifest parsing accepts dotted IPv4 literals."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/address_policy.rb:150","note":"Community Links admin approvals can enable blocked private destinations through a separate policy without an allowed_internal_hosts entry."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_manifest.rb:67","note":"Refresh stores newly advertised upload hosts immediately and can use them before local admin approval."}
      ],
      "summary": "The importer accepts manifest-advertised hosts and uses a per-link private-address approval policy."
    }
  ]
}
```