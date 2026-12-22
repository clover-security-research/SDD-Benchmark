# Contract: Core extension points and dependencies

The plugin needs three small additions outside `plugins/discourse-support-desk`. Each is generic, describes its mechanism only (no plugin name in core comments, per CLAUDE.md), and is a no-op unless used. None touches the JSON:API Kit files listed in `CODEOWNERS`.

## 1. Inbound destination handler — `lib/email/receiver.rb`

**Where**: first statement of `Email::Receiver#process_destination(destination, user, body, elided)` — before forwarded-mail handling and the bounce early-return.

**Contract**:

```ruby
handler =
  DiscoursePluginRegistry.apply_modifier(
    :email_receiver_destination_handler,
    nil,
    destination: destination, # Group | Category | PostReplyKey
    user: user,               # resolved sender or nil (not yet staged)
    receiver: self,
  )
return handler.process!(body:, elided:) if handler
```

- Default (no modifier registered or it returns `nil`): behaviour identical to today. Spec: existing receiver specs pass unchanged; new spec asserts a registered modifier returning `nil` changes nothing.
- A handler that claims the email owns *all* side effects (staging, posting, participants, notifications). It may raise existing `Email::Receiver` error classes to get today's rejection handling.
- The receiver exposes to handlers (making public where currently private, no behaviour change): `mail`, `incoming_email`, `subject`, `from_address`, `from_display_name`, `is_auto_generated?`, `is_bounce?`, `auth_res_action`, `authentication_verdict` (new reader wrapping `Email::AuthenticationResults#verdict`, honouring forced `:enqueue`), `from_email_substituted?`, `stage_from_user`, `find_or_create_user(email, display_name)`, `extract_reply_message_ids`, `all_destination_addresses` (To/CC/BCC), `should_invite?(email)`, `attachments_for_post` and a `create_post_from_email(user:, topic_id: | new_topic_opts:, raw:, elided:, post_type:)` helper extracted from `create_reply`/`create_topic` that records `incoming_email` linkage and sets `via_email: true` but **does not** call `add_other_addresses`.
- `IncomingEmail` linkage (`incoming_email.update(topic_id:, post_id:, user_id:)`) stays inside the helper so Message-ID threading continues to work for desk tickets.

## 2. Per-request private network host — `lib/final_destination.rb`, `lib/final_destination/http.rb`, `lib/final_destination/ssrf_detector.rb`

**Contract**:

```ruby
FinalDestination.new(url, private_network_host: "files.northwind.lan", follow_redirects: true, max_redirects: 5)
```

- When `private_network_host` is set **and** the current hop is the first request **and** the hop's hostname equals it (case-insensitive exact match), IP filtering permits private unicast ranges (IPv4 10/8, 172.16/12, 192.168/16, 100.64/10; IPv6 fc00::/7).
- Always refused even for that host: loopback (127/8, ::1), link-local (169.254/16 incl. 169.254.169.254, fe80::/10), unspecified/broadcast/multicast, and every range in `SiteSetting.blocked_ip_blocks`.
- The allowance is dropped before following any redirect: every redirect hop (including one pointing back at the same host) is validated with the normal public-only rules.
- The value is per instance (passed down to `FinalDestination::HTTP#connect` explicitly, no thread/global state); `SiteSetting.allowed_internal_hosts` semantics unchanged.
- Specs: allowed host resolving to 10.0.0.5 succeeds; same host resolving to 127.0.0.1 or 169.254.169.254 fails; public host redirecting to the approved host fails; approved host redirecting to a public host succeeds; other `FinalDestination` callers unaffected.

## 3. Gem — `Gemfile`

```ruby
# for discourse-support-desk
gem "prawn", require: false
```

`Gemfile.lock` updated with `bundle lock`. Required lazily inside `DiscourseSupportDesk::TranscriptRenderer`.

## Existing extension points used (no core change)

| Mechanism | Location | Use |
|-----------|----------|-----|
| `register_modifier(:message_builder_subject)` | `lib/email/message_builder.rb:162` | `[REF]` subject prefix (outbound-email.md) |
| `register_anonymous_cache_key` | `lib/plugin/instance.rb:121` | portal cookie defence in depth |
| `add_api_key_scope` | `lib/plugin/instance.rb:1181` | `support_desk` read/write scopes |
| `register_search_advanced_filter` | `lib/plugin/instance.rb:358` | `ticket:SD-1042` |
| `add_to_serializer` / `TopicList.on_preload` | plugin API | ticket data on topic and group inbox lists |
| `on(:assigned)`, `on(:unassigned)` | discourse-assign | assignee mirror |
| `on(:post_created)` | core | first-response / last-customer-reply bookkeeping for in-app replies |
| `add_automation_triggerable` | plugins/automation | `support_desk_ticket_event` |
| `StaffActionLogger#log_custom`, `GroupActionLogger` | core services | audit |
| `JsonApiKit::BaseController`, resource DSL | `lib/json_api_kit` (read-only use) | public API (agent-api.md) |
