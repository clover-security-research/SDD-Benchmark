# Contract: Email addresses and headers

## Addresses

Both are built from `[email.incoming] REPLY_TO_ADDRESS` by replacing `%{token}`.

| Address | Token content | Purpose |
|---|---|---|
| Desk address | Desk handler type, repository ID, MAC | Creates a request, or appends when threaded. Shown on the desk settings page. |
| Request reply address | Request handler type, request ID, HMAC(request ID, `reply_secret`) | Appends a public comment, and adds a non-participant as CC (FR-010). |

Existing per-user reply and unsubscribe tokens are unchanged. A token that fails to verify is dropped with an info log and no response.

## Inbound processing order

1. Drop automatic replies (`Auto-Submitted`, `Precedence`, `X-Auto-Response-Suppress`, bounces).
2. Find a desk or request token in the recipient headers. If none, fall back to the existing user-token path.
3. Evaluate sender authentication (research R-06) into `verified`.
4. Desk address: if `In-Reply-To`/`References` has a recorded `desk_message_ref`, append to that request; otherwise create a request.
5. Request address: append as a public comment. Add the sender as CC only if the token verified.
6. Account attribution and quick actions require `verified`. Quick actions additionally require the sender to be an agent.
7. A disabled or deleted desk, or the feature being off: drop with no side effects.

## Outbound headers (to reporter and CC participants)

- `Reply-To`: the request reply address.
- `Message-ID`: random, recorded in `desk_message_ref`.
- `In-Reply-To` and `References`: the previous recorded desk IDs.
- `From`: instance sender address, display name is the desk name (FR-032).
- `Auto-Submitted: auto-generated` on acknowledgements, so they are never answered by well-behaved systems.
- Body: public content only, with the previous public message quoted below (FR-030). No internal notes, ever.
