# Contract: Core seams and automation events

## Core seams (minimal, inert without a registrant; named by mechanism)
1. `Email::Receiver`
   - modifier `:email_receiver_group_target_post` (target_post, group:, user:, mail:, subject:, authenticated:) → post
   - modifier `:email_receiver_group_post_options` (opts, group:, user:, mail:, authenticated:) → opts (post type, raw)
   - modifier `:email_receiver_allow_auto_generated` (bool, group:) → bool
   - event `:email_receiver_group_post_processed`
2. `PostGuardian`: modifier `:guardian_visible_post_types` (types, guardian:, topic:) → types, applied through `visible_post_types_for(topic)` (post checks, topic-scoped post filters and `TopicView`). Modifier blocks receive the keyword arguments as one trailing Hash.
3. `FinalDestination`: option `allowed_internal_hosts:` honoured per request and per redirect hop; global setting untouched.
Each seam needs a core spec proving unchanged behaviour with no registrant (SC-010).

## Automation events (FR-039; payloads exclude internal content)
`support_desk_ticket_created`, `support_desk_ticket_status_changed`, `support_desk_ticket_assigned`, `support_desk_ticket_solved`, `support_desk_participant_added`, `support_desk_participant_removed`, `support_desk_macro_applied`, `support_desk_rated`. Each is triggered with one Hash argument carrying `ticket_id`, `reference`, `desk_id`, `actor_id` (nil = system) and event-specific ids. Exposed as workflow triggers when `discourse-workflows` is enabled.
