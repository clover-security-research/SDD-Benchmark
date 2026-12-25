# Contract: Authorization

The rules every entry point must follow. `TeamAccount::Access` is the only place roles are decided; controllers, services, serializers and jobs ask it.

## Who can do what

"Writer" and "manager" mean an *eligible* person on an *operational* team, as defined in [data-model.md](../data-model.md#roles).

| Action | Writer | Manager | Staff, not on the team | Others |
|---|---|---|---|---|
| Create a topic or reply as the team, in a team category | ✅ held if reviewed | ✅ | ❌ | ❌ |
| Same, elsewhere or in a private message | ❌ | ❌ switch for messages | ❌ | ❌ |
| Load or edit a team post, in a team category | ✅ held if reviewed | ✅ | ❌ | ❌ |
| Same, in another topic they can see | ✅ held if reviewed | ✅ | ❌ | ❌ |
| Load or edit in the team's private messages | ❌ | ❌ switch first | ❌ | ❌ |
| Edit a locked team post as the team | ❌ unless staff | ❌ unless staff | ❌ | ❌ |
| Switch to the team | ❌ | ✅ | ❌ | ❌ |
| See and decide held submissions | own: see, withdraw | ✅ | ✅ | ❌ |
| Approve own submission | ❌ | ✅ | n/a | ❌ |
| See attribution | own posts | ✅ | ✅ | ❌ |
| See the Team tab on the group page | ✅ | ✅ | ✅ | ❌ |
| See and end switched sessions, see switch log | ❌ | ✅ | ✅ | ❌ |
| Change review setting | ❌ | ✅ | ✅ | ❌ |
| Change team categories | ❌ | ✅ if they can see and post there | ✅ same condition unless admin | ❌ |
| Convert or revert | ❌ | ❌ | admins only | ❌ |

After reversion, only staff can see attribution.

Two extra refusals apply to every action as the team: while impersonating someone, since attribution would name the wrong person; and when the current user is itself a team account.

## What a borrowed identity may do

For an acting person who is **not** staff:

- not admin or moderator; not in the `admins`, `moderators` or `staff` groups; no category moderation; trust level at most 3;
- edits and deletes only the team account's own posts and topics;
- cannot change membership or settings of any team-backed group;
- cannot create or change any credential.

`WriterGuardian` lifts this only in team categories, only outside private messages, and only for: seeing the category, creating a topic, replying in a topic.

For an acting person who **is** staff, moderator abilities apply only if the team account is a moderator. The team account is never an admin.

## Order of checks for a write

1. Authenticate the person's own credential.
2. Feature on; team active and usable.
3. Person eligible and in role, read from the database in this request.
4. Location allowed: team category, not a private message.
5. Team account may post there, or the post may be edited.
6. Review required? Hold and stop.
7. Site rules: `NewPostManager`, validators, rate limits, slow mode.
8. `TeamAccount::PublishGate` in `PostCreator` or `PostRevisor`.
9. Write the content and the attribution in one transaction.

A failure in steps 2–5 returns 403 and creates nothing. The client keeps the draft.

## Membership seams

Places that find groups by raw `user_id`, bypassing instance overrides. Each must exclude `user.withheld_group_ids`, which is empty for ordinary users.

| File | What it decides |
|---|---|
| `app/models/category.rb` – `scoped_to_permissions` | Category visibility |
| `app/models/topic.rb` – `PRIVATE_MESSAGES_SQL_GROUP`, `allowed_to_user`, `all_allowed_users`, `message_archived?` | Private message access. `all_allowed_users` also adds moderators on flagged messages and warnings |
| `app/models/group.rb` – `visible_groups`, `members_visible_groups`, `mentionable`, `messageable` | Group visibility |
| `lib/guardian.rb` – `can_see_group_members?`, `can_see_groups?`, `category_group_moderator_scope` | Groups and category moderation |
| `lib/guardian/group_guardian.rb` – `can_see_group_messages?` | Group inbox |
| `lib/topic_query.rb`, `lib/topic_query/private_message_lists.rb` | Message lists |
| `app/models/private_message_topic_tracking_state.rb`, `app/models/topic_tracking_state.rb` | Live counts |
| `app/models/tag.rb`, `app/models/user_action.rb` | Tags, activity stream |
| `app/queries/notification/feed.rb` – `visible_group_inbox` | Notifications |
| `app/controllers/presence_controller.rb` | Presence channels |
| `lib/post_creator.rb` – `ensure_in_allowed_users` | Message participants |

`config/initializers/004-message_bus.rb` uses `belonging_to_group_ids`, so it is covered by the override.

**Required test**: `spec/integration/team_account_leak_matrix_spec.rb` signs in as a non-staff manager switched to a moderator team account. It checks staff-only categories, the moderators' inbox, flagged messages, warnings, whispers, `/review`, `/admin`, user emails and IPs, other people's private messages, search, live channels and exports. A plugin or core change that adds a new seam should be added here.

## Where attribution may appear

Allowed: post and revision JSON for permitted human viewers, the review queue item, the Team tab, opted-in webhooks, staff reports.

Must be absent for everyone else in: topic, post, revision, user, activity, search, RSS and Markdown output; `last_editor` and draft conflict data; presence; MessageBus payloads; notifications to others; user archives; webhooks by default; HTML and preloaded JSON. `spec/integration/team_account_attribution_privacy_spec.rb` fetches each as an anonymous visitor and as a community member and asserts that neither the writer's username, name nor id is present.
