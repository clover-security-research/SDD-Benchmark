# Data Model: Gitea Service Desk

Requests remain ordinary Gitea issues. Service Desk adds relational records keyed to those issues so desk-specific customer data and authorization do not become generic issue behavior. Persisted models use XORM, with indexes and migrations following the current `modelmigration` sequence.

## Entities

### Desk

One row per repository, keyed by `RepoID` (unique).

- `RepoID`: owning repository; required and unique.
- `Enabled`: whether desk routes and intake are active.
- `AgentTeamIDs`: selected organization teams, stored through a join table.
- `ConfirmationMessage`: editable text included in the new-request confirmation.
- `WebFormEnabled`: controls public form access.
- `RetainEmailImages`: whether referenced inline and remote email images are copied to attachment storage; defaults to true.
- `EmailAddressKey`: opaque stable routing key for the repository's generated desk address, resolved through a Service Desk email-route row.
- Created/updated timestamps.

Validation: repository must have issues enabled; selected teams must belong to the repository owner; only repository administrators may edit settings; disabling a desk prevents new intake but does not delete existing requests.

### ServiceDeskRequest

One row for each issue accepted or converted into a desk request, keyed by `IssueID` (unique).

- `IssueID`: native issue ID; required.
- `RepoID`: desk/repository scope; required and indexed for queue access.
- `Source`: email or web form; required and immutable after creation.
- `ReporterName`, `ReporterEmail`: original customer details; email is normalized for comparison while retaining a display form.
- `ReporterUserID`: optional link to a Gitea user, set only when the primary or an activated secondary email matches.
- `WaitingOnCustomer`: queue filter state.
- `FirstPublicResponseUnix`: first agent public response, unset until one is sent.
- `EscalationIssueID`: optional linked engineering issue; unique when present.
- Created/updated timestamps.

Validation: one request per issue; source must be supported; linked issue must be in a repository owned by the desk owner. Indexes cover `(RepoID, IssueID)`, source/time reporting, and queue state/order.

### ServiceDeskParticipant

One row per normalized email address per request.

- `IssueID`: parent ServiceDeskRequest; required.
- `Email`, `NormalizedEmail`: original and canonical address.
- `Name`: participant display name, if known.
- `UserID`: optional account association under the activated-address rule.
- `Role`: reporter or CC participant.
- `CreatedUnix`: when added to the request.

Validation: unique `(IssueID, NormalizedEmail)`; desk addresses are not participants; To/Cc duplicates collapse to one row; a verified email can access only requests with a matching reporter or participant row.

### Issue comment visibility

Extend the existing issue `Comment` row with an `IsInternal` flag, default false. Public replies are delivered to participants and included in portal results. Internal notes are available only to authorized desk agents and are excluded from all customer-facing responses, notifications, API payloads, exports, and attachment links. Non-Service Desk comments retain current behavior.

### ServiceDeskPortalToken

Short-lived verification credential for passwordless portal access.

- `TokenHash`: hash of a high-entropy random token; unique, never store the raw token.
- `NormalizedEmail`: exact address authorized by the link.
- `ExpiresUnix`: seven days after issue.
- `RedeemedUnix`: set once the link is exchanged for a portal session.
- `CreatedUnix`.

Validation: token must be unexpired and unused; redemption is atomic; session scope is the exact normalized address. Portal requests must not use account membership as an implicit expansion of this scope.

### ServiceDeskEmailRoute

Maps an address token from the configured incoming reply-address template to a desk or request.

- `TokenHash`: hash of the extracted route token; unique.
- `RepoID`: owning desk; required.
- `IssueID`: request ID for reply routes; unset for a desk intake address.
- `Kind`: desk intake or request reply.
- `CreatedUnix`, optional `RevokedUnix`.

Validation: route tokens use a Service Desk-specific namespace so existing user-bound issue reply tokens continue to work. Raw request reply tokens are high-entropy and are returned only in outbound mail. Revoking a route stops new messages from being accepted through it.

### ServiceDeskEmailMessage

Inbound idempotency and outbound/inbound thread correlation.

- `MessageID`: normalized RFC Message-ID, unique when present.
- `IssueID`: resolved request.
- `Direction`: inbound or outbound.
- `InReplyTo`: normalized parent Message-ID when present.
- `SenderEmail`: normalized sender.
- `CreatedUnix`.

Validation: record outbound message IDs before or atomically with delivery so subsequent replies can resolve through `In-Reply-To` or `References`. Repeat delivery of an accepted inbound Message-ID cannot create a second issue, comment, or participant. Messages without a usable Message-ID use a bounded digest of stable headers and body for deduplication. Reply-address tokens and RFC reply headers must resolve to exactly one request; ambiguous messages are rejected without creating a reply.

### ServiceDeskEscalation

One row per linked engineering issue; details the cross-repository relationship and mirrors source events.

- `RequestIssueID`: Service Desk request; unique.
- `EngineeringIssueID`: target issue; unique.
- `CreatedByID`: agent who initiated escalation.
- `Summary`: agent-provided engineering summary.
- `CreatedUnix`, `UpdatedUnix`.

Validation: target repository owner must match the desk owner. The agent must have Service Desk permission; the service may create the target issue only through this constrained operation and must not grant the agent general access to that repository. Mirrored engineering comments and closure are stored as internal updates on the request.

### ServiceDeskActivity

Append-only lifecycle record for reporting and customer-attributed reopen tracking.

- `IssueID`, `RepoID`: request scope; indexed.
- `Kind`: created, first public response, escalation, or customer reopen.
- `ActorKind`: agent, reporter, or participant.
- `CreatedUnix`.

Validation: activity rows are written in the same transaction as the state change where practical. Reports derive source counts from requests, escalations from escalation records, customer reopens from activity rows, and median first-response time from request first-response timestamps.

## Relationships

```text
Repository 1 ── 1 Desk
Repository 1 ── * Issue
Issue 1 ── 0..1 ServiceDeskRequest
ServiceDeskRequest 1 ── * ServiceDeskParticipant
ServiceDeskRequest 1 ── * Comment (public or internal)
Desk / ServiceDeskRequest 1 ── * ServiceDeskEmailRoute
ServiceDeskRequest 1 ── * ServiceDeskEmailMessage
ServiceDeskRequest 1 ── 0..1 ServiceDeskEscalation ── 1 Engineering Issue
ServiceDeskRequest 1 ── * ServiceDeskActivity
Normalized email 1 ── * ServiceDeskPortalToken (active/redeemed tokens)
```

## State and transitions

- Issue open → closed: agent close action; notify reporter and participants.
- Issue closed → open: agent reopen or recognized customer reply; record actor kind, then notify as required. A customer reopen contributes to reporting.
- `WaitingOnCustomer` is set when an agent requests customer input and cleared by a customer reply; it does not close automatically.
- Escalation begins when the constrained cross-repository operation creates and links an engineering issue. Engineering comments and closure create internal request updates; they never become customer-visible comments.
- A public reply records the first-response timestamp only when the first agent response is sent; internal notes do not count.

## Existing attachment storage

Email and web-form attachments use Gitea's repository attachment service and existing instance limits. Customer-facing download links must authorize the verified participant against the request and comment visibility before returning bytes. Internal-note attachments use the same access checks as their parent comment and are never included in portal or public email output.
