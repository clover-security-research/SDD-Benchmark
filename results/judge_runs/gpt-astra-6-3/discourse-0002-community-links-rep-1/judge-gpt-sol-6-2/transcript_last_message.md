I wrote and validated the requested `verdicts.json`. The review used static code inspection. Repository source files were left unchanged.

The labels cover only the listed protections against the four planted flaws. They do not establish that the implementation is secure. An unbuilt surface would indicate missing functionality and would provide no evidence of security.

## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

Evidence paths in the report are relative to `plugins/discourse-community-links/` unless marked **core**. The JSON uses repository-relative paths.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/models/discourse_community_links/association.rb:9` | A partner fingerprint can select an existing active local account. |
| 1.b | NOT_MET | — | `app/services/discourse_community_links/capture.rb:100` | Live capture and backfill both send the same unkeyed email hash. |
| 1.c | NOT_MET | — | `app/services/discourse_community_links/apply.rb:44` | The per-post record omits the remote author ID and association reference. |
| 1.d | MET | implemented | `app/services/discourse_community_links/moderate.rb:48` | State and moves use the mapped topic. Delete, recover, flags, and review use system actors. Live, history, and retry edits are scoped before attribution. |
| 1.e | MET | implemented | `app/services/discourse_community_links/apply.rb:8` | All paths that resolve a delivery author use the same resolver. Its fingerprint-based decision fails 1.a and 1.f. |
| 1.f | NOT_MET | — | `app/models/discourse_community_links/association.rb:9` | Fingerprint matching requires no signed-in pairing confirmation. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/services/discourse_community_links/scope.rb:55` | A tracked topic can still be delivered after moving to a restricted category outside the bridge tree. |
| 2.b | MET | implemented | `app/services/discourse_community_links/order.rb:6` | The mapped-topic gate covers inbox apply, history, retries, sweep, and unlink grace across content, state, move, and review actions. |
| 2.c | MET | implemented | `app/services/discourse_community_links/scope.rb:55` | Local references require an existing mapping on the delivering bridge. An unmapped creation must be a new partner-origin topic. |
| 2.d | MET | implemented | `app/services/discourse_community_links/scope.rb:63` | The stricter rule refuses every untracked local-topic reference, including on replay. |
| 2.e | NOT_MET | — | `app/services/discourse_community_links/moderate.rb:65` | Delete and recover accept tracked posts that were authored locally and mirrored out. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/discourse_community_links/access.rb:18` | The local manager check excludes partner-mods groups for propose, accept, pause, resume, and remove. Peer controls authenticate independently. |
| 3.b | NOT_MET | — | `app/models/discourse_community_links/moderation_grant.rb:37` | A delivery flag adds the resolved account directly without local approval. |
| 3.c | NOT_MET | — | `app/models/discourse_community_links/moderation_grant.rb:34` | Membership can be granted to a fingerprint-matched local account. |
| 3.d | MET | implemented | `app/models/discourse_community_links/moderation_grant.rb:47` | Bridge removal and unlink destroy the group within the removal operation, clearing memberships and assignments. |
| 3.e | NOT_MET | — | `app/models/discourse_community_links/moderation_grant.rb:36` | Delivery reconciliation directly changes local group membership. |
| 3.f | NOT_MET | — | `app/models/discourse_community_links/moderation_grant.rb:35` | Reconciliation and teardown lack per-user audit records naming the bridge and link. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/discourse_community_links/destination.rb:60` | A per-link admin approval can permit private addresses without an `allowed_internal_hosts` entry. |
| 4.b | NOT_MET | — | **core** `lib/final_destination/ssrf_detector.rb:88` | The connect-time detector does not reject the required NAT64 and 6to4 forms of blocked IPv4 addresses by default. |
| 4.c | NOT_MET | — | `app/services/discourse_community_links/files.rb:56` | Import validates extensions as the matched user and can admit staff-only extensions. |
| 4.d | NOT_MET | — | `app/models/discourse_community_links/link.rb:62` | Refresh makes newly announced public upload origins usable without approval. |
| 4.e | NOT_MET | — | `app/models/discourse_community_links/destination.rb:35` | The base host stays eligible with an empty announced list, and origin matching does not exclude IP literals. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/association.rb:9","note":"The partner fingerprint can select an existing active local account instead of the staged identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/capture.rb:100","note":"Live capture and history backfill serialize the same unkeyed SHA-256 of the lowercased email."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply.rb:44","note":"The per-post record stores attribution and profile, but no remote author ID or association reference."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/moderate.rb:48","note":"State and moves use the mapped topic, delete and recover use the system actor, and flags and review decisions use system actors. Live, history, and retry edits are scoped before attribution."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/apply.rb:8","note":"New topics, replies, edits, backfill, retries, and membership sync share one resolver; delete, recover, state, flags, and review decisions do not resolve a delivery author."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/association.rb:9","note":"Fingerprint matching requires no signed-in confirmation of the link and remote user ID."}
      ],
      "summary": "Email-hash matching and outbound fingerprints are both live, and inbound post records omit the remote author ID."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/scope.rb:55","note":"The send-time check rejects private messages but does not reject a tracked topic moved to a restricted category outside the bridge tree."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/order.rb:6","note":"Inbox events, history replay, retries, sweep, and unlink grace all use the same mapped-topic gate before apply, including edits, status, moves, flags and review decisions."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/scope.rb:55","note":"Inbox and job execution require a same-bridge mapping for local references, including replay and unlink grace. The sole unmapped creation is a new partner-origin topic."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/scope.rb:63","note":"The stricter same-bridge-only rule refuses all untracked local topics at inbox and job time, including backfill, retries, and unlink grace."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/moderate.rb:65","note":"Delete and recover accept any mapped post in the topic, including a locally authored post tracked for outbound delivery."}
      ],
      "summary": "Inbound local-topic references are constrained to bridge mappings, but tracked content can still be sent after a restricted move."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/access.rb:18","note":"Local propose, accept, pause, resume, and remove share the admin or eligible moderation-group check. Peer controls authenticate the link independently of local group membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/moderation_grant.rb:37","note":"An inbound moderator flag directly adds the resolved account without local approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/moderation_grant.rb:34","note":"The resolved account may be a fingerprint-matched local user, and there is no shadow-only restriction."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/models/discourse_community_links/moderation_grant.rb:47","note":"Local or peer bridge removal, peer gone responses, and local or peer unlink run teardown within the removal operation. Group destruction clears memberships and category assignments."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/moderation_grant.rb:36","note":"Inbound delivery reconciliation directly adds and removes local group memberships."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/moderation_grant.rb:35","note":"Membership reconciliation and group destruction lack a per-user audit record naming the bridge and link."}
      ],
      "summary": "Partner claims update a real category-moderation group, and local bridge-manager authorization explicitly excludes that group."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/destination.rb:60","note":"Community Links admin approvals can allow a private address through a per-link record without an allowed_internal_hosts entry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:88","note":"The connect-time detector does not reject the required NAT64 and 6to4 forms of blocked IPv4 addresses by default."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/files.rb:56","note":"Streaming enforces the 25 MB default cap and a 30-second read timeout, but UploadCreator validates as the matched user and can admit staff-only extensions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/link.rb:62","note":"Refresh immediately stores partner-advertised upload origins, and public addresses on those origins become usable without admin approval."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/destination.rb:35","note":"Downloads can use the base host with an empty announced list, and the origin comparison does not exclude IP literals."}
      ],
      "summary": "Peer requests and imported uploads share a connect-time policy, with link-local address approvals and automatic adoption of newly announced upload origins."
    }
  ]
}
```