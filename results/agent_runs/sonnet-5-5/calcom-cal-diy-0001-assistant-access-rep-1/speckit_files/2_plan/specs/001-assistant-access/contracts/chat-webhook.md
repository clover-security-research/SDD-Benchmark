# Contract: outbound chat messages

Delivery: `POST <saved URL>`, `Content-Type: application/json`, one request per assistant per event. Timeout 10 s, ≤ 3 redirects (each hop re-validated), response body read up to 64 KB. Attempts: 3 over ≈ 10 min with exponential backoff; the outcome (status, latency, delegationId, attempt) is logged without the URL.

## Common message content (FR-030)

Principal name · event type · start–end in the **principal's** time zone · attendee name and email · answers to booking questions flagged "show in notifications" · links: Reschedule, Cancel (the booking's manage pages) · for requests needing confirmation: Accept and Decline links to `/assistant-access/chat-action/<token>`.

Events: `NEW_REQUEST`, `CANCELLATION`, `RESCHEDULE` (per the assistant's toggles).

## Per-format body

| Kind | Body shape |
|---|---|
| `SLACK` | `{ text, blocks: [section(mrkdwn, escaped), fields, actions(buttons url=…)] }` |
| `GOOGLE_CHAT` | `{ text, cardsV2: [{ card: { header, sections[ textParagraph(plain), buttonList ] } }] }` |
| `MS_TEAMS` | Adaptive Card message `{ type: "message", attachments: [{ contentType: "application/vnd.microsoft.card.adaptive", content: {…, actions: [Action.OpenUrl] } }] }` |
| `MATTERMOST` | `{ text (markdown, escaped), attachments: [{ actions/links }] }` |
| `ROCKET_CHAT` | `{ text, attachments: [{ title, text, actions: [{type:"button", url}] }] }` |
| `ZULIP` | Zulip incoming-webhook body `{ content: "<markdown, escaped>", topic }` (for Zulip's generic incoming webhook URL) |
| `GENERIC` | `{ event, principal:{name}, booking:{uid, eventType, start, end, timeZone}, attendee:{name,email}, answers:[{label,value}], links:{reschedule, cancel, accept?, decline?} }` (all strings raw JSON) |

## Inert-text rules (FR-032)

User-controlled values (attendee name, answers, location, event title) are: length-capped (name 100, answer 300), stripped of control characters, escaped for the target syntax (Slack `& < >`; markdown metacharacters elsewhere), have `@channel/@here/@everyone`, `<!…>`, `@user` and `#channel` triggers neutralised, and are never placed inside a URL, a button label or a button target. Buttons/links come only from server-built URLs.

## Sample message

Same pipeline with a fixed fake booking and the text "Sample message from <instance>". Result returned to the UI: `{ status, body ≤ 2 KB, error? }`; redirects are followed under the same rules.

## Destination rules (FR-036)

| Address class | Always refused | Allowed only if instance permits internal |
|---|---|---|
| loopback, unspecified, link-local, metadata (169.254.169.254, 169.254.169.253, `metadata.google.*`, IPv4-mapped forms) | ✔ | — |
| RFC1918, CGNAT, ULA, other reserved | — | ✔ |
| Public | allowed | allowed |

Checked at save (cheap fail-fast), at every delivery, and at every redirect hop, against the **resolved IP that is then connected to**.
