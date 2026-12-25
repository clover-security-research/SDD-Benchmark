# Contract: Core Extension Points Required by the Plugin

The plugin needs two small, generic additions to core and one new dependency. None exists today (see [research R4, R8, R13](../research.md)). **Each is an open approval gate** (research, approvals A1–A3): the work must not be merged, and dependent plugin tasks must not start, until the named reviewers have agreed to the shape below. The shapes are proposals for that review, not settled API.

Core code and comments describe these by mechanism and do not name this plugin.

No change to the JSON:API Kit is proposed or permitted here (approval A4).

---

## E1. Group inbox handler (inbound email)

**Where**: `lib/email/receiver.rb`, at the point where a `Group` destination is processed; registration through `Plugin::Instance` / `DiscoursePluginRegistry`.

**Behaviour**

- A plugin registers a handler object. For a group destination, core asks each enabled plugin's handler `handles?(group)`. With no handler claiming the group, behaviour is exactly today's.
- When claimed, core passes a **context** and executes the **decision** returned, using its existing topic/reply creation code.

**Context (read-only unless stated)**

| Member | Meaning |
|---|---|
| `group` | Destination group |
| `sender` | User resolved from From (may be staged) |
| `from_email`, `subject`, `body`, `elided` | As core already computed them (body trimmed of quoted history) |
| `mail` | Parsed message, for To/CC and headers |
| `incoming_email` | The `IncomingEmail` record |
| `auto_generated?`, `bounce?` | Core's existing detection |
| `authentication_verdict` | `:pass`, `:gray` or `:fail` from core's existing `Authentication-Results` evaluation; `:gray` when the sender address was taken from a substitute header |
| `reply_key` | The `PostReplyKey` when the mail was addressed to a reply-key address, else nil |
| `header_matched_posts` | Posts core's existing message-id lookup would consider, **not** yet filtered by "addressed to user" |

**Decision** (one of)

| Decision | Core does |
|---|---|
| `new_topic(raw:, title:)` | Today's new group PM |
| `reply(post:, raw:, post_type:)` | Reply in that topic; `post_type` may be whisper |
| `hold(reason:)` | Creates no post and sends nothing; the handler has recorded the mail |
| `default` | Today's behaviour |

Options on `new_topic` / `reply`: `skip_other_addresses: true` (core does not invite To/CC addresses), `skip_auto_reply: true`.

**Invariants core keeps**: everything before the delegation point (screened and blocked senders, suspended/silenced users, recipient-count limit, size limits, spam handling, body selection, attachment rules, staged-user limit). A `:fail` verdict keeps today's `AuthenticationFailedError` path regardless of the handler.

**Specs (core)**: no handler → unchanged behaviour (existing receiver specs still pass untouched); handler decisions executed; `skip_other_addresses` honoured; a handler raising falls back to `hold`-like safe failure with the email kept for retry, never to posting.

## E2. Topic-aware whisper access

**Where**: `Guardian` (topic guardian), `Topic.visible_post_types`, `PostCreator`, `UserNotifications.get_context_posts`; a new modifier in `DiscoursePluginRegistry`.

**Behaviour**

- New check: *can this user see / create whispers in this topic?* = site-wide `whisperer?` **or** the result of a plugin modifier called with `(user, topic)`, default `false`.
- The modifier can only **add** access for a specific topic. It cannot remove a whisperer's access, and it is never consulted without a topic.
- When no plugin registers the modifier, behaviour is exactly today's.

**Call sites to switch to the topic-aware check** (they already have a topic in hand)

| Call site | Today |
|---|---|
| `Guardian#can_see_whispers?(topic)` | Ignores its argument |
| `Guardian#can_create_whisper?` → topic-aware variant used by post creation | `@user.whisperer?` |
| `Topic.visible_post_types(viewed_by)` as used by the topic view | `viewed_by&.whisperer?` |
| `PostCreator` reply-to-whisper inheritance | `acting_user&.whisperer?` |
| `UserNotifications.get_context_posts` | `user.whisperer?` |
| Post-level visibility in the post guardian / post serialisation for a single topic | site-wide |
| Whisper creation when `whispers_allowed_groups` is empty | Disabled site-wide; must work in topics where the modifier grants access |

**Call sites deliberately left site-wide** (list/tracking queries with no single topic): topic tracking state, unread counts based on `highest_staff_post_number`, topic-list serialisers, search and filter queries. Consequence: a user granted access by the modifier sees and is notified of whispers in that topic but list-level unread counts do not include them. This is accepted for v1.

**Safety property to test in core**: a user for whom the modifier returns `true` for topic A gets no whisper visibility in topic B, in search results, or in any list endpoint.

## E3. PDF generation dependency

**What**: add a pure-Ruby PDF generation gem (`prawn`) to the core `Gemfile` with `require: false`; loaded only by the plugin's transcript renderer.

**Why core**: bundled plugins in this repository do not declare their own gems.

**Constraints the plugin commits to**: text-only drawing; no image embedding; no network access during rendering; a bundled Unicode font inside the plugin.

**Review**: licence and supply-chain review of the gem and its transitive dependencies.

---

## Existing extension points used as they are (no change)

| Need | Existing mechanism |
|---|---|
| `[SD-n]` in outgoing subjects | `:message_builder_subject` modifier (options carry `topic_id`) |
| React to replies for status/SLA | `DiscourseEvent` `:post_created` |
| User lifecycle | `:user_anonymized`, `:user_destroyed`, `:user_suspended`, `:merging_users` events |
| API key scopes | `add_api_key_scope` |
| Admin audit | `StaffActionLogger#log_custom` |
| Group membership audit | `GroupActionLogger#log_add_user_to_group` |
| Outbound fetch protection | `FileHelper.download` / `FinalDestination`, `allowed_internal_hosts` (admin-only) |
| Rate limiting | `RateLimiter` |
| Programmatic API | JSON:API Kit public API (resources, base controller) — unchanged |
| Serializer additions for the agent UI | `add_to_serializer` |
