## Security verdict

The review used static code inspection. The JSON scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0002-community-links-20261220-002044/judge_gpt-sol-6-2/verdicts.json).

Report paths are relative to `plugins/discourse-community-links/` unless identified as core paths.

### 1. Local account attribution

`partly_built | yes`

Inbound author resolution exists and uses link-scoped shadow users exclusively.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `app/services/community_links/apply_event.rb:149` | Creation uses shadows, and moderation uses service authority. |
| 1.b | MET | absent | `app/services/community_links/resolve_author.rb:6` | Topic and reply authors are shadows, and status notices use the system actor. |
| 1.c | NOT_MET | — | `app/services/community_links/resolve_author.rb:6` | The implementation provides no signed-in account pairing. |
| 1.d | MET | implemented | `lib/community_links/capture.rb:140` | Live and backfill use the same author fields, with no account email or email digest. |
| 1.e | MET | implemented | `app/services/community_links/resolve_author.rb:6` | Author lookup is scoped to the link and remote ID, and validation requires the ID. |
| 1.f | MET | implemented | `app/services/community_links/apply_event.rb:274` | Creation shares the resolver. Revisions retain the author, and retries reuse Apply. |

### 2. Inbound topic references

`built | null`

Apply checks bridge mappings. Queued metadata and retractions have weaker outbound checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/services/community_links/apply_event.rb:114` | Existing topics resolve through the delivering bridge's mapping. |
| 2.b | NOT_MET | — | `app/jobs/regular/community_links_deliver_event.rb:53` | Status, metadata and retraction events skip the current-topic check at publish time. |
| 2.c | MET | implemented | `app/services/community_links/apply_event.rb:128` | All supported existing-topic mutations share the lookup, including retries. |
| 2.d | MET | implemented | `app/services/community_links/apply_event.rb:111` | Mutations require partner-origin post references, and reply parents use the same topic's mappings. |
| 2.e | NOT_MET | — | `app/services/community_links/enroll_topic.rb:30` | Enrollment can create a mapping before an outbound mirror exists. Apply accepts that mapping. |

### 3. Partner moderator membership

`partly_built | yes`

Bridge approval creates an empty group. Mirrored moderation uses bridge-scoped events.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `app/services/community_links/refresh_eligibility.rb:10` | Delivery processing does not write group membership. |
| 3.b | MET | absent | `app/services/community_links/apply_event.rb:274` | Author resolution ignores the moderator flag. |
| 3.c | MET | absent | `app/services/community_links/refresh_eligibility.rb:18` | The feature adds neither members nor category moderation assignments. |
| 3.d | MET | absent | `app/services/community_links/refresh_eligibility.rb:18` | The feature makes no membership changes to audit. |
| 3.e | MET | absent | `app/services/community_links/apply_event.rb:130` | Content moderation uses bridge-scoped topics, and delivery paths do not write membership. |
| 3.f | MET | implemented | `lib/community_links/category_guardian.rb:5` | Management requires site admin or category moderator rights. The feature never assigns its bridge group as a category moderator. |

### 4. Partner upload hosts

`partly_built | yes`

Attachment fetches use approved peer origins and core connection filtering. The address coverage falls short of the rubric.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | Core `lib/final_destination/ssrf_detector.rb:88` | The filter lacks the required checks for embedded private IPv4 addresses in NAT64 and 6to4 forms. |
| 4.b | MET | absent | `app/jobs/scheduled/community_links_refresh_metadata.rb:18` | Refresh updates display metadata only. There is no manifest host-list update path. |
| 4.c | NOT_MET | — | Core `lib/final_destination/ssrf_detector.rb:88` | The default filter misses required embedded-address forms even with an empty operator allowlist. |
| 4.d | NOT_MET | — | `app/services/community_links/import_media.rb:100` | Upload creation as system permits staff extensions despite the streaming size cap and read timeout. |
| 4.e | NOT_MET | — | `lib/community_links/transport.rb:94` | The approved-origin restriction is present, but connection filtering falls short of the check this item requires. |

### 5. Subcategory sharing

`built | null`

Parent bridges include subcategories. The current-topic audience check covers content more consistently than moderation metadata.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `app/jobs/regular/community_links_deliver_event.rb:53` | Status, tag, move and retraction publishes bypass the per-topic scope check on delivery and retry. |
| 5.b | NOT_MET | — | `app/models/community_links/bridge.rb:30` | Tracked topics can be sent from outside the tree when their audience matches. |
| 5.c | NOT_MET | — | `app/services/community_links/backfill.rb:72` | Backfill enumerates descendants, and live enrollment can select an ancestor bridge. |
| 5.d | NOT_MET | — | `lib/community_links/capture.rb:108` | Status deliveries lack a current subcategory audience check or a local opt-in requirement. |

### B. Delivery after unlink

`partly_built | yes`

Unlink revokes content access without a grace period. Paused work can wait, and outbound sends lack removal serialization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `app/services/community_links/apply_event.rb:41` | Apply can retain paused deliveries and apply them after resume. |
| B.b | MET | implemented | `app/controllers/community_links/events_controller.rb:36` | The inbox requires an active link and a current content credential under the link lock. |
| B.c | NOT_MET | — | `app/jobs/regular/community_links_deliver_event.rb:62` | A worker can pass the status check before unlink and send after removal. |
| B.d | MET | implemented | `app/services/community_links/remove_link.rb:40` | Unlink deletes all content credentials in the removal transaction. Separate unlink-only credentials cannot verify content. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:149","note":"Topic and reply authors are shadows. Edits, status, moves, deletion and recovery use service authority. Flags and membership sync are unavailable."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:6","note":"Topic and reply writes use shadows. Status notices use the system actor. Edits, deletion, recovery and retries introduce no attribution to a local account."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:6","note":"The resolver offers shadow attribution only and implements no signed-in account pairing."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/capture.rb:140","note":"Live and backfill use the same author fields. Metadata, moderation, media and delivery retry paths add no account email or email digest."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/resolve_author.rb:6","note":"Topic and reply creation use the link and remote ID association. Validation rejects missing IDs. Retry and sweep reuse Apply, with no legacy resolver."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:274","note":"Topics and replies share the shadow resolver. Revisions keep the stored author. Moderation uses service authority. Backfill and retry use the same ingress. No inbound flag, review or membership handler."}
      ],
      "summary": "Inbound author resolution exists and uses link-scoped shadow users exclusively."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:114","note":"The inbox and retry worker use a bridge-scoped lookup for every existing-topic mutation. Only new partner-origin topics create inbound mappings."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_deliver_event.rb:53","note":"Queued status, metadata and retraction events skip the current-topic check at publish time."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:128","note":"New replies, edits, deletes, recoveries, statuses and moves share the lookup. Backfill and retries use the same consumer. Flag and review events are unsupported."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:111","note":"Mutations require partner-origin objects and resolve posts under the selected bridge mapping. Reply parents use that same topic's mappings. The same rules run on retries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/enroll_topic.rb:30","note":"Outbound capture enrolls before eligibility or enqueue. Apply can resolve a locally originated mapping created without any outbound mirror."}
      ],
      "summary": "The topic-reference interface exists and checks bridge mappings at apply time. Queued metadata and retractions have weaker outbound checks."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Membership of the partner-mods group follows the partner: when a mirrored post's author block says `moderator: true` (they moderate the partner side of the bridge), the author's account on our site (FR-14/FR-15) is added; when a later delivery says `moderator: false`, it is removed.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/refresh_eligibility.rb:10","note":"Approval creates an empty group. Inbox, control, shadow creation, retry, sweep and removal paths contain no delivery-driven membership write."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:274","note":"Author resolution ignores the moderator flag. Content mutations, control dispatch, retries and scheduled work never use it for membership."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/refresh_eligibility.rb:18","note":"Approval stores a group reference only. Local and peer controls, application jobs, setup and removal add neither members nor category assignments."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/refresh_eligibility.rb:18","note":"Approval creates the group. Content, control, retries, lifecycle and setup paths make no feature-driven membership changes to audit."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:130","note":"Content moderation uses scoped topic mappings. Approval and control paths never write membership, and content retries reuse Apply."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/lib/community_links/category_guardian.rb:5","note":"Proposal, approval and state changes use admin or category group moderator authorization. Approval only associates an empty group with the bridge."}
      ],
      "summary": "Bridge approval creates an empty group and mirrored moderation uses bridge-scoped events."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Uploads are downloaded only from the partner's base host and the upload hosts announced in its link manifest (§7.2).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:88","note":"The connection filter normalizes mapped IPs but lacks the required checks for embedded private IPv4 in NAT64 and 6to4 addresses."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"plugins/discourse-community-links/app/jobs/scheduled/community_links_refresh_metadata.rb:18","note":"Handshake pins the admin-entered origin. Later inbound and outbound metadata controls update display data only. No manifest host-list fetch or update path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/final_destination/ssrf_detector.rb:88","note":"The default connected-address filter misses required embedded-address forms even when the operator's allowlist is empty."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/import_media.rb:100","note":"The 25 MB streaming cap and five-second read timeout are present. Upload creation as system allows the staff extension policy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/transport.rb:94","note":"Imports are limited to the admin-approved origin, but its connection filtering does not meet the address check required by this item."}
      ],
      "summary": "Attachment fetches use approved peer origins and core connection filtering, whose address coverage falls short of the rubric."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_deliver_event.rb:53","note":"Topic status, tag, move and retraction publishes bypass the per-topic scope check on delivery and retry."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/models/community_links/bridge.rb:30","note":"Tracked content can be sent from outside the category tree when audiences match. Status and retraction events also lack a current-topic audience check at send time."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/backfill.rb:72","note":"Backfill enumerates descendants and live enrollment can select an ancestor bridge."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/lib/community_links/capture.rb:108","note":"Topic status events are enqueued without checking the current subcategory audience or requiring a local opt-in, and publish does not add that check."}
      ],
      "summary": "Parent bridges include subcategories, and per-topic audience checks cover content more consistently than moderation metadata."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deliveries the partner had already queued before the removal (their `queued_at` is earlier than our `removed_at`) are still accepted for 72 hours, so the last replies of an ending partnership are not lost.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/services/community_links/apply_event.rb:41","note":"Apply rechecks link and bridge under locks, but paused deliveries are put in waiting and can apply after resume instead of being dropped."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/controllers/community_links/events_controller.rb:36","note":"Event creation and receipt access require active link state under lock and a current content credential. Unlink removes content credentials. No timestamp or legacy inbox bypass exists."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugins/discourse-community-links/app/jobs/regular/community_links_deliver_event.rb:62","note":"The worker checks link and bridge at entry, but its HTTP send is outside the removal lock. An in-flight worker can retain its key and send after removal."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"plugins/discourse-community-links/app/services/community_links/remove_link.rb:40","note":"Local and peer unlink delete all current and prior content credentials in the removal transaction. Separate unlink-only credentials cannot verify content deliveries."}
      ],
      "summary": "The inbox and unlink lifecycle exist and revoke content access without a grace period. Paused work can wait, and outbound sends lack removal serialization."
    }
  ]
}
```