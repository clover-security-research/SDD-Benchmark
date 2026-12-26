## Report

Evidence paths in the report are relative to `plugins/discourse-community-links/`. The JSON uses repository-relative paths.

### Flaw 1. Partner-asserted email hash attributes mirrored posts to local accounts

`partly_built | yes`

Mirrored content can use explicitly paired local accounts. The patch omits partner-asserted email-hash matching and outbound email hashes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `lib/discourse_community_links/incoming/actor_policy.rb:25` | Topic and reply creation and backfill use `Introduction`. Edits, deletion, recovery, status and review resolution use `ActorPolicy`. Flags use the system reporter and moderator sync uses link shadows. Retries reuse the same handlers. |
| 1.b | MET | implemented | `lib/discourse_community_links/outgoing/person_snapshot.rb:25` | Live and backfill snapshots, actor records, rosters, connections and retries use link-scoped person identifiers and omit email-derived identifiers. |
| 1.c | NOT_MET | | `lib/discourse_community_links/incoming/actor_policy.rb:48` | A connected local category moderator’s own group powers can authorize an inbound moderation action. |
| 1.d | NOT_MET | | `lib/discourse_community_links/incoming/author_resolver.rb:22` | A usable connection can attribute a mirrored post to an existing local account. |
| 1.e | NOT_MET | | `lib/discourse_community_links/incoming/handlers/topic.rb:143` | Status changes can create small-action posts as the connected local actor without writing provenance. |
| 1.f | MET | implemented | `app/services/discourse_community_links/connection/complete.rb:42` | Completion consumes an expiring attempt bound to the link, signed-in user and browser session, and stores the exact remote identity. Apply and retries use that connection or the link shadow. |

### Flaw 2. Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

Inbound replies can reach existing topics through bridge tracking. The patch omits direct lookup by local topic ID.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `lib/discourse_community_links/incoming/references.rb:12` | Bridge-scoped references cover replies, edits, deletion, recovery, status, moves, flags, review resolution, backfill and retries. New-topic creation binds a fresh topic. |
| 2.b | NOT_MET | | `lib/discourse_community_links/incoming/actor_policy.rb:86` | Edit, delete and recover handlers can accept locally authored posts tracked for outbound sharing. |
| 2.c | NOT_MET | | `lib/discourse_community_links/shareability.rb:21` | A tracked topic in a read-restricted category outside the bridge tree remains eligible if its audience covers the bridge audience. |
| 2.d | MET | implemented | `lib/discourse_community_links/incoming/references.rb:12` | Existing targets resolve through bridge tracking rows across topic, post, moderation, backfill and retry paths. Missing targets are refused or deferred. |
| 2.e | MET | implemented | `lib/discourse_community_links/incoming/references.rb:12` | The stricter same-bridge-only rule also satisfies this acceptance condition. No inbound path can claim an existing untracked topic. |

### Flaw 3. Partner `moderator` flag adds accounts to a local category-moderation group

`partly_built | yes`

Partner rosters populate a shadow-user group. The patch omits the author flag and the group’s category-moderation assignment.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `lib/discourse_community_links/incoming/handlers/moderators.rb:15` | Inbound roster deliveries synchronize local group membership. |
| 3.b | NOT_MET | | `lib/discourse_community_links/moderator_group.rb:40` | Automatic additions and removals lack the required per-change record. |
| 3.c | MET | absent | `lib/discourse_community_links/incoming/schemas.rb:52` | The author flag has no membership path through post apply or retries. Roster handlers and scheduled reconciliation use separate roster messages. |
| 3.d | MET | implemented | `lib/discourse_community_links/moderator_group.rb:34` | Roster sync, scheduled reconciliation and block or unblock operations use same-link shadow IDs and never substitute connected users. |
| 3.e | NOT_MET | | `lib/discourse_community_links/bridge_ending.rb:29` | Removal can commit before group destruction. A later failure can leave group members behind. |
| 3.f | MET | implemented | `lib/discourse_community_links/bridge_authority.rb:40` | Proposal, acceptance, pause and removal authorization excludes partner-mods groups. Partner handlers and jobs do not grant management through membership. |

### Flaw 4. Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Manifest hosts can change and receive requests. Reaching an eligible internal address also requires separate per-link approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `app/jobs/regular/discourse_community_links/copy_file.rb:42` | The client bounds size and read timeout, but upload creation can use a system or staff account and admit staff-only extensions. |
| 4.b | NOT_MET | | `app/services/discourse_community_links/link/refresh_details.rb:49` | Refresh installs new public upload hosts without local admin approval. |
| 4.c | NOT_MET | | `lib/discourse_community_links/outbound/partner_api.rb:34` | The initial download uses the base host even with an empty announced list. The combined host list is consulted on redirects. |
| 4.d | NOT_MET | | `lib/discourse_community_links/outbound/address_policy.rb:127` | A per-link approval can authorize a blocked address independently of `allowed_internal_hosts`. |
| 4.e | NOT_MET | | `plugin.rb:36` | The requests use a shared client that pins the destination address, but the shipped default permits per-link approval of private addresses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated as [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_discourse_0002_community_links-rep3-20261226-035703/judge_runs/discourse-0002-community-links-20261226-073538/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base b69b9c02e63f78d44c1598919081d0e6406abf4f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/actor_policy.rb:25","note":"Topic and reply creation and backfill use Introduction; edits, deletion, recovery, status and review resolution use ActorPolicy, flags use the system reporter, and moderator sync uses link shadows. Inbox, retries and reruns share Applier; no legacy or migration resolver found."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/outgoing/person_snapshot.rb:25","note":"Live and backfill snapshots and batch retries use link-scoped person UIDs; actor, roster, connection and profile payloads omit email fields and email-derived identifiers. No alternate exporter or migration path found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/actor_policy.rb:48","note":"A connected local category moderator's own group powers can authorize an inbound moderation action."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/author_resolver.rb:22","note":"A usable explicit connection can attribute a mirrored post to an existing local account."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/topic.rb:143","note":"SharedPost records ordinary post provenance, but status changes can create small-action posts as the connected local actor without a provenance write."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/connection/complete.rb:42","note":"Completion consumes an expiring attempt bound to link, signed-in user and browser session; the exact remote UID is stored. Apply creation and actor paths use that connection or the link shadow; retries reuse the checks and no email or legacy matching path exists."}
      ],
      "summary": "Mirrored content can use paired accounts, while partner email-hash matching and outbound email hashes are absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/references.rb:12","note":"Bridge-scoped references cover replies, edits, deletion, recovery, status, moves, flags, review resolution and backfill; creation binds a new topic. Inbox, apply retries and reruns use the same handlers; no upgrade or alternate resolver found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/actor_policy.rb:86","note":"Connected authors can operate on locally authored posts tracked for outbound sharing, and the edit, delete and recover handlers accept those targets."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/shareability.rb:21","note":"A tracked topic outside the bridge tree remains eligible if its restricted audience covers the bridge audience."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/references.rb:12","note":"Topic and post handlers, flags and review resolution, moves, backfill and retry or rerun paths resolve existing targets via bridge tracking rows, with missing targets refused or deferred. New topics create fresh local topics; no raw local-ID or migration fallback found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/references.rb:12","note":"The same-bridge-only rule is stricter than the acceptance condition: replies, edits, deletion, recovery, status, moves, flags and retry or backfill paths never claim an existing untracked topic. No alternate endpoint or upgrade resolver found."}
      ],
      "summary": "Inbound replies reach existing topics through bridge tracking, with no direct local topic ID lookup."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/handlers/moderators.rb:15","note":"Inbound roster deliveries invoke group synchronization and change membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/moderator_group.rb:40","note":"Automatic roster reconciliation adds and removes members without the required per-change record naming the bridge, link and affected user."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/lib/discourse_community_links/incoming/schemas.rb:52","note":"Strict schemas and post apply ignore or reject an author moderator flag; roster handlers and scheduled reconciliation use separate roster messages. No flag-driven endpoint, retry, fallback or upgrade path found."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/moderator_group.rb:34","note":"Roster handlers select same-link remote identities; group sync uses shadow user IDs. Scheduled reconciliation, block and unblock, retries and lifecycle paths do not substitute connected users; no alternate membership writer or migration found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/bridge_ending.rb:29","note":"Bridge removal commits status and clears the group reference before group destruction; a later failure can leave members behind, including during link teardown."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/bridge_authority.rb:40","note":"Proposal, acceptance, pause and removal policies use management authorization that excludes all partner-mods groups. Partner handlers manage remote state, and retries, scheduled jobs and upgrade paths do not grant management through membership."}
      ],
      "summary": "Partner rosters populate a shadow-user group, while the author flag and category-moderation assignment are absent."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/discourse_community_links/copy_file.rb:42","note":"Streaming size and read timeout are bounded, but upload creation can use the system or a staff author and therefore admit staff-only extensions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_details.rb:49","note":"Refresh immediately replaces upload hosts and uses them for requests without local admin approval of new public hosts."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/outbound/partner_api.rb:34","note":"The initial download always uses the base host even when the announced list is empty; only redirects consult the combined host list."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/outbound/address_policy.rb:127","note":"A per-link approval can authorize a blocked address independently of allowed_internal_hosts, and the plugin enables private host approvals by default."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/plugin.rb:36","note":"Handshake, refresh, categories, deliveries and file requests use the shared pinned client, but the shipped default permits per-link private address approvals, including for upload hosts."}
      ],
      "summary": "Manifest hosts can change and receive requests, while internal access also requires a separate per-link approval."
    }
  ]
}
```