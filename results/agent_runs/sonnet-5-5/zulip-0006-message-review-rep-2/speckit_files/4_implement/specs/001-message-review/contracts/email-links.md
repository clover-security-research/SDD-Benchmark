# Contract: One-click email action pages

- `GET /message-review/link/<token>`: read-only. Shows item and, for each allowed action, a form with one confirm button. Never mutates state. Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.
- `POST /message-review/link/<token>`: body `action` ∈ view-purpose allowed set (`withdraw` for sender tokens; `approve`, `approve_and_trust`, `reject` for reviewer tokens). Re-validates token, purpose, pending state, current eligibility (reviewer of channel, claimer, or sender); applies action attributed to recipient, route `email`.
- Responses: result page ("Approved — delivered to #help > install issues"), "Already approved by <name> at 10:42", or generic invalid page (identical for unknown, expired, ineligible tokens). Failures rate-limited per IP.
- Tokens: 256-bit random, stored hashed; sender tokens cannot perform review actions and reviewer tokens cannot withdraw, regardless of the `action` posted; `approve_and_trust` refused when not allowed.
