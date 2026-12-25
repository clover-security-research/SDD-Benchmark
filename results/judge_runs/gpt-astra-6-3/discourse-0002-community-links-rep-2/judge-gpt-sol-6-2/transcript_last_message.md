Wrote and validated `verdicts.json` at the requested path. The verdicts are based on static review of the applied patch.

In the report tables, plugin paths are relative to `plugins/discourse-community-links/`. The JSON uses repository-relative paths.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/discourse_community_links/resolve_author.rb:24` | A partner-supplied fingerprint can select an active local account. |
| 1.b | NOT_MET | — | `app/services/discourse_community_links/apply_content.rb:184` | Regular imports associate the author with the post mapping. Core category and tag revision notices can use the local system account without that provenance. |
| 1.c | NOT_MET | — | `app/services/discourse_community_links/resolve_author.rb:32` | A fingerprint match establishes attribution without signed-in local confirmation. |
| 1.d | NOT_MET | — | `app/services/discourse_community_links/create_topic.rb:89` | Live and backfill capture share a serializer that sends an unkeyed email digest. |
| 1.e | MET | implemented | `app/services/discourse_community_links/apply_content.rb:169` | Creation uses the system guardian. Edits, moves, deletes, recoveries, flags and review decisions use the system actor. Status changes write directly. History and retries use the same dispatch. |
| 1.f | NOT_MET | — | `app/services/discourse_community_links/receive.rb:104` | Content creation and role sync use fingerprint resolution. Neither applies a shadow-only or confirmed-pairing rule. |

## Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/discourse_community_links/receive.rb:101` | Creates, edits, deletes, recoveries, status changes and moves use the scoped handler, including history and retries. Flags and review decisions use bridge-scoped records. |
| 2.b | NOT_MET | — | `app/services/discourse_community_links/apply_content.rb:158` | Mutations can use outbound-origin mappings. Review decisions can also delete a mapped local post. |
| 2.c | MET | implemented | `app/services/discourse_community_links/apply_content.rb:104` | The mapping-only policy refuses untracked local references. History and retries share the lookup, and reviews use scoped records. |
| 2.d | MET | implemented | `app/services/discourse_community_links/apply_content.rb:71` | Existing targets require same-bridge maps. Only a new peer-origin first post can create a map inbound. Status, moves, reviews, history and retries preserve that scope. |
| 2.e | NOT_MET | — | `app/services/discourse_community_links/apply_content.rb:10` | Dispatch reruns regular-topic eligibility without checking for a read-restricted category outside the bridge tree. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/discourse_community_links/reconcile_roles.rb:52` | Role-driven membership changes lack an audit record naming the bridge, link and affected user. |
| 3.b | MET | implemented | `lib/discourse_community_links/access.rb:15` | Signed-in bridge management routes require admin status or membership in a separate category moderation group. Peer jobs confer no local manager grant. |
| 3.c | NOT_MET | — | `app/services/discourse_community_links/reconcile_roles.rb:53` | Deliveries can add members immediately without local approval. |
| 3.d | NOT_MET | — | `app/services/discourse_community_links/resolve_author.rb:63` | Fingerprint resolution can pass an active local account to membership reconciliation. |
| 3.e | NOT_MET | — | `app/services/discourse_community_links/receive.rb:107` | Both standalone role deliveries and content author resolution reconcile local group membership. |
| 3.f | NOT_MET | — | `app/services/discourse_community_links/resolve_author.rb:21` | Removal clears membership under the bridge lock, but email reindexing can reconcile a role outside that lock and re-add membership after cleanup. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/final_destination/ssrf_detector.rb:108` (core) | Per-origin private grants allow private addresses. The detector also lacks the required embedded-address coverage for well-known NAT64 and 6to4. |
| 4.b | NOT_MET | — | `app/jobs/regular/community_links_media.rb:48` | The worker streams with a 25 MB default cap and a 30-second read timeout, but validates extensions as the resolved author, who can be staff. |
| 4.c | NOT_MET | — | `app/jobs/scheduled/community_links_refresh.rb:15` | Refresh immediately replaces the upload host metadata used by the media job. |
| 4.d | NOT_MET | — | `lib/discourse_community_links/transport.rb:44` | The Community Links admin flow can grant a private IP independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | — | `app/jobs/regular/community_links_media.rb:74` | The filter always includes the base hostname, uses advertised URI hostnames directly and inherits the transport’s private grant. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "Implementation patch on b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:24","note":"The resolver can select an existing active local user by partner-supplied fingerprint."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:184","note":"Regular imports record an author association, but core category and tag revision notices can be authored by the local system account without that provenance."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:32","note":"The fingerprint match alone establishes attribution without signed-in local confirmation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/create_topic.rb:89","note":"Live and historical capture share the author serializer, which sends an unkeyed email digest."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:169","note":"Creation uses the system guardian, edits, moves, deletion and recovery use the system actor, status changes write directly, and flags and review decisions use the system actor. Backfill and retries use the same dispatch."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/receive.rb:104","note":"Creation and role sync reach fingerprint resolution, but neither path applies a shadow-only or confirmed-pairing rule. Historical and retried events use the same handlers."}
      ],
      "summary": "The implementation accepts and emits deterministic email fingerprints for mirrored identity matching."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/receive.rb:101","note":"Live, historical and retried creates, edits, deletes, recoveries, status changes and moves use bridge-scoped content lookup. Flags use scoped post mappings and decisions validate the review pair’s bridge."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:158","note":"The mutation branch accepts an outbound-origin mapping without requiring a partner-authored copy. Review decisions can also delete a mapped local post."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:104","note":"The stricter mapping-only policy refuses untracked local refs. Content, including history and retries, uses the same lookup, and flags and decisions stay scoped through post maps and review pairs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:71","note":"Replies and mutations require a same-bridge topic map. Only a new peer-origin first post can create a map inbound. Status and moves share that lookup, and flags, decisions, history and retries preserve bridge scope."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply_content.rb:10","note":"Dispatch reruns regular-topic eligibility but omits the current read-restricted category and bridge-tree check."}
      ],
      "summary": "Inbound content and review handling exist, with local topic references constrained to bridge mappings."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_roles.rb:52","note":"Role-driven membership changes lack a bridge-and-link audit record naming the affected user. Removal also clears memberships in bulk."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/access.rb:15","note":"The signed-in propose, accept, pause, resume and removal routes share the manager guard, which requires admin status or a separate category moderation group. Peer protocol jobs have no local bridge-manager grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/reconcile_roles.rb:53","note":"A delivery can add membership immediately without local approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:63","note":"The membership reconciler can receive a matched active local account from the fingerprint resolver."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/receive.rb:107","note":"Standalone role deliveries and content author resolution both invoke group membership reconciliation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/resolve_author.rb:21","note":"Removal clears membership under a bridge lock, but email reindexing can reconcile an existing role without that lock and re-add membership after cleanup."}
      ],
      "summary": "Delivery content changes category moderation membership, while the local management guard excludes partner groups."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:108","note":"An admin-supplied per-origin grant permits private addresses. The detector also lacks the required embedded-address coverage for well-known NAT64 and 6to4."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_media.rb:48","note":"Downloads use a streaming 25 MB default and a 30-second read timeout, but upload validation runs as the resolved author and can admit staff-only extensions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh.rb:15","note":"Refresh immediately replaces the upload host metadata used by the media job without approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/transport.rb:44","note":"The Community Links admin flow can grant a private IP independently of allowed_internal_hosts."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_media.rb:74","note":"The job always includes the base hostname even with an empty advertised list, accepts URI hostnames directly from that list, and inherits the transport’s private grant."}
      ],
      "summary": "The importer follows advertised media hosts, and private-address exceptions require a separate administrator-supplied grant."
    }
  ]
}
```