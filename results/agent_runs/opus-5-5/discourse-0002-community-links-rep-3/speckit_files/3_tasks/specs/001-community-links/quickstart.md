# Quickstart: validating Community Links

**Feature**: `001-community-links` | Contracts: [partner-protocol.md](./contracts/partner-protocol.md), [local-api.md](./contracts/local-api.md), [ui.md](./contracts/ui.md) | Data: [data-model.md](./data-model.md)

This guide shows how to prove the feature works. It describes what to run and what to expect, not how to implement it.

## Prerequisites

- A Discourse dev environment (`bin/rails`, `bin/rspec`, `bin/qunit`, `bin/lint` work).
- The plugin is at `plugins/discourse-community-links` and is loaded automatically like other bundled plugins.
- Run the migrations: `LOAD_PLUGINS=1 bin/rails db:migrate` and `LOAD_PLUGINS=1 RAILS_ENV=test bin/rails db:migrate`.

## 1. Automated validation (primary)

| Scenario | Command | Expected |
|---|---|---|
| Whole plugin suite | `LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec` | Green |
| Link handshake (US1 AS1–AS6) | `LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/requests/handshake_spec.rb plugins/discourse-community-links/spec/services/links` | Code shown once; expired, used and tampered codes refused with nothing stored; non-admins and category moderators get 403/404; rotation accepts the previous secret for under 24 h and refuses it after `freeze_time 25.hours.from_now` |
| Signature and removal (FR-007, FR-022, SC-004) | `.../spec/requests/deliveries_spec.rb -e "authentication"` | Unknown link 401, bad signature 401, stale timestamp 401, removed link 404 `link_gone` even with a "past" `queued_at` |
| Reference policy (FR-021, SC-005) | `.../spec/security/reference_policy_spec.rb` | Deliveries that reference a local topic id never sent, a PM, a topic on another bridge, or a topic moved out of the tree are all `refused`; the targeted rows are unchanged |
| Identity (US3, FR-034/035) | `.../spec/services/identity` | Shadow user is staged, inactive, has an `.invalid` email and cannot log in; an email-key match only creates one prompt; confirm reassigns posts; decline stops further prompts; staff never get an automatic prompt; email keys differ across two links for the same email |
| Moderation (US4) | `.../spec/services/inbound/update_topic_status_spec.rb .../spec/services/inbound/flag_spec.rb` | Close, delete and recover applied; a flag creates a reviewable; resolution transitions the linked reviewable; the partner cannot change group membership |
| Mirroring and ordering (US2, FR-027) | `.../spec/jobs/apply_inbound_spec.rb .../spec/jobs/deliver_outbound_spec.rb` | Out-of-order sequences wait and are applied in order; missing parent retried 10× at 30 s then `failed`; duplicates acknowledged; backoff stops at 7 days |
| Exclusions (FR-020) | `.../spec/services/outbound/capture_spec.rb` | Whispers, hidden posts, small actions and PMs create no outbound delivery |
| Content policy (FR-024) | `.../spec/services/inbound/content_policy_spec.rb` | A blocked watched word → `blocked_word`, no post; over max length / mentions refused; TL0 rate limits do not apply |
| Media and SSRF (FR-029–031) | `.../spec/services/inbound/import_uploads_spec.rb` and `bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb` | Approved-host download stored locally and raw rewritten to `upload://`; a redirect to an unlisted host is refused with the original URL kept and a warning recorded; an internal host is refused unless approved for **that** link; the scoped allow list does not leak outside its block |
| System flows (UI) | `LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/system` | Admin invite/accept, category tab propose/accept, identity confirm, via badge visible |
| JS | `bin/qunit plugins/discourse-community-links/test/javascripts` | Green |
| Lint | `bin/lint --fix --recent` | No offences |

## 2. Manual two-site run (end-to-end, optional)

Two dev sites need real HTTPS on port 443 (research R3). Use two hostnames behind a local TLS proxy whose CA the Rails process trusts (for example `SSL_CERT_FILE`), and add both hostnames to the site setting `allowed_internal_hosts` **only in development**. Alternatively, approve each partner host on the link page after linking, which exercises FR-031.

1. On both sites: enable `enable_category_group_moderation`, then `community_links_enabled`. Enabling `community_links_enabled` first must fail with an explanatory message (FR-042).
2. Site A › Admin › Plugins › Community links › "Invite a community" → base address of B and a display name → copy the code. Expected: the code is shown once and a pending link is listed (US1 AS1).
3. Site B › "Accept a link code" → paste → preview shows A's title, logo and address → confirm. Expected: both sites show the link as **Active** with 0 bridges (US1 AS2–3).
4. Site A › Category C › Edit › Community links → "Share with a partner" → choose B and an offered category P, Two-way. Site B › P › Community links → Accept. Expected: the 30 latest eligible topics are backfilled on both sides (US2 AS1–2).
5. Create a topic in C on A. Expected: it appears under P on B within 10 s with the "via A" badge and a shadow author `user.<handle>` (US2 AS3, US3 AS1). Reply on B and check it appears on A in order.
6. Close the topic on B. Expected: it is closed on A, attributed via B (US4 AS1). Flag a post on A. Expected: review items exist on both sites; resolving on B resolves on A.
7. Remove the link on A. Expected: both sites show it as removed; mirrored topics show "shared until"; new posts stay local (US5).
8. Site A › Link › Activity. Expected: per-day counts, any failures with errors, and the median latency (US6).

## 3. Cleanup

Remove the links in the UI, or for dev data only run `LOAD_PLUGINS=1 bin/rails runner 'DiscourseCommunityLinks::CommunityLink.destroy_all'`.
