# Contract: Changes outside the plugin

Everything else lives in `plugins/discourse-support-desk`. These changes are generic: core must not name the plugin or its features. None touches a path owned in `CODEOWNERS`.

| # | File | Change |
|---|---|---|
| 1 | `lib/discourse_plugin_registry.rb`, `lib/plugin/instance.rb` | Filtered register `incoming_email_handlers` and `register_incoming_email_handler(&block)` |
| 2 | `lib/email/receiver.rb` | Call the handlers (below); add readers for `from_user`, `from_display_name` and `from_email_substituted` |
| 3 | `app/services/post_alerter.rb` | Modifier `:post_alerter_notify_via_group_smtp` on the result of `group_notifying_via_smtp`, with `post` |
| 4 | `app/models/group.rb`, `app/mailers/group_smtp_mailer.rb` | Move the inline SMTP options to `Group#smtp_delivery_options`; no behaviour change |
| 5 | `config/nginx.sample.conf` | Location for desk file routes using `X-Accel-Redirect`, with no public cache headers |
| 6 | `Gemfile`, `Gemfile.lock` | `prawn`, `require: false` |
| 7 | `.gitignore`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `tsconfig.json`, `config/official_plugins.json`, `translator.yml`, `.github/labeler.yml` | Register the bundled plugin |

## Incoming email handler

```ruby
register_incoming_email_handler do |receiver|
  # returns true when the email has been fully handled, otherwise false
end
```

- Called once per email, inside the existing `message_id` mutex, after `IncomingEmail` is created and after the checks for sender, screened address, archived site, recipient count and empty body.
- Called **before** the auto-generated, unsubscribe, related-post and destination steps.
- `true` stops processing without an error. `false` leaves behaviour exactly as today.
- An exception follows the existing failure path. A handler raises `Email::Receiver::AuthenticationFailedError` to send mail to the existing rejected list without replying to the sender.
- With no enabled handler, results must be unchanged. The existing `spec/lib/email/receiver_spec.rb` must pass unmodified.

## JSON:API Kit

**No change.** The plugin only uses the Kit's existing API. A gap found later is escalated as described in [research.md R13](../research.md#r13-api).

## Plugin overrides of core behaviour

Applied with `reloadable_patch` and active only when the setting is on and the topic is a ticket:

| Target | Behaviour on ticket topics |
|---|---|
| `Guardian#can_invite_to?`, `#can_remove_allowed_users?`, `#can_convert_topic?` | false |
| `Guardian#can_view_raw_email?` | desk team only |
| `PostCreator#create` with a whisper | writes a note instead, returns nil |
