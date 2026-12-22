# Contract: One-click email links and landing page (Message Review)

**Feature**: `001-message-review` | **Views**: `zerver/views/message_review.py` | **Templates**: `templates/zerver/message_review_action.html`, `templates/zerver/emails/held_message_*`

## URLs

| Method | Path | Auth | Effect |
|---|---|---|---|
| `GET` | `/review/{key}` | none (token) | Render landing page. **No state change** (FR-037, deviation 3). |
| `GET` | `/review/{key}?action=approve` (or `approve_and_trust`, `reject`, `withdraw`) | none | Same page with that action preselected; still no state change. |
| `POST` | `/review/{key}` | none (token) + CSRF token from the page | Perform `action` against `version`. |

`{key}` is a 32-character token bound to (held message, recipient user, role, version shown)
(FR-036, data-model §6). Registered in `zproject/urls.py` outside the authenticated `/json`/`/api`
routes, on the realm's subdomain. The token's realm must match the request's realm, or the response is a
404.

Response headers for both methods: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`,
`X-Robots-Tag: noindex`. Both methods are rate-limited by IP.

## Email buttons

- **Reviewer digest** (per item): **Approve** → `/review/{key}?action=approve`, **Reject** →
  `?action=reject`, **Open** → `#review-queue/{held_message_id}` in the app (sign-in required).
- **Sender waiting email**: **View** → `/review/{key}`, **Withdraw** → `?action=withdraw`.

## Landing page states

| Condition at GET time | Page shows |
|---|---|
| Unknown key / wrong realm | Generic "This link is invalid" (no detail). |
| Item not pending | Final state only: "Already approved by Alice at 10:42", "Not approved", "Withdrawn" or "Expired". No content (US6-3, US6-7, FR-039). |
| Recipient deactivated or (reviewer role) no longer entitled | "You can no longer review this message." No content (US6-5). |
| Pending, `version == version_shown` | Channel › topic, sender, send time, rendered content (as of now, which equals as-of-email), action buttons allowed for this role, one confirm button for the preselected action. |
| Pending, version changed | Same, with the current version and a "This message was edited after the email was sent" notice. The form posts the **current** version (US6-4). |

Images and attachments in the landing page are shown as file names/links. These need sign-in, because
anonymous attachment access is not granted by the token. **(product)**: accepted trade-off to avoid making
uploads anonymously fetchable.

## POST semantics

1. Look up the token (404 on miss), lock the held message (`select_for_update`), and verify `state == pending`.
   If it is not pending, render the final-state page. The first action wins (FR-038).
2. Re-check the recipient: active, and for the reviewer role, `user in get_held_message_viewer_ids(...)` and the
   action is allowed (`approve_and_trust` requires `can_approve_and_trust`). For the sender role, only
   `view`/`withdraw` are ever accepted (deviation 2, US6-6).
3. Check `version == current version`. On mismatch, re-render the "changed" page and do not act.
4. Call `do_approve_held_message` / `do_reject_held_message` / `do_withdraw_held_message` with
   `acting_user=token.user`, `via=EMAIL` (FR-040). Claims by others: the action is refused with "Alice is
   reviewing this message", as in the app.
5. Success page: "Approved — delivered to #channel > topic" (link to the message), or "Rejected" / "Withdrawn".
   The approve page offers "Changed your mind?" only while still possible. After delivery, that means only
   a link to the message in the app, per the edge case.
