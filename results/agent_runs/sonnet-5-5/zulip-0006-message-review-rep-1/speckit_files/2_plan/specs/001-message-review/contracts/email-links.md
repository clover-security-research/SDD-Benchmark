# Contract: Email action links

| Route | Method | Behaviour |
|-------|--------|-----------|
| `/review/e/<token>` | GET | Shows item and allowed actions; never changes state; `Cache-Control: no-store`, `noindex`, no referrer leakage |
| `/review/e/<token>` | POST (CSRF-protected) `action=approve\|approve_and_trust\|reject\|withdraw`, `reason?` | Performs the action after explicit confirmation, shows outcome and the switch-action link while still possible |

Rules: reviewer tokens permit view/approve/approve_and_trust/reject (trust only when the channel allows it); sender tokens permit view/withdraw only; unknown or revoked tokens return a generic page; resolved/withdrawn/expired items show "already resolved by …, at …" and permit nothing; all actions go through the same locked resolution code as the queue, recorded as `path=email` with the issued-to user and the review group.
