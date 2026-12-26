# Contract: Outbound email

Every subject contains `[SD-1042]`. Customer-side emails go to one recipient each, re-check that the person is active when sent, and never read notes.

| Email | To | Transport | Contents | Trigger |
|---|---|---|---|---|
| Acknowledgement | requester | site mailer or group SMTP | reference; plain portal URL | new ticket from a customer; not for auto-replies, conversion or agent-opened tickets |
| Public reply | everyone on the customer side except the author | site mailer or group SMTP | reply text; attachments as portal links | public reply |
| Added | the new participant | **site mailer** | public replies so far, oldest first; sign-in link | participant becomes active |
| Solved | every active person | **site mailer** | customer transcript or portal link; Good and Bad links | each move to Solved |
| Sign-in link | the address on record | **site mailer** | link valid 30 minutes | support page |
| Release instructions | the agent's registered address | site mailer | link to the held message in Discourse; no quoted body | unverified agent email |
| Note or held-message notification | desk team members watching, assigned or mentioned | site mailer | text and a private `Reply-To` | note written, message held |
| Public reply, to agents | desk team | core notification | core content with the reference in the subject | core |

- Emails with a sign-in or rating link never use group SMTP, because core stores those bodies.
- `Reply-To` on customer emails is the group's incoming address.
- Automatic emails set `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`.
- Conversion creates no deliveries.
- A rejected delivery or a bounce creates a system note.
