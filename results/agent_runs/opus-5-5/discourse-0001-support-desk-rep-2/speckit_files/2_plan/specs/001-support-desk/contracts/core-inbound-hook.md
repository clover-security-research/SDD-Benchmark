# Contract: Core inbound group-mail hook

**Owner**: core (`lib/email/receiver.rb`). It needs core review.
**Consumer**: `plugins/support-desk` through `register_modifier`.
**Rationale**: [research.md R-1](../research.md#r-1-inbound-extension-point-in-emailreceiver)

Core code and comments describe this hook by its mechanism only (CLAUDE.md). It must not name any plugin.

## Registration

```ruby
# plugin.rb
register_modifier(:email_receiver_group_post_target) do |target, context|
  next target unless SiteSetting.support_desk_enabled
  SupportDesk::Inbound::TargetResolver.call(context) || target
end
```

## Invocation points

1. **`Email::Receiver#create_group_post(group, user, body, elided)`**: core first computes its header-matched `post` (existing logic, lines ~1077–1109). It then calls the modifier before it creates any topic or reply.
2. **`Email::Receiver#process_destination`, `PostReplyKey` branch**: when the reply key's post belongs to a private message that has at least one allowed group, core calls the modifier with `reply_key_user` set. It does this before `create_reply`.

The initial value is always `nil`. If the modifier returns `nil`, core runs its existing code unchanged.

## Context (read-only, `Email::Receiver::GroupPostContext`)

| Field | Type | Notes |
|---|---|---|
| `receiver` | `Email::Receiver` | Exposed so the hook can call `find_or_create_user(email, display_name)`. It is a public wrapper and respects `enable_staged_users`. |
| `group` | `Group` | The destination group. For the reply-key path this is the topic's first allowed group that has `incoming_email`. |
| `user` | `User` | The resolved or staged sender (FR-008) |
| `mail` | `Mail::Message` | |
| `subject` | `String` | |
| `body` / `elided` | `String` | After core quote trimming (`select_body`) |
| `incoming_email` | `IncomingEmail` | |
| `header_matched_post` | `Post` or `nil` | The result of core's header match |
| `reply_key_user` | `User` or `nil` | Set only on the reply-key path |
| `authentication_verdict` | `:pass` / `:fail` / `:gray` | From `Email::AuthenticationResults#verdict`, with the authserv-id applied |
| `auto_generated?` / `bounce?` | `Boolean` | |
| `recipient_addresses` | `Array<String>` | The `From`, `To` and `CC` addresses, normalised and lower-cased |

## Return value (`Email::Receiver::GroupPostTarget`)

Exactly one `action`:

| action | Fields | Core behaviour |
|---|---|---|
| `:reply` | `topic`, `as_user` (optional, defaults to `user`), `raw` (optional body override), `skip_add_other_addresses` (bool), `post_opts` (hash merged into `create_reply`, e.g. `custom_fields`) | Calls `create_reply(topic:, user: as_user, raw: raw \|\| body, …)` with core's normal `via_email` and `raw_email` options |
| `:create_topic` | `as_user`, `raw`, `topic_opts` (merged into `create_topic`), `skip_add_other_addresses` | Calls the existing `create_topic(...)` with group PM options |
| `:enqueue_for_review` | `topic` (optional), `as_user`, `reason` (`:email_auth_res_enqueue`), `reviewable_by_group` | Calls `NewPostManager#enqueue` with `via_email: true` and `raw_email`. A `ReviewableQueuedPost` is created and no post is created. |
| `:handled` | — | Core creates no post and returns normally. `incoming_email` is still saved. Used for `#note` mail, which the hook turns into a plugin record. |

The hook may run its own side effects inside the receiver's transaction, such as creating ticket rows or notes. Core enqueues `PostJobsEnqueuer` and fires `:topic_created`/`:post_created` exactly as it does today for any post it creates.

## Guarantees core must keep (specs in `spec/lib/email/receiver_spec.rb`)

1. With no modifier registered, every existing receiver spec passes unchanged.
2. `:reply` to a topic the group isn't allowed on raises `Email::Receiver::InvalidPostAction`, as it does today.
3. `skip_add_other_addresses: true` means no `topic_allowed_users` rows are created from `To`/`CC`.
4. `:enqueue_for_review` never creates a `Post`, and the reviewable stores the full raw email.
5. Exceptions raised by the hook propagate like other receiver errors, and staged users created during the run are cleaned up (`delete_created_staged_users`).
