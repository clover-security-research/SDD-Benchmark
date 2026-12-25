# Contract: events and workflows

Events fire after commit. The last argument is always `acting_user:`; for SLA rules it is the system user, and `sla_rule:` is also given.

| `DiscourseEvent` | Arguments | Workflow trigger |
|---|---|---|
| `:support_desk_ticket_created` | `ticket` | `trigger:support_ticket_created` |
| `:support_desk_ticket_status_changed` | `ticket, from, to` | `trigger:support_ticket_status_changed` |
| `:support_desk_ticket_assigned` | `ticket, assignee` | `trigger:support_ticket_assigned` |
| `:support_desk_ticket_replied` | `ticket, post, sender_kind` | `trigger:support_ticket_replied` |
| `:support_desk_ticket_sla_breached` | `ticket` | `trigger:support_ticket_sla_breached` |
| `:support_desk_ticket_rated` | `ticket, rating` | `trigger:support_ticket_rated` |

- Nodes are registered with `register_discourse_workflows_node` behind `respond_to?`, and follow the `discourse-workflow-nodes` skill: entity serializers, `actor` in output, a declared output schema and `match_node_output_schema` specs.
- Output holds `ticket` (id, reference, status, priority, desk, URL), `topic`, `actor`, and `post` for replies.
- There is no trigger for notes or held messages, and no payload mentions them. A workflow can send data anywhere, so agent-only content stays out (FR-029).
- The plugin defines no webhook events (FR-069).
