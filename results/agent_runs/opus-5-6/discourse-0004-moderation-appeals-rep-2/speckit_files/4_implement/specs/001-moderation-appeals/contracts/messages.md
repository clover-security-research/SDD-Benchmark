# Contract: Messages, emails and notifications

Background: [research R4, R6 and R7](../research.md).

## Rules for everything sent to a party

- Signed by `Dsa::Signature`: "The <site> moderation team", or "<Category> moderation team" if that team has at least three members.
- Never contains a moderator, reviewer or flagger name, internal note, or the text of a reply.
- Subject, headers, reply address and file names follow the same rule. Replies by email are not accepted, and the text says so.
- Access codes never appear in job arguments, logs or stored messages.
- Members get their own language. Accountless parties get the one recorded from their browser, otherwise the site default.

## Decision messages

Sent when a decision is recorded and appeals are on:

| Decision | On-site message | Email |
|---|---|---|
| Post hidden, removed or rejected | Existing text + appeal block | Existing text + full appeal block |
| Silenced | Existing text + appeal block | Existing text + full appeal block |
| Suspended | – | Existing email + full appeal block |
| Account deleted | – | Existing email + full appeal block |
| Recorded without a message today | `moderation_decision_recorded` + appeal block | Same + full appeal block |

| Item | Appeal block (on-site) | Full appeal block (email) |
|---|---|---|
| Case reference | Yes | Yes |
| Last day to appeal | Yes | Yes |
| Link | Case link | Private link with code in the fragment |
| Typed access code | Says where to find it | Yes |
| Advice on whom to share it with | – | Yes |

If no case is found for the recipient when sending, `system_messages.moderation_appeal_instructions` is used as today, or nothing when no address is configured.

## Other emails

| Template | To | When |
|---|---|---|
| `dsa_notice_outcome` | Submitter | Notice closed. "No action" includes the full appeal block; "Action taken" gives the references and link |
| `dsa_case_verification` | Address entered | Code requested. States purpose and expiry |
| `dsa_case_representative_joined` | Represented party | Someone joins for them |
| `dsa_case_new_reply` | Accountless parties | At most hourly per case and party. Link only |
| `dsa_case_outcome` | Accountless parties; also affected members who are suspended or deleted | Decision recorded. Includes the reason |
| `dsa_case_restriction_lifted` | Affected member | Suspension ended by an outcome |

`dsa_case_outcome` says that the outcome "will be applied". Only the case page says "Outcome applied", once it is true.

## Member notifications

One new notification type, `moderation_appeal` (id 46), with `data.event` of `reply`, `decided`, `representative_joined`, `assigned` or `new_appeal`. It shows a generic icon and the case reference, never an acting user. `new_appeal` goes to eligible members of the routed team, `assigned` to the reviewer.

## Admin alerts

Raised as admin problem notices with inline or scheduled checks: no eligible reviewer; outcome not applied after 24 hours; appeal email configured while appeals are off (a suggestion).

## Logs

| Record | Staff action log | Case history |
|---|---|---|
| Decided, applied, reassigned | Yes | Yes |
| Filed, joined, removed, evidence, assigned | – | Yes |
