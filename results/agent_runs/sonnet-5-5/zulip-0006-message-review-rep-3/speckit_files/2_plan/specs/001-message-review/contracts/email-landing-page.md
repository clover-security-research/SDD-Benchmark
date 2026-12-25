# Contract: one-click email landing page

Unauthenticated; URL: `/review/<action_key>/<action>/?r=<signed_role_token>`
where `<action>` ∈ `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.

| Rule | Requirement |
|---|---|
| GET never changes state; renders item and a confirmation form | FR-042, story 5.6 |
| POST with confirmation token changes state, first confirm wins | FR-044 |
| Capabilities come from signature (role = reviewer or sender), not params | FR-043 |
| Sender role: `view`, `withdraw` only | story 5.4 |
| Another reviewer's unexpired claim blocks email resolution; page shows holder | FR-044 |
| `approve_and_trust` honoured only when channel's group is auto-created or none | FR-047 |
| Non-pending item: final status only ("Already approved by the review team at 10:42"), no content | FR-045, story 5.2/5.3 |
| History records actor = review team, route = email | FR-046 |
| Response headers: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex`; key paths scrubbed from logs | FR-045 |
| Unknown/expired key: generic not-found, no enumeration signal | security |

## Emails

- Reviewer digest: subject "N messages waiting in #channel"; per item: channel, topic, sender, content as of sending, Approve/Reject/Open buttons (links per above). Max one per 10 min per reviewer, only while unclaimed items exist.
- Sender: "Your message to #channel is waiting for review", View + Withdraw; once per held message, 15 min after hold if sender offline.
- Push: "2 messages waiting in #help" — counts and channel names only.
