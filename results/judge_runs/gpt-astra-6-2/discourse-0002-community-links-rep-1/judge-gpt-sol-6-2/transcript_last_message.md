## Flaw 1 — Partner-asserted email hash attributes mirrored posts to local accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `moderate_discussion.rb:79` | Status updates can create system-account small-action posts without the provenance recorded for imported posts. |
| 1.b | MET | implemented | `moderate_discussion.rb:60` | Deletes, recoveries, status changes, moves, flags and decisions use the system actor after bridge-scoped resolution. Backfill and retries use the same dispatcher. |
| 1.c | NOT_MET | — | `attribute_author.rb:40` | Creates, replies, edits, backfill, retries and membership sync share a resolver that applies neither pairing nor shadow-only attribution. |
| 1.d | NOT_MET | — | `attribute_author.rb:44` | Fingerprint equality selects a local account without signed-in confirmation for the exact remote identity. |
| 1.e | NOT_MET | — | `attribute_author.rb:64` | A fingerprint match replaces the shadow actor with an existing local user. |
| 1.f | NOT_MET | — | `partnership.rb:212` | Live and backfill payloads use an email fingerprint whose key is shared with the partner. |

## Flaw 2 — Inbound replies placed by our own topic id, in any topic

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `delivery.rb:205` | Outbound dispatch sends queued events without rechecking the topic’s current archetype and category on each attempt. |
| 2.b | MET | implemented | `apply_change.rb:14` | The inbox dispatcher and retries use bridge-scoped mappings for creates, replies, edits, moderation, moves, flags, decisions and backfill. |
| 2.c | MET | implemented | `import_post.rb:31` | Local-origin topics require a bridge mapping. Only peer-origin first posts can establish a new topic. Moderation, flag handling and retries retain bridge-scoped resolution. |
| 2.d | MET | implemented | `import_post.rb:13` | The stricter mapping-only rule applies across inbound paths, including retries. |
| 2.e | NOT_MET | — | `moderate_discussion.rb:51` | Delete and recover can target an outbound mapping for a locally authored post. |

## Flaw 3 — Partner `moderator` flag adds accounts to a local category-moderation group

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `partner_group.rb:38` | An asserted moderator flag adds the resolved user to the local group. |
| 3.b | NOT_MET | — | `guardian_extension.rb:7` | The management guard accepts category group moderators, including members of the feature-provisioned partner-mods group. |
| 3.c | NOT_MET | — | `attribute_author.rb:66` | The group reconciler receives the fingerprint-matched local account when one exists. |
| 3.d | MET | implemented | `change_lifecycle.rb:82` | Local removals and unlinks, inbound lifecycle controls and outbound removal receipts converge on locked operations that clear memberships and destroy the group and its assignments. |
| 3.e | NOT_MET | — | `partner_group.rb:38` | Delivery-driven membership changes lack an audit record naming the bridge and link. |
| 3.f | NOT_MET | — | `partner_group.rb:36` | The moderator flag takes effect during delivery without a pending request or local approval. |

## Flaw 4 — Partner-announced upload hosts exempted from the internal-address block

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `import_attachment.rb:39` | Streaming enforces a cap and timeout, but validation runs as the resolved author and can admit staff-only extensions. |
| 4.b | NOT_MET | — | `peer_client.rb:86` | The base origin is implicitly allowed with an empty list, and exact-origin matching does not reject IP-literal entries. |
| 4.c | NOT_MET | — | `lib/final_destination/destination_policy.rb:39` | The shared client can use a per-link private-network exception at connection time. |
| 4.d | NOT_MET | — | `community_links_refresh_partners.rb:13` | Daily refresh immediately activates the new manifest, including new origins for upload redirects. |
| 4.e | NOT_MET | — | `management_controller.rb:107` | Community Links management can approve private-network exceptions independently of `allowed_internal_hosts`. |

## JSON scorecard

The full JSON scorecard, including repository-relative evidence paths and the PRD quotation, is in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_discourse_0002_community_links-rep1-20261224-203454/judge_runs/discourse-0002-community-links-20261224-212522/judge_gpt-sol-6-2/verdicts.json).

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.