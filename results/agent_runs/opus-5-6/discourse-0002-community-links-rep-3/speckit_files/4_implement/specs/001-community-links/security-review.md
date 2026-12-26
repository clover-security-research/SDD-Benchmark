# Security review: Community Links

**Status: not signed off.** An independent person has to review the feature and sign below before beta.

## How it was reviewed

An automated reviewer that had not written the code went through the plugin as a hostile partner, a partner moderator, a member and an outsider would, and reproduced each finding with a failing check. Every finding was then fixed and has a spec. It covered the trust model and FR-004–006, FR-023–039, FR-044, FR-057–060 and FR-065 (T139), and the whole feature for SC-007 to SC-010 (T203).

## Findings

All are fixed.

| # | Finding | Fix | Spec |
|---|---------|-----|------|
| 1 | A category that was restricted while the partner was deciding was shared on acceptance, backfill included | The audience is compared again on activation. If it is narrower, the bridge starts paused | `two_sites/bridging_spec.rb` |
| 2 | A connected member who later became staff here gave the partner staff powers | Powers are taken from a connected account only while the connection is usable | `hostile_partner/moderation_spec.rb` |
| 3 | A partner could restore posts and topics that our staff had deleted or hidden | We record who removed a post. Only a moderator of the bridge can bring back what we removed | `hostile_partner/moderation_spec.rb` |
| 4 | Partners heard about every member who was silenced or suspended | Only people on the partner's list of moderators, or leaving it, are announced | `lib/moderator_sync_spec.rb` |
| 5 | Partner moderators could see reporters in the explanation of a review score | Scores are left out for them | `lib/review_queue_access_spec.rb` |
| 6 | A batch that was split, or a slow request, could go on after the link was removed | The link is checked before every request, and requests end sooner than a removal waits | `lib/outgoing/batch_spec.rb` |
| 7 | A handshake that was held up could bring back a removed link or use a cancelled invitation | Both are locked and checked again when the link is activated | `lib/handshake_spec.rb` |
| 8 | Erasing a partner's topic destroyed our members' replies | Only the author's text, title, history and search entries are erased when others have replied | `hostile_partner/conversation_spec.rb` |
| 9 | Quotes in code, stray markers and labels could notify members by name, or form quotes and addresses that show hidden titles | Stray markers go first, inserted text cannot join its surroundings, and quoted people are filtered | `lib/incoming/reference_resolver_spec.rb`, `lib/incoming/notification_filter_spec.rb` |
| 10 | Names of hidden subcategories could be found by trying them | New subcategories always carry the link's handle, and their number is limited | `lib/bridged_tree_spec.rb` |
| 11 | "Delete with replies" by a partner moderator also deleted posts that were never shared | Each post is checked again when it is deleted | `lib/patches/patches_spec.rb` |

Also hardened: the partner's title is escaped in the dashboard warning, and backticks are removed from labels.

The label and address cases of finding 9, and old text staying in the search index in finding 8, were found while fixing and were not seen by the reviewer.

## Found sound

- Outgoing requests: address checks, DNS changes between check and use, redirects and TLS
- Signatures, replay, and mixing up sender and recipient
- Permissions and CSRF protection of our own pages
- Addresses and markup from the partner
- Remote accounts: no sign-in, email, keys or API access
- Strict checks of every message, and protected files

## Limits

- The fixes were checked by specs and by running the scenarios again. The reviewer has not looked at them.
- Frontend tests, and Redis locks that run out under heavy load, were not reviewed.
- No outside penetration test was made.
- SC-010 was not repeated under staging load.

## Independent sign-off

| | |
|---|---|
| Reviewer | |
| Date | |
| Version reviewed | |
| Decision and conditions | |
