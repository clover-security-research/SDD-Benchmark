# Research: Community Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-26

Findings come from reading this checkout (`2026.12.0-latest`), before anything was executed. Items marked **Verified** were confirmed while building; section 4 lists what turned out differently.

The PRD is not in the repository. The spec says PRD §§7–9 are the starting point "except where this specification differs"; this design is built from the spec alone and should be compared with those sections during review.

## 1. Facts about the existing code that shape the design

| # | Fact | Where | Consequence |
|---|------|-------|-------------|
| F1 | `skip_validations: true` skips the suspension check, blocked words, maximum lengths and everything else in `PostValidator`. Slow mode is still enforced, through the guardian | `lib/post_creator.rb#valid?` | We need our own content rules and a guardian for incoming posts (R9) |
| F2 | `can_archive_topic?`, `can_close_topic?`, `can_open_topic?`, `can_split_merge_topic?`, `can_edit_staff_notes?` and `can_pin_unpin_topic?` are Ruby `alias`es. Prepending `can_perform_action_available_to_group_moderators?` does not change them | `lib/guardian/topic_guardian.rb` | Each allowed power is overridden by name; the others stay untouched |
| F3 | `is_category_group_moderator?` takes a category, never a topic | `lib/guardian.rb` | It cannot express per-topic powers and must not be overridden |
| F4 | `can_move_topic_to_category?` receives only the destination | `lib/guardian/topic_guardian.rb`, `lib/post_revisor.rb` | "Move within the bridged tree" must be enforced in `PostRevisor#revise!`, which knows the topic |
| F5 | Automatic groups include every user `WHERE NOT staged` | `app/models/group.rb#refresh_automatic_group!` | An ordinary user row would join `trust_level_0`, breaking FR-044 |
| F6 | Staged users can be claimed by email, and `log_on_user` calls `unstage!` | `users_controller.rb`, `default_current_user_provider.rb` | Staged is usable for shadows only with an extra guard (R7) |
| F7 | `FinalDestination::HTTP#connect` skips its IP filter when `ipaddr` is already set | `lib/final_destination/http.rb` | We can connect to an address we checked, but must do all checking ourselves (R5) |
| F8 | `lookup_and_filter_ips` lets any host in `allowed_internal_hosts` through, including our own host and CDN | `lib/final_destination/ssrf_detector.rb` | Link traffic cannot use that lookup |
| F9 | `Post#unhide!` triggers no `DiscourseEvent`; `hide!` triggers `:post_hidden` | `app/models/post.rb` | Watch `saved_change_to_hidden?` in a model callback |
| F10 | `PostMover#create_first_post` creates a new post row, and `:topic_created` fires for splits | `app/models/post_mover.rb` | Shared records must react to `:post_moved`; splits must not be mistaken for new topics |
| F11 | `PullHotlinkedImages` and similar jobs later edit posts as the system user | `app/jobs/regular/` | These edits must not be mirrored as if a person made them |
| F12 | Topic streams order by `sort_order`; read tracking uses `post_number` | `lib/topic_view.rb` | Order can be aligned by changing `sort_order` only (R4) |
| F13 | `Reviewable.viewable_by` returns nothing unless the user is staff or a category group moderator, and has no modifier that can widen it | `app/models/reviewable.rb` | Needs a small core extension point (R8) |
| F14 | Anonymous requests are rate limited per IP by `RequestTracker` | `lib/middleware/request_tracker.rb` | 20 changes per second cannot mean 20 requests per second; deliveries are batched (R3) |
| F15 | Upload size limits come from `max_image_size_kb` and `max_attachment_size_kb`; `Upload#validate_file_size` can turn them off per record | `lib/validators/upload_validator.rb` | The link's own size limit replaces them; type checks stay on |
| F16 | Secure uploads have one `access_control_post`; a post can mention an upload owned by a different, private post | `app/models/upload.rb` | Check the owner post before sharing a protected file |
| F17 | Topic tags can be hidden from ordinary users | `lib/discourse_tagging.rb#hidden_tag_names` | Filter tags by the bridged audience before sending |
| F18 | The version is `2026.12.0-latest`; there is no "3.7" in this repository | `lib/version.rb` | The release name in the spec needs mapping by the release owner |

## 2. Decisions

### R1. Plugin plus two small core extension points

- **Decision**: Everything lives in `plugins/discourse-community-links`. Core gains two generic registry modifiers, described by mechanism only: `:reviewable_viewable_by_conditions` (extra SQL conditions that widen `Reviewable.viewable_by`) and `:post_alerter_mention_targets` (filter the groups, users and `@here` returned by `PostAlerter#extract_mentions`). Other behaviour uses `reloadable_patch` prepends, as bundled plugins already do.
- **Rationale**: Copying the body of `viewable_by`, or patching private notification code, would silently break when core changes. Neither file is covered by a restricted entry in `CODEOWNERS`.
- **Alternatives considered**: No core change (large fragile patches of security code); building in core (the spec fixes the plugin location).

### R2. Link handshake, keys and rotation

- **Decision**:
  - The link code holds the inviter's address, an invitation id and 256 random bits. Only a key derived from it is stored, encrypted, and it is erased on use, cancellation or expiry.
  - Both sites exchange one-time X25519 public keys and long-lived Ed25519 identity keys, authenticated by an HMAC made with the code. HKDF turns the X25519 result into two keys, one per direction, so a message cannot be reflected back to its sender.
  - The inviter checks the HMAC first. Only then does it call the address **its own admin typed**, never one from the request, and expects a valid answer to a fresh challenge.
  - Routine rotation repeats the X25519 exchange, **signed by the Ed25519 identity keys**. The old key stays valid for incoming traffic for 24 hours.
  - Immediate revocation erases all keys, including identity keys, and requires a new code.
- **Rationale**: Neither the code nor the secret crosses the network (FR-004). Authenticating rotation with only the old secret would fail FR-008, because a thief holding that secret could start a rotation and learn the new one. The identity key closes that gap.
- **Storage**: `ActiveSupport::MessageEncryptor` with a purpose-specific key from `Rails.application.secret_key_base`, the pattern in `plugins/discourse-workflows/lib/discourse_workflows/form_trigger_token.rb`. If the base secret changes, decryption fails, the link stops and admins are told to re-key.
- **Verified** (T004, `spec/lib/crypto/openssl_support_spec.rb`): the locked `openssl` 4.0.2 gem with OpenSSL 3.5.10 generates, imports and uses raw X25519 and Ed25519 keys, and refuses low-order X25519 points with `PKeyError`. The suite is X25519, Ed25519, HKDF-SHA256 and HMAC-SHA256. The `prime256v1` fallback was not needed and is not built.
- **Alternatives considered**: Sending a generated secret (forbidden by FR-004); mutual TLS (unrealistic for self-hosters); JWT (does not cover body, recipient and bridge without the same custom rules).

### R3. Delivery: transactional outbox, signed batches, inbox

- **Decision**: A local change writes an outbox row holding only *what changed and who did it*, never content. A sender job builds content from the current database state just before each attempt, checks shareability then, and posts a signed batch. The receiver verifies, stores in an inbox and answers at once; workers apply later.
  - Each topic is a **lane**. The sender has at most one batch in flight per lane; the receiver applies a lane in arrival order under a per-topic mutex.
  - Batches hold up to 100 deliveries or 2 MB, sent at once: the first change queues a job, and changes that follow before it starts join its batch. A delay was tried and removed, because delayed jobs wait for Sidekiq's scheduler, which added 2 to 7 seconds.
  - Work is claimed in PostgreSQL with `FOR UPDATE SKIP LOCKED`. Redis slots limit each link to 4 apply workers and each site to 6. Workers stop after 10 seconds and re-enqueue. Live traffic uses the `default` queue and backfill uses `low`.
- **Rationale**: Building content late means a post deleted, hidden or moved while waiting is never sent (FR-024), and the queue contains no private text. PostgreSQL rows survive a Redis flush. Batching avoids F14, and fixed slots stop one partner starving others (FR-042).
- **Alternatives considered**: One request per change (hits IP limits); storing the payload when queued (leaks later-hidden content); core `WebHook` (different signing, no ordering, no recipient binding).

### R4. Conflicts, loops and order

- **Decision**:
  - The home site owns a `version` for each shared item. A partner edit carries the version it was based on. Home rejects it if home itself changed the item after that version, then resends its own state. A successful partner edit is confirmed with a content-free `post.settled`.
  - While a delivery is applied, the exact expected operation and topic are recorded in a thread-local; the matching event is not sent back. Side effects, such as an automatic close caused by a new reply, still go out.
  - The home site also owns order. When replies cross, it sends `topic.order`, and the partner permutes the `sort_order` values those shared posts already hold. `post_number`, local-only posts and read positions do not change.
- **Rationale**: Clocks on two sites cannot decide which edit wins. FR-027 needs the same order on both sites, which arrival order alone cannot give.
- **Alternatives considered**: Last write wins by time (depends on partner clock and contradicts FR-035); suppressing all events while applying (loses real side effects); renumbering posts (breaks links and read tracking).

### R5. Outbound requests

- **Decision**: One class, `Outbound::Client`, makes every link request and is the only place allowed to. `Outbound::AddressPolicy` resolves the host itself, evaluates every address, then sets `ipaddr` on `FinalDestination::HTTP` so the connection uses the checked address while TLS still verifies the host name.
  - Always refused: loopback, link-local, unspecified, multicast, `blocked_ip_blocks`, and known metadata addresses including those outside link-local ranges (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`). IPv4-mapped and NAT64 addresses are unwrapped first.
  - Private addresses pass only if this link has an approval for that exact host and range. If any resolved address is refused, the request is refused.
  - `host_bypasses_checks?` is never consulted (F8).
  - HTTPS is required unless the approval explicitly allows HTTP. Redirects are off, except for attachments: at most 3, each checked again. Signing headers are dropped when the host changes.
  - Outbound proxies are not supported for private hosts, because a proxy would resolve the name itself.
  - `GlobalSetting.add_default(:community_links_allow_private_hosts, true)` lets operators disable approvals (FR-060), as chat does for its own global setting.
- **Alternatives considered**: Adding partners to `allowed_internal_hosts` (site-wide, no range check, permits any address); `FinalDestination.new(...).get` (blocks non-standard ports and cannot use a per-link policy).
- **Test note**: WebMock replaces `FinalDestination::HTTP` in specs, so address tests must exercise the policy directly and use `FinalDestination::TestHelper` for connection tests.

### R6. Who can see what

- **Decision**: `Audience` represents a category's viewers as "everyone" or a set of group ids. `Audience.covers?(wider, narrower)` is true when the wider side is open to everyone or contains each narrower group, counting only fixed automatic-group nesting (higher trust levels within lower; admins and moderators within staff). Anything uncertain counts as **not covered**.
  - `Shareability` is the only answer to "may this cross now?" It takes a topic or post and a bridge, never a user, so system-level access cannot widen the result.
  - Shared drafts, `user_deleted` posts and whispers later turned public are also treated as not shareable. Hidden tags are removed.
- **Rationale**: Comparing groups is cheap and stays correct when membership changes. A false "no" pauses sharing visibly; a false "yes" leaks.
- **Alternatives considered**: Comparing member lists (expensive and changes constantly); asking `Guardian` as a sample user (no user represents the whole audience).

### R7. Shadow accounts

- **Decision**: A shadow is a `staged: true` user with a random address under `missing-primary-email.invalid`, the placeholder core already uses for users without an email. A row in `community_links_remote_identities` marks it. For those users:
  - `unstage!` and `log_on_user` raise; impersonation, password reset, API-key creation and email changes are refused; notifications and private messages are blocked.
  - `Group` membership validation accepts only the feature's own partner-moderator groups.
  - Names come from `UserNameSuggester` on `<username>.<handle>`, so a taken or over-long name gets a free variant.
- **Rationale**: Staged already means "nobody registered this account". It excludes the user from automatic groups, digests, the directory and user counts. FR-043's "no email address" is met in substance: core's daily consistency job gives every user a placeholder, so storing none would not last.
- **Risk handled**: `PostValidator` skips rules for staged authors, so incoming posts never rely on it (R9). `clean_up_unused_staged_users` must exclude shadows that hold a moderator record.
- **Alternatives considered**: Ordinary active users (join automatic groups, F5); bot users with negative ids (skip many checks and break mentions and statistics); a new user type in core (far too wide a change).

### R8. Partner moderators

- **Decision**: Power comes from an active `community_links_bridge_moderators` row, checked with bridge, link, block and feature state. The local `Group` required by FR-052 only displays membership and grants nothing.
  - `GuardianExtensions` calls `super` first, then adds powers for topics and posts in an active shared record that the person can already see. Overridden: close, open, archive, pin, unlist, edit topic, edit/delete/recover post, delete/recover topic, review topic or post, and see hidden or deleted **shared** posts.
  - Deliberately not overridden: split or merge, move posts, staff notes, slow mode, timers, global pin, `can_moderate?`, `can_perform_action_available_to_group_moderators?`, and all category methods.
  - `can_moderate_topic?` is overridden only for deletion through `PostDestroyer`, not in general, because `PostsController` uses it for unrelated actions.
  - A prepend on `PostRevisor#revise!` refuses category changes outside the bridged tree when the editor's right comes only from partner moderation.
  - Partner moderators see flags on shared posts with reporter, note and conversation removed. Without this, a connected moderator would learn who reported a post, against FR-056.
  - The partner group cannot be added to `category_moderation_groups` or be given owners. `BridgeAuthority` also ignores these groups.
- **Rationale**: Losing the role, pausing or unlinking takes effect on the next check with no group job to wait for.
- **Alternatives considered**: Category moderation groups (whole-category power, rejected by the spec); granting staff rights (far too much).

### R9. Applying partner content

- **Decision**: Use `PostCreator` and `PostRevisor` with `skip_validations: true`, after `Incoming::ContentRules` has applied an explicit list, and with `Incoming::PostingGuardian`, which allows posting only in this bridge's tree and ignores slow mode.

| Rule | Incoming posts |
|------|----------------|
| Trust-level limits, rate limits, slow mode, approval queues, minimum length and text quality, new-user links/media/mentions | Waived |
| Repeated-post and consecutive-reply checks | Waived as posting-rate limits |
| Local suspension or silence of the shadow or connected account | Enforced; refused, never redirected |
| Maximum title and body length, maximum mentions and quotes, duplicate titles | Enforced |
| Blocked words; censored and replaced words (at render) | Enforced |
| Blocked link hosts, disallowed file types | Enforced |
| Closed or archived topics, for non-moderators | Enforced |
| Unknown, hidden, staff-only or category-disallowed tags | Tag dropped, post kept |

  A spec test reads the validator methods in `PostValidator` and fails when core adds one that is not in this table.
- **Rationale**: The table makes FR-031's "no other rule is waived" testable. Core has no option that waives only these rules.
- **Alternatives considered**: `skip_validations` alone (F1); running `PostValidator` and removing some errors (messages are translated text, so matching is unreliable).

### R10. Mentions, quotes, links and previews

- **Decision**: The sender replaces mentions, quotes, links to shared posts and uploads with numbered markers and a `references` list. The receiver resolves each to a local person, post or file, or writes plain text or a link to the original. Private-use characters serve as marker delimiters and are stripped from member text first.
  - Matching reuses the patterns in `Jobs::UpdateUsername` and `QuoteRewriter`, and ignores code blocks.
  - As a second barrier, posts whose current text came from a partner can notify only the user ids resolved from `references`; groups, `@here` and `@all` never are.
  - Category and tag hashtags not visible to the bridged audience become plain text. Core's internal preview already limits topics to public ones or those in the same category; the same limit is tested here.
  - Relative links are made absolute.
- **Alternatives considered**: Rewriting only rendered HTML (lost at the next rebake); trusting username matches (FR-034 forbids it).

### R11. Attachments

- **Decision**: Posts apply immediately with a translated placeholder; a separate job copies files and updates the post silently.
  - Files are requested from a signed endpoint on the partner's own address, which checks shareability at that moment and either streams the file or redirects to its announced upload host. Protected S3 files use the existing short-lived presigned URL.
  - SHA-256 is computed by the sender once per upload and cached. The stored `sha1` is not used: it is weak and is a random value for secure uploads.
  - `UploadCreator` performs the normal type and safety checks. The size limit is `community_links_upload_max_size_mb`, enforced while downloading.
  - A map from partner file to local upload prevents repeated copies and restores the original `upload://` reference when an edited post returns home.
- **Alternatives considered**: Downloading before applying (one slow file would block a topic); sending public file URLs (does not work for protected files).

### R12. Connecting accounts

- **Decision**: A browser flow with a final server-to-server step. The person starts on site A while signed in, approves on site B while signed in there, and returns to A in the **same session**. A then completes the connection with B over the signed channel. B activates only then.
  - The approval page names both accounts and explains that posts from the partner account will appear as theirs. It sends `X-Frame-Options: DENY` and uses a CSRF-protected POST.
  - Codes last 10 minutes, work once, and are bound to link, person and session.
  - Each side checks that its own account is not staff, suspended or a shadow, and checks again on every post.
- **Rationale**: The same-session return defeats an attacker who sends a victim an approval link for the attacker's own account. A hostile partner can still misuse an account whose owner connected it; that is inherent in the approval, so the page says it plainly and disconnecting is immediate.
- **Alternatives considered**: DiscourseConnect or User API keys (they prove one account to a client, not a two-sided pairing); email matching (rejected by the spec).

### R13. Stopping immediately

- **Decision**: `LinkGate` wraps each send and each apply. A worker registers as in flight in Redis, re-reads link, bridge and pause state from PostgreSQL, does the work, then leaves. Removal commits the new status, waits until in-flight work ends (normally milliseconds, limited to 30 seconds), cancels waiting rows and only then reports success.
- **Rationale**: A status flag alone leaves a gap for work that has already checked it. A database lock around `PostCreator` would hold a transaction across jobs and events that expect to run after commit.
- **Refusals**: Unknown, removed and never-linked senders all get the same `410 link_ended`, so nothing is revealed. The sender acts on it only over verified TLS or if signed; over plain HTTP it counts as a failed attempt.

### R14. Reconciliation

- **Decision**: Daily, each side sends its moderator list, and version numbers for topics changed in the last 48 hours. Differences trigger a resend or a visible failure. Final apply failures are reported to the sender with a generic code.
- **Rationale**: SC-003 requires exceptions to be visible, and a sender cannot see what the partner failed to apply.

### R15. Copied databases

- **Decision**: Each link stores our base URL at linking time. If it no longer matches `Discourse.base_url`, all sending and accepting stops and a problem check explains why.
- **Rationale**: A staging copy restored from production would otherwise send test posts to the real partner.

### R16. Metrics

- **Decision**: Daily aggregates in `community_links_daily_stats`, shown on the activity page and through `add_report`. Raw deliveries are deleted after 30 days. `register_stat` is not used because it publishes figures on `/about.json`.

## 3. Interpretations the product owner should confirm

| # | Question | Choice made | Effect |
|---|----------|-------------|--------|
| Q1 | FR-029 allows changes only from the author or a partner moderator. Wiki posts, TL4 users and edit-permission groups also edit posts at home | Followed literally: such edits are not sent alone and appear as an exception. The next permitted edit sends the current text, theirs included | Mirrored wiki posts may differ for a while |
| Q2 | Are a site's admins and global moderators "partner moderators"? | Yes; the list contains the category's moderation groups plus site staff | Otherwise normal staff actions would be refused by the partner |
| Q3 | Automatic actions, such as hiding a post after flags, have no person | A `site` actor may only withdraw, restore or change the status of items whose home is the sender. It can never edit text or affect our items | Needed for FR-026 |
| Q4 | Posts split or merged into another topic | They stop being shared; copies stay where they are. The new topic is not shared automatically, and posts merged into a shared topic from elsewhere are not shared | Avoids one site moving the other's originals |
| Q5 | A category bridged again after a link ended | Topics mirrored before are left out of backfill | Prevents duplicates and passing one partner's content to another |
| Q6 | Reply sent just before the partner sees that a topic closed | Refused and listed | Rare mismatch, visible to admins |
| Q7 | Duplicate titles, when the local site forbids them | Refused and listed, following "no other rule is waived" | Common titles may fail on strict sites |

These are in addition to the twelve PRD changes the spec already lists for review.

## 4. What building it showed

| Topic | Result |
|-------|--------|
| Identifiers | Our site uid is kept in the plugin store. Category uids are derived with HMAC per link, so no table is needed. The avatar digest is a hash of the upload's id and `sha1`, and says nothing about the person |
| Shadow protection (R7) | Stays on while the feature is off, and also covers single sign-on and external login records. Core's signup email token is deleted |
| Rotation (R2) | The side that starts keeps its one-time key, and the other keeps its last answer, so a lost answer is repeated safely. The site with the higher uid answers `busy` when both start |
| Removal notice (R13) | `link.removed` is acted on when it is received, not queued. The remover keeps its keys for up to 7 days for that one message, and signs a `410` only if the request itself was signed with those keys |
| Applying (R3) | Posts for different topics can deadlock in core's own counters. PostgreSQL stops one of them, and it is tried again at once, up to 5 times. A partner's reply holds core's lock for new posts of the topic until it is committed; without this a member who replied at the same moment got an error |
| Conflicts (R4) | A change that lost is `superseded`. It is no failure and is not reported |
| Mentions (R10) | "@name" for people who are not known, and "#tag" that is unknown or not visible to the bridged audience, are kept readable but broken with a word joiner so that core does not link them |
| Copied files (R11) | Copies are shared by all posts that use the file; a file that comes home restores our own upload |
| Partner moderators (R8) | They delete topics through the topic, as category moderators do. The list of deleted posts and the review filter by reporter stay closed to them |
| Moderator list (R8, R14) | Sent daily and when it has changed. Core reports a category as updated for every deleted topic, so the list is compared first |
| Stopped links | Topics created while a link waits for new keys are recorded and sent after re-linking |
| Offers | An offer for a category that has been bridged meanwhile is declined automatically. An excluded subcategory may have its own bridge |
| Terms | The digest shown on the review page covers the audiences as well, so that a change of audience asks for a new review. The digest both sites agree on covers the terms alone |
| Removed here | Remembered per post, so a partner cannot undo our deletion by withdrawing and restoring |
| Erasing a topic's author | Deleting the first post would take our members' replies with it, so only what the author wrote is erased |
| New subcategories | Always carry the link's handle in their name, and at most 50 are created per bridge. A name that changed only when taken would reveal hidden subcategories |
| Moderator changes (R14) | Sent only about people who are on the list or were until now. Otherwise partners would learn who was silenced or suspended |
| Too large a batch | Is built again with half the changes and passes the link gate again before each request. A request has 15 seconds after connecting, less than a removal waits |
| After linking | The inviting site waits 5 seconds before it sends, because its partner has no keys until it has read the last answer |
| Permissions changed before acceptance | The bridge starts paused, and backfill runs when somebody resumes it |
| Handles | Never given out twice, not even after a link was removed. Linking a former partner again needs a new handle |
