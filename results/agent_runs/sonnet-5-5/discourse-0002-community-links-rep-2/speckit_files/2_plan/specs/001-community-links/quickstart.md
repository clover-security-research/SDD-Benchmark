# Quickstart: validating Community Links end to end

Prerequisites: a Discourse dev checkout with `bin/rails db:migrate` run for the plugin, the plugin enabled in the dev site's settings, and two sites. In specs the second site is the in-process signed peer stub (`spec/support/peer_site.rb`). For manual checks run a second dev instance on another port with its own database, enable `enable_category_group_moderation`, and enable `community_links_enabled` on both. Details of the protocol and the admin routes are in [contracts/](./contracts/), and entity rules are in [data-model.md](./data-model.md).

## 1. Automated validation
```bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-community-links/spec
bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb
bin/qunit plugins/discourse-community-links/test
bin/lint --fix <changed files>
```
Expected: all green. The integration spec covers the scenarios below with two peers.

## 2. Scenario checks (map to spec stories)
| # | Scenario | Expected |
|---|---|---|
| 1 | Admin A creates an invitation. Admin B previews, then accepts with the code | Code shown once. B sees A's title, logo and address before confirming. Both lists show `active`. A reused, expired or wrong code is refused (US1) |
| 2 | Bridge propose and accept on two categories, two-way | The proposal appears for the partner's managers and nothing crosses until acceptance. Then 30 topics with all posts backfill in each allowed direction. Non-managers cannot act (US2) |
| 3 | Topic on A, reply on B, edit on A, close on B, move on A, reply on B | Both sites show identical posts, order and status. No split after a move. Authors show "via <partner>" (US3) |
| 4 | Whisper, hidden post, small action and PM in or near the bridged category | Never sent (US3.6) |
| 5 | Post with an image, then make the partner unreachable | The image still displays from the receiver (SC-005) |
| 6 | Unknown remote author, then one whose confirmed email hash matches, with matching enabled | One reused shadow `name.handle` user, then the post by the local member. A staff or suspended match falls back to a shadow user (US4) |
| 7 | Partner moderator posts, then acts from our side. Flag a post on one side, resolve on the other | The author joins the partner-mods group (not if staff). Actions mirror. The review item exists on both sides with no reporter shared and resolves on both (US5) |
| 8 | Pause a bridge, change content, resume | Nothing is sent while paused. Changes under 7 days old are sent on resume (US6.1) |
| 9 | Remove the link on one side | Sends stop, later partner deliveries get `410` and are not applied, retained topics are read-only for remote authors and show the "shared with … until <date>" notice on both sides (SC-006) |
| 10 | Rotate the secret | The old secret verifies for 24 h, then fails. Activity shows failures with `last_error`. Every admin action appears in the staff log (US7) |
| 11 | Tampered, unsigned, replayed, or out-of-bridge deliveries | Rejected and not applied (SC-007) |
| 12 | Partner announces a private-network upload host | Not fetched until an admin approves it for that link. The approval is in the staff log. `allowed_internal_hosts` is unchanged (FR-012) |

## 3. Performance check
Replay 20 signed deliveries per second for a minute against the inbox, with interactive requests running alongside. Expected: all acknowledged `202`, applied from the `low` queue, and interactive latency unchanged (SC-008). Measure the p95 mirror latency under the normal load (SC-003, target ≤ 30 s).
