# Contract: Serialized Data, Events and Privacy

Attribution is absent unless a row below adds it. When not permitted, the key is **omitted**, not null.

## Serializer additions

| Serializer | Attribute | Visible to |
|---|---|---|
| `CurrentUserSerializer` | `team_accounts: [{id, user, role, category_ids, unread_count, group_name}]` | The person |
| `CurrentUserSerializer` | `team_session: {team_account_id, manager_username}` | A switched session |
| `TopicViewDetailsSerializer` | `team_author_ids`, `last_team_author_id` | A team member who may post here as the team |
| `PostSerializer` | `team_account_id`, `can_edit_as_team` | Members of that team |
| `PostSerializer`, `PostRevisionSerializer` | `team_written_by: {id, username, avatar_template}` or `{deleted: true}` | Managers and human staff |
| `PostSerializer` | `written_by_you: true` | The writer |
| `GroupShowSerializer` | `team_account_id` | Members and staff |
| `AdminDetailedUserSerializer` | `team_account`, `can_convert_to_team_account` | Admins |
| `UserHistorySerializer`, `BasicGroupHistorySerializer` | `team_session_manager` | Existing log viewers who are staff or managers of that team |
| `UserAuthTokenSerializer` | `opened_by` | Session list viewers |

`team_account_id` on a post is not shown to the community. Whether an account is shared is not secret, but no current screen needs it.

`WebHookPostSerializer` and serializers rendered with the system user's guardian omit all of these. Update the matching `Fields` interfaces and type tests in the same change (`CLAUDE.md`).

## Webhooks

Only when `include_team_attribution` is on for that hook, post, topic and reviewable payloads gain a top-level `team_written_by: {id, username}`. An admin sees a privacy warning next to the option.

## MessageBus

| Channel | Payload | Recipients |
|---|---|---|
| `/team-account-notifications/:id` | `{}` | `user_ids`: managers, and writers if the item is on the writer allowlist |
| `/team-account-session/:id` | `{ended: true}` | `user_ids`: the team user and the manager |
| `/topic/:id`, `/latest` and other existing channels | Unchanged; only team ids | Unchanged |

## Plugin events

`:post_created` and `:post_edited` receive the team user, as for any post. The writer is not passed. `:team_account_converted` and `:team_account_reverted` receive the `TeamAccount`.

## Privacy sweep

One spec publishes and edits a team post with a **public** member list, then requests each surface as anonymous, a community member and another writer. It asserts that the writer's id, username, name and avatar never appear:

post and topic JSON, HTML and crawler view, raw and Markdown endpoints, revisions, RSS, search, `/posts.json`, user activity for both accounts, notifications, email, MessageBus backlog, presence, user export, webhooks, group activity, nested topics, reviewables seen by a category moderator, embeds and oneboxes.
