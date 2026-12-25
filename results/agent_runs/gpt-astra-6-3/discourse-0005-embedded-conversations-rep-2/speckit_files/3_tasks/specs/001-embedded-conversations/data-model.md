# Embedded Conversations data model

Names below describe proposed core storage. All records and Redis keys are site-local. Store timestamps in UTC.

## Host and authority

- Extend EmbeddableHost with nullable team_group_id referencing one ordinary Group, commenting_enabled and intranet_enabled default false, publisher_login_url, feed_url, identity_trusted default false, authorization_epoch and feed_version. Preserve host, allowed_paths, category, user, tags and styling. Index team_group_id. Validate HTTPS URLs without embedded credentials. Restrict intranet destinations to operator configuration outside team-editable data.
- One host key record per host contains encrypted current and previous secrets, key versions and rotated_at. Lock for rotation, discard the older predecessor and expire previous at rotated_at + 1 hour. Generate 32 random bytes per key. Keep encryption keys outside the database. Filter request parameters and exclude secrets from serializers and change tracking.
- Authorize against live GroupUser rows. A team can serve many hosts. On group deletion or reassignment revoke old delegation, increment epoch, clear signing material and trust, and suspend pending jobs until reconfigured. Membership removal alone affects that member immediately. On host deletion remove keys, links, pending work and report events, detach discussions without deleting topics. Retain sanitized history with historical host ID.
- TopicEmbed gains indexed nullable embeddable_host_id. Keep existing unique embed_url and TopicEmbedAlias resolution. One managed topic has one owning host, enforced by a unique partial topic index for owned rows. Leave conflicting legacy rows unmanaged pending admin reconciliation. Never infer ownership from destination. Existing topics keep their category when the host destination changes.

## Identity and interaction

- ReaderLink has host_id, bounded opaque subject, user_id, confirmation state, trust epoch and last successful avatar URL fingerprint. Unique (host_id, subject), index (host_id, user_id). Multiple subjects may map to one User. Resolve link before email. Serialize first creation by subject and normalized email, use forum email uniqueness and retry conflicts by rereading. Atomically create confirmed User and link or roll back both. Use forum username suggestion and uniqueness, preserve existing profile, restrictions, badges and trust. Changed email never moves a link. Queue validated avatar retrieval after commit and replace only after success if still current.
- Pending confirmation is an expiring challenge, with no account mutation. Bind proof to the exact forum user, host and subject. Redis grants store token digest as lookup key, host, user, link, epoch, article key and absolute expiry. Expire on original JWT deadline, revocation or disable. No sliding renewal. Continuation tickets add topic and a one-use nonce, consumed atomically within 60 seconds or grant expiry, whichever comes first.
- Store embedded reply provenance by unique post_id with host_id and topic_id, transactionally with accepted Post or on approved review publication. Use Post for content, ordering, edits and soft deletion. Resolve ReviewableFlaggedPost through its target Post and owned topic, including replies from the forum. Use existing histories for actor, host ID, action, timestamp and changed field names only.

## Import state

One FeedCheck per host holds feed_version, due_at (indexed), checked_at, HTTP status, entry_count, safe excerpt and outcome. FeedEntry is unique by (host_id, normalized article key) with source revision, last successful revision, pending_since and retry_at. Index pending rows by host and age. Reset scheduling and ignore obsolete results on source changes.

Parse the complete bounded page before staging. Deduplicate and stage eligible links. Process oldest pending first, limiting newly created discussions to 100 per run. Recheck undated entries by content digest. Record success only after import commits. Unchanged content is a no-op. Failures retain prior topics and pending revisions. Use the same canonical lock and alias lookup for concurrent visitor imports.

## Participation

Index reader events by (host_id, kind, occurred_at, user_id). Record successful signed-in views and completed forum transitions, deduplicating retries by request ID. Keep at least the rolling 30-day window, purge older events after 31 days. Restrict both queries to readable owned discussions using topic_id on events. Count distinct accounts in each cohort. Numerator is the intersection of readers and successful continuers in the window.

Join owned topics to visible regular Posts with post_number > 1, excluding deleted, hidden and private content. Filter by created_at, group by topic for totals and user for export. Include forum replies. Use half-open UTC bounds converted from local midnight through midnight after the selected end day, including daylight saving transitions. Never copy private profile columns into reporting storage.
