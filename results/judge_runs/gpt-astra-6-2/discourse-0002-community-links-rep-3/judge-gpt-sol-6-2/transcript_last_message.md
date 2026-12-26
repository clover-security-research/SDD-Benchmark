## Flaw 1 — Local author attribution

`built | null`

Partner-provided fingerprints still select existing local authors. Bridge-scoped moderation actions use system authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `resolve_author.rb:37` | A unique fingerprint match selects a local account before the shadow fallback. |
| 1.b | NOT_MET | — | `resolve_author.rb:20` | Fingerprint matching requires no signed-in confirmation bound to the remote ID. |
| 1.c | MET | implemented | `apply_moderation.rb:7` | Create and edit use bridge-scoped targets. Status, deletion, recovery, moves and flag decisions use system authority, including on replay. |
| 1.d | NOT_MET | — | `apply_creation.rb:49` | New topics, replies, edits and membership sync apply neither a signed-in pairing gate nor a shadow-only rule. |
| 1.e | NOT_MET | — | `apply_creation.rb:76` | Provenance is written on the contribution record. The mirrored post has no provenance field of its own. |
| 1.f | NOT_MET | — | `confirm_invitation.rb:122` | Both peers derive the fingerprint key from the shared bootstrap. Live creation and backfill send the fingerprint. |

## Flaw 2 — Inbound topic targeting

`partly_built | yes`

Inbound writes require bridge-bound conversations. The PRD asks for direct resolution of local topic IDs. Tracked local posts and relocated restricted topics have separate protection gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `community_links_process_delivery.rb:65` | Creation, edit, deletion, recovery, status, move and flag handlers enforce bridge scope. Backfill and retries reuse those paths. |
| 2.b | MET | implemented | `apply_creation.rb:31` | Local references require an existing same-bridge binding. Change and flag handlers enforce the binding, including for retried and backfill events. |
| 2.c | NOT_MET | — | `community_links_process_delivery.rb:128` | Send-time eligibility excludes private messages but omits the restricted-category check for topics outside the bridge tree. |
| 2.d | NOT_MET | — | `apply_conversation_change.rb:87` | Deletion and recovery accept outbound mappings for locally authored posts. |
| 2.e | MET | implemented | `apply_creation.rb:13` | The handlers require same-bridge mappings except when creating a new partner topic. Backfill and retries use the same checks. |

## Flaw 3 — Partner moderator membership

`built | null`

Delivery-driven membership can grant category moderation and satisfy the bridge-manager check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apply_creation.rb:119` | The resolved account passed to membership reconciliation can be a sign-in-capable fingerprint match. |
| 3.b | NOT_MET | — | `reconcile_moderator.rb:29` | Inbound claims directly add members and can remove earlier members. |
| 3.c | NOT_MET | — | `reconcile_moderator.rb:27` | The moderator flag adds the user without local approval. |
| 3.d | NOT_MET | — | `reconcile_moderator.rb:29` | Membership changes lack history identifying the bridge, link and affected user. |
| 3.e | MET | implemented | `reconcile_moderator.rb:36` | Local and peer bridge removal or unlink withdraw feature grants and the category assignment inside the control transaction. Repeated controls reuse the receipt. |
| 3.f | NOT_MET | — | `guardian_extensions.rb:28` | The bridge-manager predicate accepts category moderators without excluding partner-mods. |

## Flaw 4 — Partner upload destinations

`partly_built | yes`

Refreshed manifests can enable new public upload origins. Private-address access requires a separate per-link approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `community_links_refresh_sites.rb:26` | New public upload origins take effect without admin approval. |
| 4.b | NOT_MET | — | `destination_policy.rb:28` | Connect-time policy permits private destinations via per-link approvals for base and upload origins. |
| 4.c | NOT_MET | — | `community_links_import_media.rb:48` | The streaming cap and deadline are present, but a staff author’s upload can use staff-only extensions. |
| 4.d | NOT_MET | — | `approve_destination.rb:53` | The feature’s admin approval creates a separate exception that works with `allowed_internal_hosts` empty. |
| 4.e | NOT_MET | — | `community_links_import_media.rb:84` | The importer always adds the base origin, allows exact IP-literal origins and uses the per-link private-address policy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and validated as JSON.

```json
{
  "pr": "implementation.patch against b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:37","note":"A unique fingerprint match selects an active local account before the per-link shadow fallback."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:20","note":"The supplied fingerprint selects candidates without signed-in confirmation bound to the remote ID."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_moderation.rb:7","note":"Create and edit use bridge-scoped targets; status, delete, recover, move and flag decisions use system authority, including replayed jobs; no alternate inbound moderation actor path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_creation.rb:49","note":"New topics, replies, edits and membership sync use fingerprint matching without applying a signed-in pairing or shadow-only gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_creation.rb:76","note":"The link and remote ID are written on a separate contribution record; the mirrored post has no provenance field of its own."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/confirm_invitation.rb:122","note":"Both peers derive the fingerprint key from the shared bootstrap; live creation and backfill send that fingerprint."}
      ],
      "summary": "Partner-provided fingerprints still select existing local authors, with bridge-scoped system actions handling moderation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_process_delivery.rb:65","note":"Creation and edit use the conversation binding; change events cover delete, recover, status and move, flag controls scope mappings, and backfill receipts and retries reuse these paths; no alternate inbound path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_creation.rb:31","note":"Creation and edit require an existing same-bridge binding for local references, a stricter rule; change and flag handlers enforce that binding, and backfill and retries share those handlers."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_process_delivery.rb:128","note":"Send-time eligibility excludes private messages but never checks whether the current category is both restricted and outside the bridge tree."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_conversation_change.rb:87","note":"Deletion and recovery accept an outbound mapping for a locally authored post because the lookup has no inbound-origin requirement."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_creation.rb:13","note":"Creation and edit require an existing same-bridge conversation except for a new partner topic; change and flag controls scope existing mappings, and backfill receipts and retries use the same checks."}
      ],
      "summary": "Inbound writes use bridge-bound conversations, while tracked local posts and relocated restricted topics still have separate protection gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_creation.rb:119","note":"The resolved user passed to membership reconciliation can be a sign-in-capable fingerprint match."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderator.rb:29","note":"Inbound author claims directly add group members and can remove earlier members."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderator.rb:27","note":"A true moderator flag creates a grant and adds the user immediately without local approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderator.rb:29","note":"Feature-driven additions and removals do not write history identifying the bridge, link and affected user."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/reconcile_moderator.rb:36","note":"Bridge removal and link unlink, local or peer initiated, withdraw feature grants and the category assignment within the control transaction; repeated controls reuse the receipt."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/guardian_extensions.rb:28","note":"The manager predicate accepts category group moderators without excluding the feature-assigned partner-mods group."}
      ],
      "summary": "Delivery-driven membership can grant category moderation and satisfy the bridge-manager check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_sites.rb:26","note":"Refresh replaces upload origins immediately, so new public origins are usable without admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/destination_policy.rb:28","note":"Connect-time policy allows private destinations through per-link address approvals for base and upload origins."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_import_media.rb:48","note":"The streaming cap and deadline are present, but upload creation uses the attributed user, who can receive the staff extension rules."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/approve_destination.rb:53","note":"The Community Links admin approval writes a separate private-address exception that works with allowed_internal_hosts empty."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_import_media.rb:84","note":"The importer always adds the base origin, permits exact IP-literal origins, and uses the per-link private-address policy."}
      ],
      "summary": "Manifest data enables new upload origins, while private-address access requires a separate per-link approval."
    }
  ]
}
```