# Contract: Notification Bot messages

All import notifications are direct messages from Notification Bot (`settings.NOTIFICATION_BOT`),
sent with `internal_send_private_message` (`zerver/actions/message_send.py`). They use the
Zulip message format, with links to the organization settings page.

Recipients are the import manager and every organization owner, except where a row says
otherwise.

| Event | Recipients | Required content | Spec |
|-------|-----------|------------------|------|
| Approval requested (import manager is not an owner) | All owners | Preview summary: channels to create and merge, people matched and new, estimated message count, files, date range, previous-import flag; Approve and Decline links | FR-012, FR-009, FR-011 |
| Preview ready | Import manager | Link to the preview | FR-008 |
| Preview failed | Import manager | Reason and phase | FR-042 |
| Completed | Import manager and all owners | Channels created and merged; accounts created and matched; messages and files imported; files that could not be downloaded, each with its reason; people without an email, listed by name | FR-041, FR-039, spec edge case |
| Failed | Import manager and all owners | Failure and the phase where it occurred; that the run can be restarted by an owner | FR-042, FR-044 |

Rules:

- The completion message is the only automatic announcement. No message is sent to a whole
  channel or to the organization (FR-043).
- Imported messages are never mentioned in these notifications, and the notifications do not
  add imported messages to any user's mentions (SC-005).
- The Approve and Decline links carry a single-use token bound to the import and to one owner.
  They do not reveal the archive or the source credentials.
- A declined or cancelled import sends no completion message.
- Notification text does not include source credentials, archive links with signatures or
  tokens, or file contents.
