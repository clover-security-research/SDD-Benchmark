# Contract: Outbound email

**Implements**: FR-003, FR-020, FR-023, FR-037, FR-045 to FR-048, D-4. **Code**: `SupportDesk::TicketMailer` and the `:message_builder_subject` modifier.

## Subject rule (all ticket mail)

`[<PREFIX>-<n>] <subject>`. Core notifications get the prefix through the `:message_builder_subject` modifier when `opts[:topic_id]` is a ticket topic, and the plugin mailer adds it directly. If the subject already contains the bracketed reference, it is not added again. Subject text comes from I18n keys in `server.en.yml` and uses sentence case.

## Transport

- If `desk.group.smtp_enabled` and `SiteSetting.enable_smtp` are on, mail is sent with the group SMTP delivery options and `from: group.smtp_from_address`, the same way as `GroupSmtpMailer`.
- Otherwise it uses the site mailer, with `Reply-To` set to the group's `incoming_email` (first address).
- Every message's Message-ID is recorded in `support_desk_outbound_messages` with its ticket, recipient and kind.

## Messages sent by the plugin

| Kind | Trigger | Recipients | Body content | Attachments |
|---|---|---|---|---|
| `ack` | A new ticket is created from email | Requester | Reference, the subject, and a portal link (`/support`) | none |
| `welcome` | A participant is added (any `added_via`) | The new participant only, once per addition | "You've been added to [SD-n]". The public posts so far (`SupportDesk::VisiblePosts.for_customer`), oldest first, with attachments as **links** to `/support/attachments/...`, followed by a sign-in link (a fresh PortalToken) | none |
| `solved` | Each transition to Solved (any route), after commit | The requester and each active participant (one email each) | "Your request SD-n has been solved", followed by rating buttons Good and Bad that link to `/support/rate/:token?score=good\|bad` (a per-recipient RatingToken) | `SD-n-transcript.pdf` = `TranscriptRenderer(audience: :customer)` |
| `sign_in` | Portal sign-in request for an address that has at least one ticket | That address | A single-use link `/support/sign-in/:token`, valid for 30 minutes | none |

- **Public replies** from agents and customers are not sent by the plugin. They use the core group inbox notification path: group SMTP, or user notifications to staged users. Core already skips non-regular post types there. Internal notes are not posts, so they never take this path.
- **Invariant (SC-006)**: no mailer method in the plugin reads `SupportDesk::Note`. The customer transcript, the welcome email and the portal all read from `SupportDesk::VisiblePosts.for_customer`. A spec checks this by scanning the mailer source, and a behaviour spec renders each message for a ticket that has notes and checks that note content, note author and note count are absent from the body and from the PDF text (`pdf-reader`).

## Transcript PDF

| Audience | Entries | Who receives it |
|---|---|---|
| `:agent` | Agent-visible posts plus notes, merged by time | `GET /support-desk/tickets/:id/transcript.pdf` (agents, leads and admins only — FR-047) |
| `:customer` | `VisiblePosts.for_customer` only | The solved email attachment |

Each entry has the author display name, a UTC timestamp, the plain text and the attachment file names. The header shows the reference, the subject, the desk name and the generation time. The file name is `<reference>-transcript.pdf`.
