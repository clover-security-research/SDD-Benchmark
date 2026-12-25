# Contract: HTTP endpoints

**Feature**: `001-moderation-appeals` | **Plan**: [../plan.md](../plan.md) | **Access rules**: [access-and-disclosure.md](./access-and-disclosure.md)

Internal JSON endpoints used by the Discourse client, in the style of the existing
`DsaNoticesController` (`render json:`, `render_json_error`, `Service::Base` services). They are not
part of the versioned public API and do not use the JSON:API Kit.

## Conventions

- **Feature gate**: every endpoint here returns `404` unless `dsa_reporting_enabled` and
  `dsa_appeals_enabled` are both on. Exception: reviewer read endpoints stay available so existing
  cases remain readable (spec edge case "appeals switched off").
- **Principal**: resolved per request from, in order, `current_user`, a valid appeal-mode grant
  cookie, valid case-party grant cookies. API keys and user API keys are not accepted on party
  endpoints.
- **No access looks like no case**: a case the principal is not a party to, a reference that does
  not exist and a malformed reference all return the same `404` body.
- **CSRF**: all state-changing requests need the normal CSRF token, including for cookie-grant
  principals.
- **Site access**: party endpoints and the access endpoints skip `redirect_to_login_if_required`
  (as the notice form does). The register does not.
- **Read-only mode**: writes fail as elsewhere on the site.
- **Errors**: `422` with `errors: [...]` for validation; `403` for an authenticated reviewer who is
  not eligible; `429` for rate limits; `409` when the case changed underneath the request (already
  decided, already filed).
- `:reference` always matches `DSA-\d{4}-\d{6,}`; anything else is `404` at the router.

## Access (no account)

| Method and path | Purpose | Body | Success |
|---|---|---|---|
| `POST /appeals/access/request` | Ask for a code | `reference`, `email`, optional `invitation` | Always `202 { token }` |
| `POST /appeals/access/verify` | Prove the address and be admitted | `token`, `email`, `verification_code`, `reference`, optional `invitation` | `200 { reference }` and a grant cookie |
| `DELETE /appeals/session` | Sign out of appeal mode / drop case grants | — | `204` |
| `GET /appeals/email/stop/:email_key` | Confirmation page for stopping reply emails | — | HTML |
| `POST /appeals/email/stop/:email_key` | Stop reply emails for that party | — | `204` |

Rules:

- `request` returns the same status, body shape and headers whether or not the reference exists,
  the address has standing or the invitation is valid. Email sending happens in a job.
- `verify` returns one generic `422` for: wrong code, expired token, attempt limit reached, address
  without standing, unknown reference, invalid or revoked invitation, representative limit reached.
- With a valid invitation, `verify` creates the representative party, records the event and
  notifies the represented party.
- The grant cookie is HttpOnly, Secure on HTTPS sites, `SameSite=Lax`, scoped to the site, and holds
  opaque random tokens only.

## Party endpoints

Available to a party of the case (member, appeal mode, or case grant).

| Method and path | Purpose | Notes |
|---|---|---|
| `GET /appeals.json` | My appeals | Signed-in member or appeal mode: decisions about them inside the window or with a case, plus cases they are another kind of party to. Case grants: the granted cases only. Anyone else: `{ decisions: [] }` plus `access_required: true` |
| `GET /appeals/cases/:reference.json` | Case page | Decision panel, status, outcome, own conversation, own evidence, party-visible events, own representatives, whether filing or posting is allowed, out-of-court settlement text when configured |
| `POST /appeals/cases/:reference/appeal` | File the appeal | `explanation` (50–20,000), optional `evidence: [...]`. `201`. `409` if a case exists |
| `POST /appeals/cases/:reference/messages` | Post in own conversation | `raw` (1–20,000), optional `evidence: [...]`. `201`. `422` once decided |
| `PUT /appeals/cases/:reference/draft` | Save unsent text | `raw`. `204` |
| `POST /appeals/cases/:reference/read` | Mark conversation read | `204` |
| `POST /appeals/cases/:reference/evidence` | Add a link or upload a file | Link: `url`. File: multipart `file`. `201` with the item as the party will see it |
| `GET /appeals/cases/:reference/evidence/:id/file` | Download an evidence file | Only for parties of that conversation and eligible reviewers; private, no-store |
| `GET /appeals/cases/:reference/file` | Download the case file | HTML document rendered for printing, containing only what this party may see |
| `POST /appeals/cases/:reference/invitations` | Create an invitation | Parties other than representatives. `201 { id, code }`; the code is shown once |
| `DELETE /appeals/cases/:reference/invitations/:id` | Revoke an invitation | `204` |
| `DELETE /appeals/cases/:reference/representatives/:id` | Remove a representative | By the represented party. `204`; the representative's grants end at once |

Evidence item input: `{ kind: "link", url }` or a reference to a file already uploaded to this case
by this party (`{ kind: "file", id }`).

### Party case payload (shape)

```text
case
  reference, decision_date, last_day_to_appeal
  status            can_appeal | window_passed | not_appealable | open | under_review | decided
  my_role           affected_member | notice_submitter | representative
  acting_for        display label of the represented party (representatives only)
  team_name
  decision          type, community_rule { ground, explanation }, facts,
                    account_concerned (affected member and their representatives only),
                    content { author, created_at, category, topic_title, cooked } | content_unavailable,
                    restriction_ends_at
  outcome           outcome, reason, decided_at, application { state, changes[] }   (when decided)
  conversation      messages[] { id, kind, from: "me" | "my_representative" | "represented_party" | "team",
                    author_label, cooked, created_at }, draft, unread
  evidence[]        id, kind, submitted_by_label, captured_at, and one of:
                    file { filename, byte_size, download_url }
                    link { url, preview }
                    card { author, created_at, category, topic_title, post_number, cooked }
                    unavailable { url_as_submitted }
  events[]          kind, created_at            (party view only)
  representatives[] id, label, joined_at         (own representatives only)
  invitations[]     id, created_at, expires_at   (never the code)
  permissions       can_file, can_post, can_add_evidence, can_invite, evidence_remaining
  dispute_settlement text | absent
```

The payload has no field for: who decided, who flagged, who is assigned, who replied, other parties,
other conversations, internal notes, email addresses other than the viewer's own.

## Reviewer endpoints

Require `current_user`. Listing requires being an admin, an appeals group member or a category team
member; each case additionally requires eligibility for that case.

| Method and path | Purpose | Notes |
|---|---|---|
| `GET /review/appeals.json` | Appeals tab | Filters: `status`, `decision_type`, `age` (days since filing), `assigned` (`me`, `none`, `any`). Paginated. Only cases the reviewer is eligible to review |
| `GET /review/appeals/:reference.json` | Reviewer case page | Decision panel, all conversations, evidence, full timeline, allowed outcomes, application state |
| `PUT /review/appeals/:reference/assignment` | Pick up or reassign | No body: assign to self. `user_id`: reassign (admins and appeals group members). `422` if the target is not eligible |
| `DELETE /review/appeals/:reference/assignment` | Release the case | `204` |
| `POST /review/appeals/:reference/messages` | Reply to a conversation | `conversation_party_id`, `raw`. Shown to parties under the team name |
| `POST /review/appeals/:reference/decision` | Decide | `outcome` (`upheld`, `overturned`, `modified`), `reason` (required), `modified_until` (required for modified silence or suspension). `409` if already decided |
| `POST /review/appeals/:reference/evidence/:id/second-look` | Ask the appeals group to look at an evidence card the reviewer cannot see | `204` |
| `POST /review/appeals/:reference/report-conduct` | Report abuse of the conversation to admins | `note`. `204` |
| `GET /review/appeals/:reference/file` | Full case record | Reviewer view, for the reviewer's own permissions |
| `POST /admin/dsa/appeals/:reference/retry-application` | Retry a failed outcome | Admins only |

The decider's eligibility is re-evaluated inside the same lock that records the decision. A request
from the decision-maker, a party or a non-member is `403` whatever their role.

## Notice inbox

| Method and path | Purpose | Notes |
|---|---|---|
| `POST /dsa/notices/:id/no-action` | Close a notice with no action | `dsa_notice_group` members and admins. Optional `facts`, optional `community_rule`. `201 { reference }`. `409` if the notice is already closed |

## Register and export

| Method and path | Purpose | Notes |
|---|---|---|
| `GET /appeals/register.json` | Public register | `year`, `outcome` (`upheld`, `overturned`, `modified`, `not_appealed`, `pending`), `page`. `404` when `dsa_appeals_register_enabled` is off. Follows `login_required` |
| `POST /export_csv/export_entity` with `entity=dsa_appeals_register` | CSV export | Existing endpoint; admins only. Optional `year`, `outcome` |

Register row: `reference`, `decision_date`, `decision_type`, `community_rule`, `appealed`,
`outcome`, `days_to_decision`. Nothing else, in JSON and in CSV.

## HTML routes (render the client shell)

`/appeals`, `/appeals/access`, `/appeals/cases/:reference`, `/appeals/register`, `/review/appeals`,
`/review/appeals/:reference`. `/my/appeals` redirects to `/appeals`.

A valid appeal-mode grant on an HTML request for any other page redirects to `/appeals`.

## Rate limits

| Action | Limit |
|---|---|
| Code request | 3 per address per day; 10 per reference per hour; 5 per IP per hour; 100 per hour site-wide |
| Code attempts | 5 per token; 20 per IP per hour |
| Filing | 5 per principal per day |
| Party messages | 10 per conversation per hour; 30 per day |
| Evidence items and uploads | 10 per principal per hour, on top of the 10-item limit |
| Invitations created | 10 per party per day |
| Case file downloads | 10 per principal per hour |
| Register | 60 requests per IP per minute |

## Site settings

| Setting | Type | Default | Notes |
|---|---|---|---|
| `dsa_appeals_enabled` | bool, client | false | Effective only with `dsa_reporting_enabled`; cannot be turned on without it |
| `dsa_appeals_group` | group | moderators | |
| `dsa_appeals_category_moderators` | bool | true | |
| `dsa_appeal_window_days` | integer | 180 | min 180 |
| `dsa_appeals_register_enabled` | bool, client | true | |
| `dsa_appeals_dispute_settlement_info` | text | empty | Shown on the case page when set (FR-054) |
