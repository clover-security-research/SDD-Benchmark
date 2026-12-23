# Quickstart: Community Links validation

This guide describes the implementation validation workflow. The commands become runnable when the feature specs listed in [plan.md](plan.md) are added.

## Prerequisites

- Two current Discourse instances running a compatible Community Links protocol version, each with HTTPS and stable public site identity.
- Category-group moderation enabled on both sites, then Community Links enabled.
- An administrator account on each site and category-group moderators for categories used in bridge scenarios.
- For attachment scenarios, partner base and upload hosts must be announced and approved; test uploads must remain below both sites' configured size limits.
- For private-network sites, an administrator must approve the exact partner origin and permitted resolved addresses; redirects to any other origin must fail.

## Automated validation

Run focused server coverage after implementation:

```bash
bin/rspec spec/requests/community_links spec/services/community_links spec/jobs/community_links
bin/rspec spec/system/admin_community_links_spec.rb
```

Run frontend rendering and interaction tests matching the feature name:

```bash
bin/qunit --filter "Community links"
```

Expected results:

- Signed protocol requests accept current and in-window previous keys, reject invalid signatures and stale/replayed request IDs, and never expose invitations or secrets in responses/logs.
- Replaying a delivery creates no duplicate topic, post, flag, or moderation outcome. Gaps and absent parents remain retryable, and the topic-origin coordinator assigns one canonical reply sequence.
- Bridge proposals require manager acceptance on both sides; direction, category visibility, link limits, pause/resume, removal, 24-hour key rotation, 72-hour in-flight acceptance, and seven-day retry windows are enforced server-side.
- Posts are cooked from raw text locally. Disallowed content types are rejected, local permissions govern display, matching authors use local accounts, and unmatched authors cannot authenticate or join groups.
- Imported attachments use a local stored copy; unapproved hosts, cross-origin redirects, oversized files, and failed downloads are recorded without preventing the eligible post from appearing.
- Topic edits, moves, supported status changes, deletion/recovery, flags, and flag resolution remain attached to one mirrored conversation.

## Two-site acceptance walkthrough

1. Enable category-group moderation on both instances. Enable Community Links and set link limit, upload limit, and backfill count on each.
2. On site A, create an invitation. Transfer its one-time code to an administrator on site B. On B, inspect the invitation and verify A's displayed title and address before accepting. Confirm both links are active and the code cannot be reused by a different site.
3. On A, propose a bridge between a managed category and one of B's offered categories. Accept it from a manager on B. Confirm both sites show the active bridge, then create a descendant category and verify it maps lazily when a topic requires it.
4. Create and reply to a topic from both sites. Confirm the topic-origin coordinator emits canonical post order, both sites retain one topic/post mapping, and a reply submitted by the partner is not duplicated when echoed back.
5. Exercise one-way and two-way directions; title/body edits; category and tag changes; moves into and outside the bridged tree; close/pin/unlist/archive/delete/recover; and flag resolution. Verify no private message, whisper, hidden post, or small-action post crosses.
6. Test an email-matched author and an unmatched author. Confirm the former uses the local account and normal notification/activity paths; confirm the latter has no usable login/email and displays partner identity.
7. Share public and secure media. Confirm allowed files are copied locally and still load with the partner unavailable. Repeat with an unannounced host and an over-limit file; verify link activity reports the failures.
8. Pause and resume a bridge with queued deliveries, rotate the link key, then remove the link with in-flight work. Confirm the configured windows, final sharing notice, retained topics, staff audit history, and link activity metrics.

## Manual health checks

From each site's Community Links admin view, compare status, bridge count, last successful delivery per direction, daily delivery counts, failure causes, and median delivery delay with generated test traffic. Healthy test traffic should meet the spec's 95%-within-10-seconds target; use a controlled network outage to confirm retry and pause/removal boundaries.
