# Contract: Ticket lifecycle events

**Implements**: FR-052. **Code**: services trigger `DiscourseEvent` after commit. Workflow trigger nodes live in `plugins/support-desk/lib/discourse_workflows/nodes/ticket_*/v1.rb` and are registered only if `respond_to?(:register_discourse_workflows_node)`.

| DiscourseEvent | Args | Workflow node | Output contract |
|---|---|---|---|
| `:support_desk_ticket_created` | `ticket, actor:` | `trigger:support_desk_ticket_created` | `ticket_id, reference, desk_id, topic_id, requester_id, status, priority` |
| `:support_desk_ticket_status_changed` | `ticket, from:, to:, actor:` | `trigger:support_desk_ticket_status_changed` | adds `from_status, to_status, actor_kind` |
| `:support_desk_ticket_assigned` | `ticket, assignee:, actor:` | `trigger:support_desk_ticket_assigned` | adds `assignee_id` |
| `:support_desk_ticket_solved` | `ticket, actor:` | `trigger:support_desk_ticket_solved` | adds `solve_count` |
| `:support_desk_participant_added` | `ticket, user:, added_via:` | `trigger:support_desk_participant_added` | adds `user_id, added_via` |
| `:support_desk_participant_removed` | `ticket, user:, actor:` | `trigger:support_desk_participant_removed` | adds `user_id` |

Rules:
- Payloads never contain note content or notes counts.
- `actor_kind` is `user` or `system`. For SLA rules the payload also has `sla_rule_id`.
- Events fire only when `support_desk_enabled` is true.
- Node specs follow the `discourse-workflow-nodes` skill.
