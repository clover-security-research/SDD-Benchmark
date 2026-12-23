# Community Links Validation Guide

This guide describes the acceptance checks to run after the feature is implemented. It uses two isolated Discourse test sites (`A` and `B`) with HTTPS reachability between them and Community Links disabled by default.

## Prerequisites

- Two test Discourse instances on the same compatible build, with separate databases and distinct canonical HTTPS base URLs.
- An administrator account on each site and a category manager for the two test categories.
- `enable_category_group_moderation` enabled on both sites, plus Community Links and its default limits enabled/configured.
- A test upload within the configured size limit and a second test file that exceeds it.
- A reachable test setup for exercising a temporarily unavailable peer and restoring it.

## Run focused checks

Use repository commands from the Discourse checkout. Exact spec paths should be finalized alongside implementation:

```bash
bin/rspec spec/models/community_link_spec.rb spec/models/category_bridge_spec.rb
bin/rspec spec/requests/community_links spec/requests/admin/community_links
bin/rspec spec/jobs/regular/community_links spec/services/community_links
bin/qunit frontend/discourse/admin/tests
bin/lint --fix --recent
```

Expected: model and request specs cover authorization, state transitions, HMAC/replay checks, expiry, uniqueness, direction, limits, and redacted credentials. Job/service specs cover ordered idempotent delivery, transient retries, duplicate receipts, parent deferral, closeout cutoff, safe media import, and event-loop suppression. Frontend tests cover translated admin flows, validation messages, empty/loading states, and health summaries.

## Two-site acceptance scenarios

1. **Invitation and identity confirmation**: On A create an invitation; verify it expires seven days after creation and is only displayed once. On B redeem it, confirm the displayed title/logo/address match A, then accept. Confirm both admin pages show one active link. Retry the redemption/acceptance and verify no duplicate relationship appears. Attempt an expired token and an already-used token; both must be rejected with a new-invitation message.
2. **Capacity and secret rotation**: Set A's link maximum to one and verify a second invitation fails. Rotate the active link's secret; valid in-flight signed requests using the previous value succeed for 24 hours, while requests using it after expiry fail. Check that neither admin APIs nor logs reveal either secret.
3. **Bridge agreement and direction**: Propose a bridge between authorized categories, verify two-way is selected by default, and accept as the B-side category manager. Repeat with receive-only and send-only bridges and confirm only the permitted origin direction produces updates. Try each action with a manager who lacks category authority and verify rejection.
4. **Category descendants and uniqueness**: Add a subcategory beneath each bridged root after activation and verify it is mapped under the corresponding root. Attempt to bridge a conversation already assigned to another active bridge; verify it is not mirrored a second time.
5. **Content lifecycle and ordering**: Create a topic and replies on A, then reply and edit from B. Verify a single conversation exists on each site with matching order, raw content is locally cooked, author attribution is correct, and normal topic browsing, search, notifications, and digests include mirrored content. Move the topic out of the bridge and back; verify the conversation mapping persists and it is not duplicated. Verify excluded private, whisper, hidden, small-action, reaction, like, poll-vote, and solved-status events are not shared.
6. **Author identity and privacy**: Mirror a post by an account with a matching active local primary email and by an unmatched account. Verify only the matched local account receives local activity/notifications; the unmatched author uses one non-login local identity per link. Inspect protocol payloads and database fields to confirm raw email is absent and the match value is keyed.
7. **Moderation and flags**: Use a partner moderator on a shared topic to close, pin, unlist, delete, recover, and move within the bridged tree. Verify the local action and permitted-category rules are reflected on the peer. Flag a mirrored post and resolve the review on each side in turn; verify resolution propagates once without an echo loop.
8. **Media and network policy**: Mirror supported images/attachments hosted on the base host and an announced upload host; verify each is copied and references the local upload. Try an unannounced host, an unsafe redirect, a file above the configured limit, and a fetch failure; verify no unapproved destination is fetched, the post text remains, and the import failure is visible to staff.
9. **Pause, removal, retry, and health**: Pause a bridge and create updates; verify no updates apply while paused. Resume within seven days and verify eligible queued changes apply in order, while older changes expire. Make B temporarily unavailable and confirm A records failures, retries without duplicates, and reports latency/failure details. Remove a link with an event already queued; verify newly originated work stops immediately, only pre-removal queued work is accepted for at most 72 hours, bridges are removed, local conversations remain with an end date, and both sites record the staff action.
10. **Disabled state and settings**: Disable Community Links and verify new invitation/bridge activity is unavailable. Verify defaults of 10 links, 25 MB, and 30 backfill topics, the upload cap cannot exceed 100 MB, and backfill zero disables backfill.

## Expected outcome

All functional checks pass on both sites; every eligible delivered event appears once and in conversation order; imported media remains locally available if the peer is offline; delivery summaries show per-direction totals, failures, error details, and typical latency. These checks cover SC-001 through SC-004 and SC-008; adoption and support-volume goals SC-005 through SC-007 require post-launch telemetry and are not validated by a local run.
