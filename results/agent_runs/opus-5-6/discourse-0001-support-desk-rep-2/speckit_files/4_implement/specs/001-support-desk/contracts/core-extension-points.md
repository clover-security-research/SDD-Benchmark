# Contract: changes outside the plugin

Each is generic, does nothing without a plugin using it, names no plugin in code or comments, and has its own core spec. With Support Desk disabled, behaviour is unchanged (FR-068, SC-011).

| # | File | Change | Needed for |
|---|---|---|---|
| X1 | `lib/email/receiver.rb`, `lib/discourse_plugin_registry.rb`, `lib/plugin/instance.rb` | Inbound email handler registry | FR-011 to FR-024 |
| X2 | `app/services/post_alerter.rb` | Modifier in `group_notifying_via_smtp` | FR-025, FR-049 |
| X3 | `lib/upload_creator.rb` | `unguessable: true` option | FR-056 |
| X4 | `app/jobs/scheduled/clean_up_unused_staged_users.rb` | Modifier on the user scope | Participants without posts |
| X5 | `plugins/discourse-assign/lib/assigner.rb` | Modifier around its small action posts | FR-029 |
| X6 | `Gemfile`, `Gemfile.lock` | Add `prawn`, `require: false` | FR-057 to FR-059 |
| X7 | `.gitignore`, `config/official_plugins.json`, `translator.yml`, `.github/labeler.yml`, `tsconfig.json`, `pnpm-workspace.yaml` | Register the bundled plugin | – |

## X1. Inbound email handlers

```ruby
# Plugin API
register_inbound_email_handler(handler) # responds to .claims?(receiver) and .process(receiver)
```

- Called in `Email::Receiver#process_internal` after the bounce, missing sender, reply-address, screening, archive and recipient-count checks, and before the auto-generated check, subscription commands and routing.
- The first enabled handler whose `claims?` returns true processes the email. Its return value (a `Post` or `nil`) becomes the receiver's result, and core routing does not run.
- Exceptions are handled as today: recorded on `IncomingEmail`, staged users cleaned up, `Email::Processor` decides on a rejection.
- `from_user` and `from_email_substituted` gain readers. Everything else a handler needs is already public.

## X2, X4, X5. Modifiers

| Modifier | Value | Arguments | Desk returns |
|---|---|---|---|
| `:post_alerter_group_for_smtp` | group or nil | `post` | `nil` on ticket topics |
| `:unused_staged_users_scope` | relation | – | Excludes anyone on a ticket |
| `:assign_create_small_action_post` | boolean | `topic` | `false` on ticket topics |

## X3. Unguessable uploads

`UploadCreator.new(file, name, unguessable: true)` uses the existing random-hash branch and skips the duplicate lookup, whatever `secure_uploads` is set to. Type and size validation are unchanged.

## Not changed

- **JSON:API Kit** (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` and its specs). Owned by @Flink. The plugin uses its public API only; see [json-api.md](./json-api.md).
- **Whispers**: `Guardian#can_see_whispers?`, `Topic.visible_post_types`, `whispers_allowed_groups`.
- **SSRF**: `FinalDestination::SSRFDetector` and `allowed_internal_hosts`.
- **`lib/service/`** and **`ui-kit/`**: used as they are.
