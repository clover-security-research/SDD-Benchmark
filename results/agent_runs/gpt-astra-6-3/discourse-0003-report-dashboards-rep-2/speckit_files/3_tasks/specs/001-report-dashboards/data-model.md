# Dashboard data model

All new records are site-local, timestamped and prefixed with data_explorer_. Use database uniqueness and transactional locks for competing writes. Existing Group, GroupUser, User, Query and QueryGroup remain authoritative.

## Configuration

- **Dashboard** has unique group_id and lock_version. Derive title from group name. Materialize on first mutation. A disabled site or missing last destination report suspends reads, refresh and distribution without deleting configuration.
- **Designation** has unique (group_id, user_id), granted_by_id and granted_at. Require current membership. Only owners or admins mutate designations. Evaluate admin, owner and delegated roles as a union.
- **Tile** belongs to dashboard and creator. Store query_id, source_group_id, original query_group_id, title, visualization, values JSONB, x, y, width, height, revision, last_manual_at and retired_at. Preserve grant identity even after deletion without a blocking foreign key. Require trimmed title length 1–120, declared values and allowed display enums. Validate the complete layout under dashboard lock. Enforce limits on additions and replacement, allow edits and removals above lowered limits.
- **Snapshot** keyed by tile stores revision, query definition digest, attempt generation, state, last_success_at, column types, row count and small preview. Separate full ordered row chunks by (tile, generation, ordinal). Preserve the runner's allowed result set for CSV independently of display truncation. Never persist creator-expanded related records.

## Freshness and withdrawal

New or edited tiles become pending and enqueue after commit. A content edit assigns the editor and revalidates the source. Layout-only changes preserve creator and result. Query changes invalidate by digest immediately and enqueue impacted tiles. Revalidate parameters against changed declarations. Failed attempts show unavailable with previous success time only. An eligible periodic refresh can display the last valid success while running.

Every 15 minutes claim never-refreshed then oldest successes older than 15 minutes, with stable ID ties, attempt backoff for failures and overflow retained for subsequent intervals. Index state and success time. Spread up to 200 claims across the interval. Atomically reserve manual requests using server time per tile across managers. Coalesce active jobs with expiring leases. Execute outside the lock. Lock again and compare generation, revision, digest and live policy before swapping snapshots. Discard obsolete completions.

Require current destination management and source access for creator, exact grant and live query on every use. Losing either blocks the tile until authorized editing. Persist invalidation on role loss to prevent resurrection on rejoin. Revoke publications and terminate team subscriptions of actors losing their final management role. Membership removal deletes delegation and ends personal and account deliveries. Handle bulk removal paths explicitly. Retiring tiles terminates their publications and subscriptions permanently. Dashboard subscriptions resolve current tiles at dispatch.

## Distribution

- **Subscription** holds dashboard_id, optional tile_id scoped to dashboard, creator_id, personal/team kind, cadence, weekday or day of month, local time, IANA zone, format, skip_empty and ended_at. Personal requires creator membership and a single self recipient. Colleague additions require team authority.
- **Recipient** has subscription_id, user_id or normalized email, added_by recipient or user, time/zone/format overrides, token digest, encrypted recoverable token for repeated mailings, state and next_due_at UTC. Unique active identity per subscription including paused rows. Resolve equivalent UserEmail addresses before insert and send. Lock subscription to enforce cap including paused recipients. Convert eligible newly registered addresses to PM only, suppress ineligible or duplicate identities. Active ↔ paused, either → ended destroys control access. Resume schedules the next future slot.
- **Occurrence** unique on (recipient_id, scheduled local date) stores intended UTC instant, status, channel, receipt ID and timestamps. Index active next_due_at. Monthly defaults to day one, clamp missing dates to month end. Advance nonexistent times to first valid minute and choose first repeated instant. Claim once, wait for all current results to be successful and at most 15 minutes old, retry incomplete packs next tick. Recheck authority, order and versions at handoff. Record skipped, cancelled, sent or uncertain outcomes. Link PM topic or email log and private CSV files to occurrence. Never automatically resend uncertain handoffs.
- **Share** stores tile_id, creator_id, unique random token digest, optional expires_at, revoked_at and atomic view count. **Embed permission** unique per tile stores enabling user and enabled_at. Disable or revoke independently. New grants never reactivate revoked records.

## Transfer and measurement

**Approval** stores destination group, admin, canonical definition JSON, digest and revoked_at. Match exact content as well as digest. Lock approval and group during confirmation, serialize identical imports by definition and recheck local matches before creation. Roll back query, grant, tag, layout and history together on failure.

**Events** store group, tile/query IDs where relevant, viewer ID for authenticated views, kind, elapsed milliseconds and timestamp indexed by group and time. Aggregate weekly distinct viewers, tile impressions, manual runs and latency percentiles. Exclude secrets, SQL, parameters, addresses and result rows from events and history.
