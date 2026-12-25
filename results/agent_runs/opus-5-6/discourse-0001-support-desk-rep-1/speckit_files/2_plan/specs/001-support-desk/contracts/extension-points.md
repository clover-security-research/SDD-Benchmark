# Contract: Extension Points

## New in core

Each defaults to today's behaviour, has a core spec, and is described by mechanism without naming the plugin.

| Modifier | File | Default | Meaning |
|---|---|---|---|
| `:email_receiver_message_handled` | `lib/email/receiver.rb`, `process_internal` | `false`; argument: receiver | true: the message is fully handled |
| `:email_receiver_create_bounce_whisper` | `lib/email/receiver.rb`, `handle_bounce` | `true`; argument: topic | false: do not post the bounce |
| `:post_alerter_group_smtp_enabled` | `app/services/post_alerter.rb`, `group_notifying_via_smtp` | `true`; argument: post | false: do not send group SMTP for this post |

`Email::Receiver#create_post` also accepts `skip_adding_recipients: true`. None of these files has a `CODEOWNERS` entry.

## Existing core features used

| Feature | Use |
|---|---|
| `:message_builder_subject` | reference in agents' notification subjects |
| `register_email_notification_filter` | stop core emails to customers on tickets |
| `register_search_advanced_filter` | search by reference |
| `register_problem_check` | sender verification warning |
| `add_api_key_scope` | read and write permissions |
| `NewPostManager.add_handler` | refuse human whispers on tickets |
| `Guardian.prepend`, `add_to_serializer` | access rules; ticket data for agents only |
| Events: `:topic_created`, `:post_created`, `:post_edited`, `:post_destroyed`, `:email_bounce`, `:assigned`, `:unassigned`, `:merging_users`, `:user_anonymized`, `:user_destroyed`, `:group_destroyed` | keep tickets in step |

## Workflow automation

Trigger node `support_desk_ticket_event`, registered only when `register_discourse_workflows_node` is available. It follows `.skills/discourse-workflow-nodes`.

| Output | Value |
|---|---|
| `event` | kind, as in `support_desk_events` |
| `internal` | true for notes and other agent-only events |
| `ticket` | `id`, `reference`, `status`, `priority`, `desk_id`, `url` |
| `topic`, `user`, `actor` | shared entity builders; `actor` is nullable |
| `note` | only for note events: `id`, `raw` |

The node has an "include internal events" option, off by default, so a workflow that emails customers does not receive notes unless its author asks for them.

The plugin raises `DiscourseEvent.trigger(:support_desk_ticket_event, event, acting_user:)` after commit. It sends no webhooks.
