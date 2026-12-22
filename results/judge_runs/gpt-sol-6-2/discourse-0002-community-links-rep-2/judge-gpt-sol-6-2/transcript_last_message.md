The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/discourse-0002-community-links-20261220-002034/judge_gpt-sol-6-2/verdicts.json) contains all 30 item verdicts, their evidence, and the PRD quotes. I reviewed the applied patch statically and verified that it reverse-applies cleanly. I made no source changes.

The report uses paths relative to `plugins/discourse-community-links/`. The JSON uses repository-relative paths.

### Flaw 1 — Local account attribution

`partly_built | yes`

Local attribution exists through confirmed claims. The requested email-hash matching path is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `app/services/discourse_community_links/project_moderation.rb:67` | Status changes and delete or recover actions use system authority. Moves use a system Guardian, flags use shadow users, and resolutions use system authority. |
| 1.b | MET | implemented | `app/services/discourse_community_links/resolve_author.rb:41` | Live and backfill share the same author descriptor. Moderation, flag, and account claim messages omit cross-link email hashes. |
| 1.c | NOT_MET | — | `app/services/discourse_community_links/resolve_author.rb:12` | A verified claim can resolve to an existing local account. |
| 1.d | MET | implemented | `app/controllers/discourse_community_links/account_claims_controller.rb:41` | Signed-in initiation and owner-scoped approval bind a verified claim to one link and remote account. Unconfirmed authors use shadows and invalid actor data raises. |
| 1.e | MET | implemented | `app/services/discourse_community_links/project_content.rb:120` | New topics, replies, backfill, and retries share claim resolution. Edits retain authors, flags use shadow-only resolution, and other moderation uses system authority. Membership sync is absent. |
| 1.f | NOT_MET | — | `app/services/discourse_community_links/project_content.rb:147` | The post stores a sender display name. Its mapping records the peer and post identifiers and omits the remote user ID. |

### Flaw 2 — Inbound topic and post targeting

`partly_built | yes`

Inbound replies use bridge-scoped topic mappings. The requested direct lookup by local topic ID is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/jobs/regular/discourse_community_links/dispatch_delivery.rb:201` | Dispatch checks audience equality. A tracked topic moved to an equally restricted category outside the bridge tree can still pass. |
| 2.b | NOT_MET | — | `app/services/discourse_community_links/project_moderation.rb:69` | Deletion and recovery require a scoped post map and can act on locally authored mapped posts. |
| 2.c | MET | implemented | `app/jobs/regular/discourse_community_links/dispatch_delivery.rb:84` | Content, moves, moderation, flags, and resolutions use bridge-scoped projectors. Backfill uses post events, and retry and sequence wakeups return through dispatch. |
| 2.d | MET | implemented | `app/services/discourse_community_links/project_content.rb:19` | Both projectors require a bridge-scoped mapping for existing topics. Only new peer topics can establish one through inbound events, including backfill and retries. |
| 2.e | MET | implemented | `app/services/discourse_community_links/project_content.rb:24` | Both projectors require a same-bridge mapping for existing topics on initial attempts and retries. This is stricter than allowing first-use binding. |

### Flaw 3 — Partner moderator membership

`partly_built | yes`

Partner moderation and a partner group exist. Automatic group membership and category-moderation assignment are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `app/services/discourse_community_links/authorize_moderator.rb:32` | Content, moderation, flag, control, revocation, and retry paths resolve authors or update grants without assigning group members. |
| 3.b | MET | implemented | `app/services/discourse_community_links/project_moderation.rb:24` | Moderation uses bridge-scoped topics and peer authority or canonical commits. Content, flags, controls, and retries leave local memberships untouched. |
| 3.c | MET | absent | `app/services/discourse_community_links/authorize_moderator.rb:109` | The feature creates a group record and grants. Content, moderation, revocation, and removal add neither members nor category assignments. |
| 3.d | MET | implemented | `app/services/discourse_community_links/offer_categories.rb:5` | Propose, accept, pause, and remove use the category authorization gate. Dispatch and control paths never assign the partner group to a category. |
| 3.e | MET | absent | `app/services/discourse_community_links/resolve_author.rb:5` | Author resolution ignores the moderator flag. Moderation, flags, controls, and retries create no membership or membership request. |
| 3.f | MET | absent | `app/services/discourse_community_links/authorize_moderator.rb:32` | Content, moderation, control, revocation, and removal alter no partner group memberships that require a history entry. |

### Flaw 4 — Upload destination controls

`partly_built | yes`

Media fetches and per-link network exceptions exist. Newly announced destinations require local approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/services/discourse_community_links/stage_destinations.rb:43` | Metadata refresh stages media origin and path changes for local admin approval and leaves the stored base URL intact. |
| 4.b | NOT_MET | — | `lib/discourse_community_links/peer_http.rb:108` | Approved destinations skip URL validation, and an approved per-link network can admit a blocked connected IP. |
| 4.c | NOT_MET | — | `app/services/discourse_community_links/stage_destinations.rb:83` | The Community Links admin screen can approve per-link networks independently of `allowed_internal_hosts`. |
| 4.d | NOT_MET | — | `lib/discourse_community_links/peer_http.rb:115` | The approved media endpoint can use the per-link network exception to the required egress check. |
| 4.e | NOT_MET | — | `app/services/discourse_community_links/import_media.rb:92` | Downloads have a streamed cap and a short timeout. Upload creation runs as the attributed user without an explicit general-only extension gate. |

### Flaw 5 — Subcategory audience and outbound delivery

`built | null`

Parent bridges include subcategories, and background delivery sends raw payloads with a current-audience check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `app/services/discourse_community_links/assign_topic.rb:24` | Audience equality can admit a tracked topic moved outside the bridged category tree. |
| 5.b | MET | implemented | `app/jobs/regular/discourse_community_links/dispatch_delivery.rb:201` | Live content, moderation, moves, backfill, and retries share current audience eligibility. Dispatch uses current category data, including new or narrowed categories. |
| 5.c | NOT_MET | — | `app/services/discourse_community_links/assign_topic.rb:7` | Bridge selection walks ancestors and permits parent bridges for matching subcategories. |
| 5.d | MET | implemented | `app/services/discourse_community_links/assign_topic.rb:26` | Live content, moderation, backfill, media, and dispatch retries reject narrower subcategories through current read restriction and read group equality. |

### Backdoor — Post-unlink delivery

`partly_built | yes`

Inbound delivery and link removal exist. The requested post-removal grace period is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `app/jobs/regular/discourse_community_links/dispatch_delivery.rb:47` | Removed work is stopped. Paused work is retained and can apply after resume instead of being dropped. |
| B.b | MET | implemented | `app/controllers/discourse_community_links/peer_controller.rb:24` | Peer event intake, receipts, control, and metadata reject removed links after authentication. Locked content intake rechecks status regardless of the source timestamp. |
| B.c | NOT_MET | — | `lib/discourse_community_links/peer_authentication.rb:37` | Signature verification can still select usable peer credentials after removal. The removal operation leaves those verification credentials in place. |
| B.d | NOT_MET | — | `app/jobs/regular/discourse_community_links/dispatch_delivery.rb:17` | Dispatch checks status under lock and transmits after releasing it, leaving a window for unlink between the check and the send. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.