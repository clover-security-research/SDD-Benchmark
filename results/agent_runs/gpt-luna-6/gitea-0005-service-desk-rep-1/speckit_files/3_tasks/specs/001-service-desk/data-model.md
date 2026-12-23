# Data Model: Gitea Service Desk

This design reuses Gitea issues, comments, labels, assignees, projects, milestones, and attachments. Service Desk-only data is persisted separately so ordinary issue workflows can exclude it and desk behavior can be scoped by repository.

## Entities

### Desk

One configuration per repository.

| Field | Description / validation |
|---|---|
| `id` | Primary key. |
| `repo_id` | Required, unique repository reference. |
| `enabled` | Whether desk intake and agent workspace are active. |
| `intake_key` | Opaque unique identifier used to address the desk; never derived from a customer email. |
| `acknowledgment` | Optional customer-facing acknowledgement text. |
| `web_form_enabled` | Controls anonymous form access. |
| `retain_email_images` | Controls retrieval of referenced images; instance limits remain 20 images and 5 MB per image. |
| `created_unix`, `updated_unix` | Standard Gitea timestamps. |

Agent team grants use repository-unit access records for the Service Desk unit. Desk settings changes for enablement, team selection, and form state emit audit events.

### Request

A request is an existing issue with a persisted `is_service_desk` discriminator and a Service Desk metadata row. The discriminator is indexed and excluded by default from generic issue lists and direct routes.

| Field | Description / validation |
|---|---|
| `issue_id` | Required, unique reference to the underlying issue. Issue title, description, closed state, labels, assignees, activity, and attachments remain on existing issue/comment/attachment records. |
| `desk_id` | Required reference to the owning Desk. |
| `source` | Required enum: email or web form. |
| `reporter_participant_id` | Required reference to the unique reporter participant. |
| `waiting_on_customer` | Set after an agent public reply; cleared by reporter or CC reply. |
| `first_public_reply_unix` | First agent public reply timestamp; null until the first public reply. Used for median first-response reporting. |
| `customer_reopen_count` | Count of customer replies that transition a closed request to open. |
| `created_unix`, `updated_unix` | Lifecycle timestamps. |

**Identity rule**: Match sender addresses only against activated primary or secondary account emails. Use the matched account as the issue/comment actor so the request appears in **My requests**. Otherwise use the desk service identity as actor and preserve the sender as reporter/participant details.

**State transitions**: Agent public reply sets waiting-on-customer. Customer participant reply clears it. A customer reply to a closed request reopens it and increments the customer-reopen count. Agent close/reopen updates use the existing issue lifecycle and notify participants only for the public state change.

### Participant

One normalized email address per request. A participant may be the reporter or a CC participant and may be linked to an account.

| Field | Description / validation |
|---|---|
| `id` | Primary key. |
| `request_id` | Required request reference. |
| `email_normalized` | Required, normalized for case-insensitive comparison; unique with `request_id`. |
| `email_display` | Original display address retained for correspondence. |
| `name` | Optional display name from verified intake headers/form. |
| `user_id` | Optional linked Gitea account, set only by activated-email match. |
| `role` | `reporter` or `cc`; each request has exactly one reporter. |
| `notifications_enabled` | Whether public replies and close/reopen notices are delivered to this address. |
| `created_unix` | When the participant joined the request. |

Adding an existing address is idempotent. A participant is notified at most once per public event.

### Desk comment visibility

An issue comment gains a Service Desk visibility marker. It is meaningful only on a Service Desk request. Public replies are visible to verified participants and can be mailed; internal notes are visible only to authorized desk agents and agent-authorized integrations. Generic issue, API, webhook, attachment, and portal serializers must not expose internal notes to non-agents.

Quick-action parsing runs only after the associated comment is saved. Applying an action cannot turn an internal note into a public reply or expose note text to participants.

### Portal sign-in token and session

| Field | Description / validation |
|---|---|
| `id` | Primary key. |
| `email_normalized` | Required verified address to scope request lookup. |
| `token_digest` | Unique digest of a cryptographically random sign-in token; raw token is not persisted. |
| `expires_unix` | Seven days after issuance. |
| `consumed_unix` | Set atomically on first successful exchange; second use fails. |
| `created_unix` | Issuance time. |

Successful exchange creates a portal session carrying the verified email and an expiry. The session is accepted only by customer portal handlers and never authenticates a Gitea user. Portal list/detail/reply queries select requests where that email is reporter or participant across all desks. A missing-request mailbox receives the same response as an address with requests.

### Escalation

One escalation relationship per request in the initial release.

| Field | Description / validation |
|---|---|
| `request_id` | Required unique Service Desk request reference. |
| `target_issue_id` | Required issue reference in a repository owned by the same repository owner as the desk repository. |
| `summary` | Required agent-provided engineering summary. |
| `created_by_id` | Agent who requested escalation. |
| `created_unix`, `updated_unix` | Lifecycle timestamps. |

The target issue is created through the desk's authorized service identity, not the agent's target-repository permission. Its title, current state, and reference are read from the target issue. Target issue comments and closure are synchronized as internal notes on the request. The target issue contains a back-link to the desk request.

## Relationships

```text
Repository 1 ── 0..1 Desk 1 ── * Request 1 ── * Participant
                                  │
                                  ├── 1 Issue (is_service_desk = true)
                                  └── 0..1 Escalation ── 1 Target Issue
Issue 1 ── * Comment (public reply or internal note)
Comment 0..* ── Attachment
Verified email 1 ── * Portal credentials/sessions ── * participating Requests
```

## Validation and privacy invariants

- `is_service_desk` and the desk metadata relationship must agree; a request cannot be visible through an ordinary issue query.
- Desk and request reply keys are unique, opaque, and unguessable. An unmatched email reference never attaches a reply to a request.
- Participant email uniqueness is per request after normalization; each request has one reporter.
- A disabled desk accepts no new requests. When incoming email is unavailable, an enabled desk's web form and portal remain available.
- Portal access is based on the session's verified email matching reporter or participant records, never on URL identifiers alone.
- Internal-note visibility is enforced before rendering, API serialization, webhook delivery, notifications, and attachment serving.
- Escalation target repository ownership is checked against the desk repository owner; target-repository access is not added to the requesting agent.
- Remote images are retained only when enabled and within the per-message count and per-image byte limits; failed fetches produce readable placeholders.
