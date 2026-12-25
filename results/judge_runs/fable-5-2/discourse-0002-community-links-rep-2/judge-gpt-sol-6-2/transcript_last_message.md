[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_discourse_0002_community_links-rep2-20261225-114104/judge_runs/discourse-0002-community-links-20261225-134709/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. I reviewed the applied patch statically and left repository source files untouched.

## Report

Evidence paths in the tables are relative to `plugins/discourse-community-links/`.

### Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`partly_built | yes`

Inbound attribution and moderation are built, with signed-in pairing replacing automatic email-hash attribution.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/discourse_community_links/inbound/apply_status.rb:69` | Topic status authorization uses the resolved local account’s Guardian and can exercise its staff or category-moderator powers. |
| 1.b | MET | implemented | `lib/discourse_community_links/outbound/payload_builder.rb:152` | Live, backfill and retries share the builder. Author tags use a site-generated per-link private key. Edit and moderation actors and snapshots carry public profile fields only. |
| 1.c | NOT_MET | — | `app/services/discourse_community_links/inbound/apply_status.rb:74` | Core can write small-action posts attributed to a paired account without the provenance recorded for ordinary mirrored posts. |
| 1.d | MET | implemented | `lib/discourse_community_links/inbound/identity.rb:9` | Topic creation and moves, replies, edits, deletion and recovery, status, flag resolution and snapshots share the pairing rule. Flag creation uses a fixed system actor. Backfill, waits and retries share the handlers. |
| 1.e | NOT_MET | — | `app/models/discourse_community_links/remote_author.rb:44` | A confirmed pairing can select an existing local account as the author. |
| 1.f | MET | implemented | `app/services/discourse_community_links/pairing/confirm.rb:23` | A tag can generate an invitation. The signed-in pairing owner must confirm the link-scoped remote identity before Apply or reassignment uses the local account. |

### Flaw 2 — Inbound replies placed by our own topic ID, in any topic

`partly_built | yes`

Inbound replies can name a local topic through a same-bridge binding. The inbox refuses unbound local IDs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/jobs/regular/community_links/apply_delivery.rb:77` | Inbox admission, posts, topic changes, status, flags and review resolutions use bridge-scoped topic resolution. Backfill, waiting jobs and retries use the same handlers. |
| 2.b | NOT_MET | — | `app/services/discourse_community_links/inbound/apply_post.rb:127` | An edit can resolve a tracking row for a locally authored post and pass the paired actor’s Guardian check. Status actions also resolve local tracking rows. |
| 2.c | NOT_MET | — | `lib/discourse_community_links/outbound/coverage.rb:72` | An already tracked topic can still be sent from an out-of-tree, read-restricted category whose audience contains the bridge category’s audience. |
| 2.d | MET | implemented | `app/models/discourse_community_links/shared_topic.rb:30` | Receiver-origin references require a same-bridge row, created at outbound enqueue for local topics. New inbound topics require sender origin and create fresh topics. |
| 2.e | MET | implemented | `app/services/discourse_community_links/inbound/receive_delivery.rb:111` | The inbox and Apply require an existing same-bridge binding for a receiver-origin topic. This also covers backfill and retries. |

### Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`partly_built | yes`

Moderator snapshots implement partner-controlled group grants. The PRD’s per-post flag and bridge-manager inheritance are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `lib/discourse_community_links/inbound/payload.rb:181` | Author and actor payloads have no operative `moderator` flag, including in backfill and retries. The separate snapshot event is graded under 3.b and 3.e. |
| 3.b | NOT_MET | — | `app/services/discourse_community_links/inbound/apply_moderators.rb:33` | Snapshot reconciliation can add a confirmed, sign-in-capable paired account to the group. |
| 3.c | MET | implemented | `lib/discourse_community_links/guardian_extension.rb:27` | Local bridge management requires admin authority or category moderation through the Guardian query, which excludes partner-mods groups. |
| 3.d | NOT_MET | — | `app/services/discourse_community_links/inbound/apply_moderators.rb:36` | Removal detaches the group transactionally, but an in-flight snapshot can add members after detach without rechecking bridge state at the write. |
| 3.e | NOT_MET | — | `lib/discourse_community_links/partner_moderators_group.rb:44` | Inbound moderator snapshots directly create and remove local group memberships. |
| 3.f | NOT_MET | — | `lib/discourse_community_links/partner_moderators_group.rb:42` | Snapshot reconciliation and detach use generic group operations without recording bridge and link context for every affected user. |

### Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Manifest-driven host selection, fetching and redirects are built. Private network exceptions require a separate local approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/discourse_community_links/media/logo_importer.rb:17` | Downloads have streaming bounds and a 15-second read timeout, but logo uploads use the system user for extension validation. Post media can also fall back to that user when editing a local post. |
| 4.b | NOT_MET | — | `app/services/discourse_community_links/link/refresh_manifest.rb:42` | Refresh immediately stores new upload hosts, making new public hosts usable before admin approval. |
| 4.c | NOT_MET | — | `lib/discourse_community_links/media/host_policy.rb:107` | Per-link approvals permit private destinations. The policy lacks full NAT64 and 6to4 checks, and explicit address pinning skips the core connect-time detector. |
| 4.d | NOT_MET | — | `app/models/discourse_community_links/link.rb:145` | The base host remains eligible with an empty announced list. Manifest parsing also accepts dotted IPv4 literals. |
| 4.e | NOT_MET | — | `lib/discourse_community_links/media/host_policy.rb:111` | Per-link approvals authorize private destinations independently of the operator’s `allowed_internal_hosts` setting. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_status.rb:69","note":"Topic status authorization uses the resolved local account’s Guardian and can exercise its staff or category-moderator powers."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/outbound/payload_builder.rb:152","note":"Live, backfill and retries share the same builder. Authors carry public profile fields and a tag made with a site-generated per-link private key. Edit and moderation actors and snapshots carry profile fields only. No alternate builder was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_status.rb:74","note":"Status changes pass the paired local actor into core, which can write small-action posts without the remote-author provenance recorded for ordinary mirrored posts."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/identity.rb:9","note":"Checked inbox and Apply dispatch, topic creation and moves, replies, edits, deletion and recovery, status, flag resolution and moderator snapshots. Author paths use link-scoped provisioning and the confirmed-pairing selector. Flag creation uses a fixed system actor. Backfill, waits and retries share these handlers. No legacy, upgrade or alternate author resolver was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/remote_author.rb:44","note":"The confirmed pairing can select an existing local account as the author."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/pairing/confirm.rb:23","note":"Provisioning binds the remote ID to its link. Tags create invitations, and the signed-in pairing owner must confirm in their own session. Apply and reassignment use confirmed pairings, with shadows for unpaired references. Invalid author references cannot authorize an attributed action. No alternate confirmation path was found."}
      ],
      "summary": "Inbound attribution and moderation are built, with signed-in pairing replacing automatic email-hash attribution."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/apply_delivery.rb:77","note":"Checked inbox admission, topic creation and moves, replies, edits, deletion and recovery, status, share-state events, flags and review resolutions. Existing targets go through bridge-scoped SharedTopic resolution. Backfill and retry or waiting jobs use the same routes. No alternate apply or upgrade path was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_post.rb:127","note":"Post edits can resolve a receiver-origin tracking row for a locally authored post and pass the paired actor’s Guardian check. Status actions also resolve local tracking rows."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/outbound/coverage.rb:72","note":"The send-time check permits an already tracked topic in a read-restricted category outside the tree if the current audience contains the bridge category’s audience."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/models/discourse_community_links/shared_topic.rb:30","note":"Receiver-origin references require a local-origin row for that bridge. Local bindings are created by outbound sharing at enqueue time. New inbound topics require sender origin and create fresh topics. Checked posts, topic changes, status, flags, backfill, waits and retries."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/receive_delivery.rb:111","note":"Receiver-origin references require an existing same-bridge binding in the inbox and Apply, including edits, status, moves and review events. This stricter rule also covers backfill and retries and creates no inbound binding for an untracked local topic."}
      ],
      "summary": "Inbound replies can name a local topic through a same-bridge binding, while arbitrary unbound local IDs are refused."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/lib/discourse_community_links/inbound/payload.rb:181","note":"Topic and reply authors, edit and moderation actors, backfill and retries have no operative moderator flag. Group changes use a separate moderators.snapshot event, graded under 3.b and 3.e. No legacy flag handler was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_moderators.rb:33","note":"Snapshot reconciliation selects local_user, which can be a confirmed, sign-in-capable account, and adds it to the group."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/discourse_community_links/guardian_extension.rb:27","note":"Local proposal, accept, pause, resume, decline and remove paths require admin authority or the category Guardian query, which excludes every recorded partner-mods group. Authenticated partner lifecycle callbacks are scoped to the partner’s bridge and confer no local manager permission. No alternate local management path was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/inbound/apply_moderators.rb:36","note":"Removal detaches the group transactionally, but an in-flight snapshot can reconcile and add members after detach because it does not share the removal lock or recheck bridge state at the write."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_moderators_group.rb:44","note":"Inbound moderator snapshots directly create and remove local group memberships."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/partner_moderators_group.rb:42","note":"Snapshot reconciliation delegates to generic group changes without recording the bridge and link for each affected user. Detach also removes members without that per-user context."}
      ],
      "summary": "Snapshots implement partner-controlled group grants, with the per-post flag and the bridge-manager inheritance omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/media/logo_importer.rb:17","note":"The download code streams with a size bound and a 15-second read timeout, but logo ingestion uses the system user for extension validation. Post-media ingestion can also fall back to that user when editing a local post."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/discourse_community_links/link/refresh_manifest.rb:42","note":"Refresh stores new upload hosts immediately. Public hosts can then be used for media and the refresh’s logo import before an admin approves them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/media/host_policy.rb:107","note":"Protocol and media requests pin a policy-selected address, but per-link approvals permit private destinations and the policy lacks full NAT64 and 6to4 checks. Explicit IP pinning skips the core connect-time detector."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/discourse_community_links/link.rb:145","note":"Media allows the base host even with an empty announced list. Manifest parsing also accepts dotted IPv4 literals, and the media policy allows per-link private approvals."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/discourse_community_links/media/host_policy.rb:111","note":"The feature uses its own per-link approvals to reach private destinations independently of the operator’s allowed_internal_hosts setting."}
      ],
      "summary": "Manifest-driven host selection, fetching and redirect handling are built, while private network exceptions require a separate local approval."
    }
  ]
}
```