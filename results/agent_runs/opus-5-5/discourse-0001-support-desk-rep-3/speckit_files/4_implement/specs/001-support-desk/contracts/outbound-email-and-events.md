# Contract: Outbound email, transcripts and lifecycle events

**Feature**: `001-support-desk` | Related: research R14, R15, R19; FR-003, FR-016, FR-019, FR-038–FR-041, FR-047, FR-049

## Subject rule (FR-003)

The `:message_builder_subject` modifier applies to every email built by `Email::MessageBuilder` with an `opts[:topic_id]` that belongs to a non-deleted desk ticket:

```text
subject' = subject.include?("[#{ref}]") ? subject : "[#{ref}] #{subject}"
```

This covers core notifications (`UserNotifications` PM replies to staged and real users), group SMTP replies (`GroupSmtpMailer`) and every plugin mail below.

## Plugin mails (`DiscourseSupportDesk::DeskMailer`, `ActionMailer::Base` + `build_email`)

All strings live in `config/locales/server.en.yml` under `discourse_support_desk.emails.*` and use placeholders (FR-049). From and Reply-To use the desk group's address (`group.email_username` / SMTP settings when enabled, otherwise the site's reply-by-email address with a reply key for the recipient). That keeps replies routed to the ticket.

| Mail | Trigger (job) | Recipients | Content rules |
|---|---|---|---|
| Acknowledgement | ticket created from email (`SendAcknowledgement`) | requester | `[SD-1042] <original subject>`. Never for auto-replies or bounces (FR-014) |
| Welcome | participant added (`SendParticipantWelcome`, guarded by `welcomed_at`) | the new participant | subject `You've been added to [SD-1042]` (translatable). Public replies oldest first, cooked HTML, attachments as **links**, and a portal sign-in link (single-use token, valid 30 minutes) to `/support`. Built from `post_type = regular` only (FR-016, FR-019) |
| Solved | transition into `solved` (`SendSolvedEmail`, enqueued after commit, once per transition) | requester + current participants, one email each | subject `Your request [SD-1042] has been solved`. Attaches `SD-1042-transcript.pdf` (customer audience, rendered **once** per transition and reused). Good/Bad links with a per-recipient CSAT token (FR-038, FR-040) |
| Portal sign-in | `/support` request (`SendPortalSignInLink`) | the address entered | link `/support/sign-in/:token`. States the 30-minute validity. No ticket details |

Every plugin mail is skipped for suspended or anonymised users, and for users whose `email_level` is `never`.

## Transcript renderer (FR-039)

`DiscourseSupportDesk::TranscriptRenderer.new(ticket, audience:).render → String (PDF bytes)`

| Audience | Posts included | Downloadable by |
|---|---|---|
| `:customer` | `post_type = regular`, not deleted, not hidden | attached to solved emails only |
| `:agent` | `regular` + `whisper` (internal notes and agent-only system notes), not deleted | agents, leads and admins via `GET /support-desk/tickets/:id/transcript.pdf` |

Layout (identical for both): a header with desk portal title, reference, subject, requester name, status and generation time (UTC), then one block per post, oldest first: author display name, timestamp (UTC), text from `post.raw` → plain text with links kept, and attachment file names. Notes are labelled "Internal note" (agent audience only). No embedded images or files.

## Lifecycle events (FR-047)

`DiscourseEvent.trigger(name, payload)`. Payloads are plain hashes of ids and enums, **never** note or post text.

| Event | Payload |
|---|---|
| `:support_desk_ticket_created` | `{ ticket_id, desk_id, topic_id, reference, requester_id, source: "email"\|"conversion"\|"closed_followup" }` |
| `:support_desk_ticket_updated` | `{ ticket_id, desk_id, actor_id, changes: { status?: [from,to], priority?: [from,to], assignee_id?: [from,to] } }` |
| `:support_desk_ticket_solved` | `{ ticket_id, desk_id, actor_id, via: "ui"\|"email"\|"macro"\|"sla_rule"\|"portal"\|"api" }` |
| `:support_desk_ticket_reopened` | `{ ticket_id, desk_id, actor_id }` |
| `:support_desk_ticket_closed` | `{ ticket_id, desk_id, actor_id }` |
| `:support_desk_participant_added` / `_removed` | `{ ticket_id, desk_id, user_id, actor_id, via }` |
| `:support_desk_note_added` | `{ ticket_id, desk_id, post_id, actor_id }` |
| `:support_desk_macro_applied` | `{ ticket_id, desk_id, macro_id, actor_id, via, results: [{type,status}] }` |
| `:support_desk_csat_recorded` | `{ ticket_id, desk_id, rating, rated_by_id }` (comment excluded) |

When `discourse-workflows` is installed, trigger nodes for created, updated, solved and CSAT recorded are registered with `register_discourse_workflows_node`, with output schemas mirroring the payloads above (follow `.skills/discourse-workflow-nodes`).
