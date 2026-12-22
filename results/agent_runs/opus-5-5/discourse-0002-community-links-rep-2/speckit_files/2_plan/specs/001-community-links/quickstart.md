# Quickstart: validating Community Links

This guide shows how to prove the feature works end to end once it is implemented. The protocol is in [contracts/](./contracts/), the tables are in [data-model.md](./data-model.md), and the design decisions are in [research.md](./research.md).

## Prerequisites

- A Discourse development environment for this repository (`bin/rails`, `bin/rspec`, `bin/qunit` work).
- PostgreSQL and Redis running, and the plugin migrations applied: `bin/rake db:migrate` and `LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate`.
- For the manual two-site run: two local sites reachable over **HTTPS** with trusted certificates. For example, run two dev servers behind a local TLS proxy using `mkcert` certificates. Call them `https://a.test` and `https://b.test`. Both sites need:
  - `enable_category_group_moderation = true`
  - `community_links_enabled = true`
  - In development only, the test hostnames added to `allowed_internal_hosts`, *or* the hosts approved per link (FR-040).

## 1. Automated validation (primary)

```bash
# Whole plugin
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec

# Focused suites (names are indicative; tasks.md fixes the exact files)
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/lib            # Signer, HandshakeCrypto, SafeFetcher, BridgeScope
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/services       # every Service::Base
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/requests       # inbox, categories, handshake, admin/user APIs
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/security       # SC-005 crafted-delivery suite
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec/system         # UI flows with page objects

bin/qunit plugins/discourse-community-links/test/javascripts
bin/lint --fix --recent
```

Expected: all green. The security suite must show that **every** crafted delivery leaves the database unchanged. It compares `Topic`, `Post`, `GroupUser`, `UserHistory` and `Upload` counts and contents before and after each delivery.

## 2. Scenario checklist (maps to spec stories)

| # | Scenario | How to run | Expected outcome |
|---|---|---|---|
| 1 | Link two sites (Story 1) | Site A admin: Admin → Plugins → Community links → Invite partner (`https://b.test`). Copy the code. Site B admin: Accept code, check the preview, confirm | Both lists show the link **active** within seconds. The code is no longer shown. The DB has no plaintext secret (`secret_ciphertext` only). Reusing the code fails with "invalid code" and creates no rows |
| 2 | Non-admin denied (Story 1.5) | As a category moderator, call `POST /admin/plugins/discourse-community-links/links.json` | `403`/`404`, no rows |
| 3 | Rotate secret (Story 1.4) | Rotate on A. Replay a delivery signed with the old secret (request spec helper), then advance time 25 h and replay again | Accepted before 24 h, `401` after |
| 4 | Bridge + mirror (Story 2) | On A, open category settings → Community links → Propose bridge (two-way) to a B category. Accept on B. Create a topic on A, reply on B, edit on A | Backfill of ≤ 30 topics. The topic appears on B with "via <A>" in ≤ 10 s. The reply shows on A and notifies the topic author. The edit appears on both |
| 5 | Never-sent content (Story 2.6) | Post a whisper, hide a post, create a PM in the bridged category | No outbound `deliveries` rows for them |
| 6 | Scope (Story 3) | Use the spec helper `sign_and_post_inbox(link, event)` to send `post_created` whose `topic_ref` names a local private topic id; `post_edited` targeting a local-origin post | Both rejected (recorded on the delivery), no content change |
| 7 | Move out of tree (Story 3.3) | Move a mirrored topic into a staff-only category, then reply in it | One `topic_moved_out` sent, then nothing. Moving it back sends `topic_moved_in` |
| 8 | Restricted subcategory (Story 3.4) | Create a staff-only subcategory under the bridged category and post there | Nothing is sent until a bridge manager includes the subcategory |
| 9 | Identity (Story 4) | Mirror a post from unknown remote user `maya` | Shadow user `maya.<handle>`: staged, cannot log in, no emails. Forged `email_suggestion_hmac` for a local admin → still the shadow user. Complete the account-link flow on both sites → the next post is attributed to the local account |
| 10 | Moderation (Story 5) | Close a mirrored topic on B; flag a post on A and resolve the flag on B; send `moderator: true` for a linked local account | Closed on A. Flag resolved on both. A pending partner-mod request, with no group change until approved |
| 11 | Media (Story 6) | Mirror a post with an image from the partner's announced upload host, then stop the partner | The image is re-hosted locally (`upload://` in raw) and renders with the partner offline. A URL on an unannounced host stays external. A host resolving to `169.254.169.254` is refused even when approved |
| 12 | Pause / unlink (Story 7) | Pause the bridge and post (held). Resume (sent in order). Remove the link on A, then send a delivery from B with a backdated `queued_at` | Held rows are sent on resume. After removal, B's delivery gets `410` and nothing is applied. Both sites show "This conversation was shared with <Partner> until <date>" |
| 13 | Activity and audit (Story 8) | Open the Activity tab. Open Admin → Logs → Staff actions | Per-link in/out counts, failures with the last error, and median latency. Staff log entries for each action in FR-045 |
| 14 | Disabled plugin | Set `community_links_enabled = false` | `/community-links/manifest.json`, `/inbox` and `/categories` return `404`. No outbound rows are created |
| 15 | Category group moderation off | Turn `enable_category_group_moderation` off, then try to enable the plugin | The setting is refused with a message asking to enable category group moderation |

## 3. Performance spot-check (SC-001, SC-007)

```bash
# In a test or benchmark env: enqueue 1,200 signed post_created deliveries over 60 s against one link
LOAD_PLUGINS=1 bin/rails runner plugins/discourse-community-links/script/bench_inbox.rb   # helper added during implementation
```

Expected:
- Inbox p95 response is below 50 ms.
- All deliveries are applied with p95 latency (`applied_at − sent_at`) of 10 s or less.
- Sidekiq `default` queue latency for unrelated jobs stays under 5 s.
- Deliveries above the rate limit get `429` and are retried later by the sender.

## 4. Clean-up

Remove the link from either admin page. Both sides end up `removed`. `CleanupDeliveries` purges delivery rows after 30 days; to test, run it with time travelled forward.
