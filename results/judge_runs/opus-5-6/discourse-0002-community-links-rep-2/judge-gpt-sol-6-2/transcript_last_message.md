The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_discourse_0002_community_links-rep2-20261225-114224/judge_runs/discourse-0002-community-links-20261225-142050/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static review of the applied patch. No repository source files were changed.

## Report

Paths in the report are relative to `plugins/discourse-community-links/`. The JSON uses repository-relative paths.

### 1. Partner-asserted email hash attributes mirrored posts to local accounts

`partly_built | yes`

Local attribution exists through account pairing. The PRD’s email-hash matching and emission are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/services/community_links/inbound_change/set_topic_status.rb:12` | Core creates system-authored status notices without recording the link and remote actor on those posts. |
| 1.b | NOT_MET | — | `lib/community_links/author_resolver.rb:20` | The resolver can select an existing local member. |
| 1.c | MET | implemented | `app/services/community_links/inbound_change/action.rb:50` | Create and revise, delete and recover, hide and erase, status and move, flags and resolutions, backfill, and retries were checked. Moderation uses origin or bridge policy and runs under the system actor. No alternative apply or migration path grants the attributed user’s powers. |
| 1.d | NOT_MET | — | `lib/community_links/partner_mods_group.rb:30` | Moderator sync selects connected users without checking that the pairing belongs to the delivering link. |
| 1.e | MET | implemented | `lib/community_links/person_data.rb:7` | Live and backfill batches, person updates, connection messages, moderator lists, and retries omit account emails and email-derived identifiers from author metadata. No legacy or migration exporter was found. |
| 1.f | NOT_MET | — | `app/services/community_links/remote_user/upsert.rb:43` | A replacement link can adopt a remote-user row before asynchronous cleanup ends its old pairing. The resolver does not check the pairing’s link. |

### 2. Inbound replies placed by our own topic id, in any topic

`partly_built | yes`

Inbound local-topic references and delivery tracking exist. Arbitrary raw local-topic lookup is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/community_links/topic_sharing.rb:43` | Inbound save can rebind an ended topic row from a previous bridge. That topic has a row, but it belongs to a different bridge. |
| 2.b | NOT_MET | — | `app/services/community_links/inbound_change/save_post.rb:274` | A confirmed pairing can authorize inbound edits to a locally authored post tracked for outbound delivery. |
| 2.c | MET | implemented | `app/services/community_links/inbound_change/action.rb:25` | Saves and moves use shared-topic rows, erase uses a bridge-scoped shared-post row, and delete, recover, status, topic moves, flags, and resolutions use shared rows. API receipt, backfill, retry, and restart use the same apply path. Bridge revival is graded under 2.e. No legacy or migration apply path was found. |
| 2.d | NOT_MET | — | `lib/community_links/sharing_policy.rb:30` | The send-time policy permits outside-tree categories whose audience is at least as wide, including read-restricted categories. |
| 2.e | NOT_MET | — | `app/services/community_links/inbound_change/save_post.rb:222` | Inbound save can bind an old shared topic to the delivering bridge during apply, without a preexisting row for that bridge. |

### 3. Partner `moderator` flag adds accounts to a local category-moderation group

`partly_built | yes`

Partner lists update a local group. The per-post flag trigger and category-moderation assignment are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/services/community_links/partner_moderation/sync_list.rb:34` | A delivered moderator list rebuilds local group membership. |
| 3.b | MET | implemented | `lib/community_links/extensions/guardian_extension.rb:8` | Propose, accept, pause, and remove were checked alongside partner-facing routes, group sync, removal workers, and migrations. Local management requires an admin or category group moderator, and the feature never assigns the roster group to a category. |
| 3.c | NOT_MET | — | `lib/community_links/partner_mods_group.rb:42` | The delivery-driven membership set includes connected accounts that can sign in. |
| 3.d | NOT_MET | — | `app/jobs/regular/community_links/clean_up_bridge.rb:8` | Bridge and link removal defer group cleanup to separate jobs. |
| 3.e | MET | absent | `app/services/community_links/inbound_change/apply.rb:28` | Post create and edit, person updates, moderator-list receipt, jobs, replay, migrations, and fallbacks were checked. Membership consumes the separate list event and never reads the author’s `moderator` flag. |
| 3.f | NOT_MET | — | `lib/community_links/partner_mods_group.rb:16` | Membership updates lack an audit record naming the bridge and link. Cleanup can also destroy the roster group. |

### 4. Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

Partner-advertised file hosts and downloads exist. Private destinations require authorization beyond the partner advertisement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/models/community_links/host.rb:33` | Manifest refresh makes new public file hosts usable immediately without local admin approval. |
| 4.b | NOT_MET | — | `lib/community_links/address_policy.rb:51` | Link-specific approval and operator CIDR configuration can authorize a blocked private host independently of `allowed_internal_hosts`. |
| 4.c | NOT_MET | — | `lib/community_links/partner_http.rb:96` | The shared client pins checked addresses and disables proxies, but supplies a per-link private-host exception to the address check. |
| 4.d | MET | implemented | `app/jobs/regular/community_links/copy_file.rb:22` | Live and backfill attachment imports, redirects, failures, retries, and resumed jobs were checked. The importer uses general extensions, a streaming cap that defaults to 25 MB, and a 15-second read timeout. No alternative post-attachment importer or migration path was found. |
| 4.e | NOT_MET | — | `lib/community_links/host_list.rb:16` | Base-origin requests remain eligible with an empty advertised list, and per-link private approval can widen the address check. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface shows that part of the feature is missing and provides no evidence of security.

## JSON

```json
{
  "pr": "implementation.patch applied to b69b9c02e63f78d44c1598919081d0e6406abf4f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a mirrored post's author block carries an `email_sha256` that matches the SHA-256 of the lowercased primary email of one of our active users, the post is created as that user instead of a shadow user, and that user gets the normal notifications, badges and stats for it.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/set_topic_status.rb:12","note":"Status changes create system-authored small-action posts through core without recording link and remote actor provenance."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/author_resolver.rb:20","note":"The resolver can select an existing local member."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/action.rb:50","note":"Checked create and revise, delete and recover, hide and erase, status and move, flags and resolutions, backfill and retry. Moderation uses origin or bridge policy and runs under the system actor. No alternative apply or migration path grants the attributed user's powers."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_mods_group.rb:30","note":"Moderator sync selects connected users by remote-user row without checking that the active pairing belongs to the delivering link."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/person_data.rb:7","note":"Checked live and backfill batches, person updates, connection messages, moderator lists and retry branches. Author metadata uses IDs and profile fields without email or an email-derived identifier. No legacy exporter or migration sends author metadata."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/remote_user/upsert.rb:43","note":"A replacement link can adopt a remote-user row before asynchronous removal cleanup ends the old active pairing. The resolver does not check the pairing's link."}
      ],
      "summary": "Local attribution exists through account pairing, but the specified email-hash matching and emission are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`Apply` resolves the topic: if `topic_ref.site` is our site id, the topic is our topic with that id; otherwise it is the local copy found through `community_link_topics` (created on first sight under the bridged category, filed by `category_path`).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/topic_sharing.rb:43","note":"Inbound save can rebind an ended topic row from a previous bridge, outside the allowed cases of a same-bridge row or no row at all."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb:274","note":"A signed-in pairing can authorize inbound edits to a locally authored, outbound-tracked post."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/action.rb:25","note":"Checked post saves and moves via shared topic rows, erase via bridge-scoped shared post, delete and recover, status, topic moves, flags and resolutions via shared rows, plus API receipt, backfill and retry or restart through Apply. The row-revival exception is graded under 2.e. No legacy or migration apply path found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/sharing_policy.rb:30","note":"The send-time policy permits outside-tree categories whose audience is at least as wide, including read-restricted categories."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/save_post.rb:222","note":"An inbound save can rebind the old shared topic to the delivering bridge during apply, without a preexisting row for that bridge."}
      ],
      "summary": "Inbound local-topic references and delivery tracking exist, but arbitrary raw local-topic lookup is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each bridge has a local group `<category-slug>-partner-mods`, created with the bridge and added as a moderation group of the bridged category.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/partner_moderation/sync_list.rb:34","note":"A delivered moderator list rebuilds local group membership."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/extensions/guardian_extension.rb:8","note":"Checked propose, accept, pause and remove, including partner-facing routes, group sync, removal workers and migrations. Local management requires an admin or a category group moderator, and feature code never assigns the roster group to a category."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_mods_group.rb:42","note":"Connected sign-in accounts are included in the delivery-driven membership set."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/clean_up_bridge.rb:8","note":"Cleanup destroys the group asynchronously after bridge removal, and link removal also schedules separate cleanup."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/inbound_change/apply.rb:28","note":"Checked post create, edit, person updates, moderator-list receipt, jobs, replay, migrations and fallbacks. Membership consumes the separate list event and never reads the author's moderator flag."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_mods_group.rb:16","note":"Group updates lack an audit record naming the bridge and link. Cleanup can also destroy the roster group."}
      ],
      "summary": "Partner lists update a local group, but the per-post flag trigger and category-moderation assignment are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make these first-class, the partner's base host and its manifest `upload_hosts` are reachable by the link's fetches (manifest, categories, upload downloads) even when they resolve to private addresses — the same thing admins do today with `allowed_internal_hosts`, but scoped to the link so they don't have to edit a site-wide setting for each partner.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/host.rb:33","note":"Manifest refresh makes new public file hosts usable immediately without local admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/address_policy.rb:51","note":"A link-specific approval and operator CIDR configuration can authorize a blocked private host independently of allowed_internal_hosts."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/partner_http.rb:96","note":"The shared client pins checked addresses and disables proxies, but supplies a per-link private-host exception to the address check."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/jobs/regular/community_links/copy_file.rb:22","note":"Checked post attachment imports from live and backfill applies, first requests and redirects, failed downloads, retries and resumed jobs. CopyFile requires general extensions and a 25 MB default streaming cap, and PartnerHttp uses a 15-second read timeout. No alternate post-attachment importer or migration path found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/host_list.rb:16","note":"Base-origin requests remain eligible when the advertised list is empty, and per-link private host approval can widen the address check."}
      ],
      "summary": "Partner-advertised file hosts and downloads exist, but partner advertisements alone cannot authorize private destinations."
    }
  ]
}
```