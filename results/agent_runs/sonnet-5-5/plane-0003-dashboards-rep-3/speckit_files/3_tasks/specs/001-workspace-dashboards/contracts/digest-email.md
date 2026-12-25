# Contract: Digest email

One email per recipient; From name = workspace `digest_sender_name`; subject = digest subject.

| Recipient class | Content | Scope |
|---|---|---|
| Workspace member | PNG per widget (inline CID), inline numbers, CSV per Table widget | Recipient's own accessible projects ∩ widget projects; CSV narrowed the same way |
| External address | PNG per widget, inline aggregates | Digest author's accessible projects ∩ widget projects; **no** titles, comments, contact details, Table rows/CSV (Table shows count), external-source info |

Every email: personal unsubscribe link (signed token, no sign-in), manual sends labelled in log only. Timing: dispatcher each minute; emails sent ≤ 2 min after local wall-clock schedule; monthly day clamps to month end; DST-correct via IANA timezone. Recipients removed, inactive, or unsubscribed get nothing; duplicates collapsed. Automated test: scan rendered external emails for forbidden content classes (SC-005).
