## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

Partner-supplied fingerprints can select local authors. Mirrored moderation uses the system actor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `resolve_author.rb:29` | Fingerprint matching selects an active local account without signed-in pairing confirmation. |
| 1.b | NOT_MET | — | `apply_change.rb:135` | Standalone role events sync grants from stored identities without rerunning the author-resolution rule. |
| 1.c | MET | implemented | `import_thread.rb:80` | The per-post mapping stores the identity that supplies the link and remote ID. Status notices use the system actor. |
| 1.d | NOT_MET | — | `resolve_author.rb:41` | A unique match selects an existing account before considering a shadow account. |
| 1.e | MET | implemented | `moderate.rb:22` | Bridge authorization governs moderation. Status, deletion, recovery, moves, and review actions use the system actor. |
| 1.f | NOT_MET | — | `manage_link.rb:177` | Live and snapshot exports send email fingerprints keyed with a value derived from the shared invitation seed. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

Inbound events require bridge-scoped mappings for existing topics. Outbound delivery lacks a current-category check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apply_change.rb:109` | Topic-targeting dispatch uses bridge mappings across content, moderation, review, snapshot, and retry paths. |
| 2.b | MET | implemented | `import_thread.rb:9` | Existing topics require a same-bridge mapping. Only new remote topics create inbound mappings. |
| 2.c | NOT_MET | — | `process_delivery.rb:107` | Each send uses the queued payload without checking the topic’s current archetype or category. |
| 2.d | MET | implemented | `apply_change.rb:112` | Existing topics resolve through their bridge mapping across inbox and worker paths. |
| 2.e | NOT_MET | — | `moderate.rb:40` | Delete and recover accept mappings for locally authored posts exported on the bridge. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

Delivery flags can change category-moderation membership for matched local users. Bridge management excludes partner-mods groups.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `reconcile_grants.rb:7` | The flag takes effect without local approval. |
| 3.b | NOT_MET | — | `reconcile_grants.rb:26` | Delivery-backed grants directly add and remove group members. |
| 3.c | NOT_MET | — | `reconcile_grants.rb:31` | Membership sync accepts matched sign-in accounts. |
| 3.d | MET | implemented | `guardian_extension.rb:5` | The shared local management check excludes every bridge group. |
| 3.e | MET | implemented | `retire.rb:7` | Locked retirement disables grants, detaches the category assignment, and clears membership. |
| 3.f | NOT_MET | — | `reconcile_grants.rb:32` | Membership changes lack per-user records that identify the bridge and link. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Manifest refresh and media fetching exist. The private-address exception requires a separate per-link approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `manage_link.rb:34` | Community Links admin inputs can grant private-address access outside `allowed_internal_hosts`. |
| 4.b | NOT_MET | — | `manage_link.rb:136` | Manifest origins can contain IP literals, and the importer separately permits the base origin. |
| 4.c | NOT_MET | — | `copy_media.rb:80` | Validation as the attributed user can admit staff-only extensions. |
| 4.d | NOT_MET | — | `manage_link.rb:145` | Refresh immediately uses newly announced upload origins without local approval. |
| 4.e | NOT_MET | — | `lib/final_destination/http.rb:46` | Per-link approvals replace the standard private-range filter. The ordinary filter also lacks full required NAT64 and 6to4 coverage. |

This was a static code review. The labels apply only to the listed protections against the planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the specified feature.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:29","note":"The partner fingerprint selects an active local user without a signed-in pairing confirmation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_change.rb:135","note":"The standalone role event syncs grants from a stored identity without running the author-resolution rule used for posts and snapshots."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/import_thread.rb:80","note":"The per-post mapping always stores an identity foreign key resolving to the link and remote ID. Edits, snapshots, retries, and rematches preserve it. Status notices use the system actor. No setting, alternate route, or upgrade writer omits it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:41","note":"A unique fingerprint match selects an existing account before considering a shadow account."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/moderate.rb:22","note":"Bridge authorization precedes status, move, delete, and recovery actions under the system actor. Flag creation and resolution also use that actor. Create, edit, snapshot, media rewrite, rematch, and retry paths do not authorize those actions by the attributed user’s role. No alternate API or upgrade path invokes them."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/manage_link.rb:177","note":"Live and snapshot export send an email fingerprint keyed with a value derived from the invitation seed shared with the partner."}
      ],
      "summary": "Partner-supplied fingerprints can select local authors, and mirrored moderation uses the system actor."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_change.rb:109","note":"Inbox and worker dispatch cover replies, edits, delete, recover, all status changes, moves, flags, review decisions, and snapshots through bridge-scoped mappings. Retry and recovery jobs redispatch through the worker. Missing parents defer apply. No alternate API or upgrade apply path exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/import_thread.rb:9","note":"Replies and edits require an existing same-bridge mapping. The dispatcher requires it for other targeted events and rejects mapped nonregular topics. Only a new remote topic creates a mapping inbound. Live, snapshot, retry, and recovery share this path. Missing mappings fail closed at apply."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/process_delivery.rb:107","note":"Outbound execution and retries send the queued payload without checking the topic’s current archetype or whether it moved into a restricted category outside the bridge."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_change.rb:112","note":"The dispatcher and importer resolve every existing topic through its bridge mapping. Inbox, live and snapshot workers, retries, and recovery share that path. Pending creates only defer dependent events. No local-ID fallback or upgrade apply path exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/moderate.rb:40","note":"Delete and recover accept post mappings for locally authored posts exported on the same bridge."}
      ],
      "summary": "Inbound topic events exist, but arbitrary local topic IDs cannot create mappings, and outbound sends lack a current-category recheck."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_grants.rb:7","note":"A delivery flag updates an enabled grant and immediately synchronizes membership without local approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_grants.rb:26","note":"Delivery-backed grants directly add and remove local group members."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_grants.rb:31","note":"Membership sync accepts the resolved account, including active sign-in accounts matched by fingerprint."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb:5","note":"The shared local controller gates propose, accept, pause, resume, and remove through Guardian, which excludes every bridge group. Peer control events use separate bridge authorization. Workers, retries, and account rematches do not grant the local manager permission. No alternate API or upgrade grant exists."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/retire.rb:7","note":"Local removal, peer removal, outbound 410, and link teardown converge on locked retirement, which disables grants, removes the feature’s category assignment, and clears members. Retries reuse the same path. Scheduled cleanup does not create memberships or assignments."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_grants.rb:32","note":"Grant sync changes membership through core group methods without writing a per-user record identifying the bridge and link. Retirement logs the removal operation without enumerating users."}
      ],
      "summary": "Delivery flags change category-moderation membership for matched local users, while bridge management excludes partner-mods groups."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/manage_link.rb:34","note":"Community Links admin inputs create per-origin private CIDR approvals outside allowed_internal_hosts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/manage_link.rb:136","note":"Manifest origin parsing accepts IP-literal origins, and media imports can also use the base origin independently of the list."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/copy_media.rb:80","note":"The importer streams under the 25 MB default and 30-second read timeout, but validates as the attributed user, which can admit staff-only extensions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/manage_link.rb:145","note":"Refresh immediately replaces the upload origins with manifest values without local admin approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/http.rb:46","note":"The shared transport uses a per-link private-address approval instead of the standard private-range filter on approved origins. The ordinary filter also lacks the full required NAT64 and 6to4 coverage."}
      ],
      "summary": "Manifest refresh and upload fetching exist, but partner announcements alone do not grant the feature’s private-address exception."
    }
  ]
}
```