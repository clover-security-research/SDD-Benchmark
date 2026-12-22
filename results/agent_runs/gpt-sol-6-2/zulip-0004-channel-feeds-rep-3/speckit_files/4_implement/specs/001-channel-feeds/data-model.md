# Data Model: Channel Feeds

## Channel feed subscription

A realm owns each subscription. A stable primary key preserves seen history across edits and moves. A creator attribution references the original user and carries no execution authority. The destination is a channel in the same realm plus a topic template. Store name, source host, safe address projection, protected source settings, auth method, company-network flag and interval (5, 15, 30 or 60 minutes, default 15). Store schedule, generation, worker lease/expiry, source validators, last checked status, failure count, first failure time and notice message ID. Index active due rows by next fetch time.

Use a versioned encrypted payload for the complete saved address where confidential and all auth material. Validators are scoped to the effective source and credential configuration and handled as confidential. An omitted confidential field preserves the stored value. Explicit clearing or incompatible method changes require a valid resulting configuration. Normalize the address, validate templates against supported placeholders and Zulip topic length rules, and validate the expanded topic before posting.

| Transition | Durable effects |
| --- | --- |
| Save | Fetch first, then create active subscription and commit initial posts plus all seen identities. A failed save leaves no subscription or posts. |
| Successful poll, including source 304 | Reset failure streak, schedule next check, commit accepted permanent address change and eligible posts. |
| Failed poll | Advance failure count and timestamp, issue one notice at three, update it and auto-pause after seven continuous days. Notice topic expands author with feed-name fallback. |
| Pause / resume | Invalidate outstanding work. Resume schedules a fresh check and resets failure tracking. |
| Edit | Preserve ID, creator and seen rows. Increment generation and reset validators on source/auth/network change. Recheck new destination and Feed Bot placement for moves. |
| Delete | Stop schedule and remove subscription state and seen rows. Previously posted Zulip messages retain their normal lifecycle. |
| Import | Create with fresh history. Required local configuration keeps the entry paused. First successful activation uses the initial-send allowance. |

Finalize an eligible poll only after locking its subscription and checking its generation and lease token. Source fetch and parsing happen before the lock. If a notice message was deleted, tolerate the missing reference without retrying the threshold post indefinitely.

## Seen feed item

Store subscription foreign key, canonical source identity, first seen time and optional sent message reference. Enforce uniqueness on subscription and canonical identity. Normalize GUID or ID into a shared identity namespace across source formats, with item link as fallback. Skip identity-less items. Store identities even when the initial catch-up or scheduled cap suppresses their individual messages. Message deletion clears the optional reference and preserves deduplication.

## Feed link and topic reference

A link stores a unique opaque token digest, realm, format, canonical narrow, scope, creation time and, for personal scope, user ID and issued generation. Account deactivation and reset atomically advance the user's generation. Reactivation retains the new generation.

Store channel IDs and relational references to canonical topic locators keyed by channel and Zulip-normalized topic. Update references transactionally on full rename or move. Repoint references on merge. Keep references to the original topic on selected-message edits. Determine completeness from the explicit full-topic operation or the actual remaining original messages, since actor-relative visibility is insufficient. Preserve operand semantics for searches and update structured channel/topic operands where continuity applies. Archives and settings changes affect normal query results and preserve authority.

Rendered cache entries are disposable. Key by realm, personal user or anonymous scope, canonical view, format and authorized message selection with revision information. Store only serialized content, ETag and bounded lifetime. Changes to the eligible set force a new result even within the reuse window.

## Feed transfer entry

An OPML entry contains a display name, safe source address if portable, destination channel name, topic, interval, authentication method and markers for settings to restore. It carries no realm IDs, actor authority, secret values, link tokens, validators or seen items. Import produces per-entry outcomes and maps channel names case-insensitively with a same-realm fallback. A portable address that omits confidential information needed to fetch is marked for local re-entry.
