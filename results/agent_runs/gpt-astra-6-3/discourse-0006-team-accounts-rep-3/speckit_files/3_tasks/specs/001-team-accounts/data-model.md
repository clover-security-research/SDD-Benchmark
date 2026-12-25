# Team Accounts data model

All new identifiers are site-local. Use normal Rails timestamps and indexed references. Existing users need no backfill.

## Conversion interval

- team_accounts has id, user_id, group_id, converted_by_id, review_required (false), reverted_at and reverted_by_id. created_at starts the interval. Separate partial unique indexes on user_id and group_id where reverted_at is null enforce one live pair. Re-conversion creates a new interval.
- team_account_categories has unique (team_account_id, category_id). Require an explicit nonempty selection of existing categories at confirmation. Remove deleted categories from discovery. An empty remaining set hides the picker.
- GroupUser is authoritative. An owner is a manager, another member a writer. Require a personal principal distinct from the team. Preserve ordinary enrollment, domain rules, visibility, leaving and ownership policies.

Under the site conversion lock, reload the user and group, check the enabled flag, active count, uniqueness and confirmed settings. Accept ordinary real users including staff, exclude system identities and already linked accounts. Create a requested group inside the transaction. Preserve every profile attribute, membership, badge and post. Clear password, second factors, old email associations, recovery links, external login bindings and existing sessions and keys. Replace primary email atomically. Abort on conflicts. Record actor, team, time and changes via StaffActionLogger for conversion, reversion and review changes. Broadcast disconnects after commit.

Disabled sites retain active intervals and pending work. Block direct login for every active interval regardless of flag. On reversion lock the interval, cancel pending items, end switches and retire the interval. Replace group mail with a unique placeholder, leave credentials empty and require a new admin-supplied address for recovery. Never restore stale bindings. Keep historical attribution staff-only with content checks even after re-conversion.

## Contribution and review

- team_contributions has unique post_id, team_account_id, writer_id and published_at. Index (team_account_id, published_at, writer_id). Write before post events for all team creation paths including switched messages. Keep Post.user_id as team. Missing rows on older posts imply unknown origin.
- team_revision_actors has unique post_revision_id, team_account_id and editor_id. Store only when PostRevisor records a revision. Keep public revision identity as team. Never replace original credit. Respect core user deletion and anonymization without retaining copied names.
- ReviewableTeamPost uses Reviewable status, created_by_id for writer, created_at for submission, category/topic references and validated payload for title, raw, tags and reply destination. Add team_submissions with unique reviewable_id, team_account_id, decision_by_id, decided_at and unique nullable post_id. Index team_account_id and decided_at. Restrict writer fields in queue projections too.

Pending transitions once to approved, rejected or cancelled. Lock interval then submission in both approval and reversion. Validate current decision authority, active state, destination, team limits and content. Publish as team with the saved writer and current timestamp in the decision transaction. Roll back on failure, leaving pending. Emit reader events after commit. Repeated approval returns the same post. Opposing terminal decisions conflict.

## Sessions and notifications

team_switches links manager_id and team_account_id to exactly one user_auth_token_id or user_api_key_id, with method (web or Hub), created_at and ended_at. Unique partial indexes allow one open switch per credential. Follow token renewal without extending lifetime. End on return, removal, demotion, disablement, reversion, logout or expiry. Recheck eligibility on requests, subscription changes and push dispatch. Never revive ended grants.

Notification.user_id stays the team. Query eligible IDs with existing read state and descending ID pagination. Only update rows in that relation. Invalidate other eligible menus after commit. Keep personal counters separate.

## Report definitions

Group published forum rows by team user and UTC week. For each distinct writer count k, divide the sum of post counts for teams with k writers by all team posts that week. Show counts alongside shares. Use active reviewed intervals divided by all active intervals for review percentage. Calculate percentile_cont(0.5) of approved decision time minus submission time for decisions in range. Return no value for empty denominators or samples. Never group timing by manager.
