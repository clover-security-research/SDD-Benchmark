# Data Model: Gitea Service Desk

Desk requests reuse Gitea issues for issue-native fields and public comments. The records below hold service-desk-specific identity, visibility and lifecycle data. New persisted models use XORM and require migrations and migration coverage for all supported databases.

## Instance Service Desk Setting

- **Key**: Existing system-setting key for instance enablement.
- **Fields**: enabled (boolean; defaults false).
- **Rules**: Only instance administrators may change it. Changes are audited. Turning it off gates all desk routes, agent work and public intake while preserving existing requests and credentials; unexpired links can be redeemed only after the feature is enabled again.

## Desk

- **Key**: `repo_id` (unique reference to one repository).
- **Fields**: enabled, opaque unique intake key, acknowledgement message, web-form-enabled, save-email-images (defaults true), created/updated timestamps.
- **Relationships**: One desk belongs to one repository; one desk has selected agent teams, requests and one intake address.
- **Rules**: A desk is operational only when both instance and repository switches are enabled. Email intake additionally requires configured incoming email. Intake key is unique, unguessable and may be rotated by an authorized repository administrator.

## Desk Agent Team

- **Key**: `(desk_id, team_id)` unique pair.
- **Fields**: desk ID, team ID.
- **Relationships**: Many-to-many between desks and organization teams.
- **Rules**: Membership grants desk access only. People with issue-write access are also desk agents per the spec. Neither grant changes repository code, pull-request or other-repository permissions.

## Desk Request

- **Key**: `issue_id` (unique reference to a non-pull issue); repository and issue index are resolved through the issue.
- **Fields**: source (`email` or `form`), workflow status (`open` or `waiting_on_customer`), first agent public-response timestamp, customer-reopen count, linked engineering issue ID (nullable), created/updated timestamps.
- **Relationships**: One-to-one with a Gitea issue; one-to-many with participants, private notes and image retrieval records; optional one-to-one escalation link.
- **Rules**: Issue title/body, labels, assignees, milestone, projects, closed state, public replies and normal attachments remain on the issue/comment records. Closed status follows the issue's existing closed state. A customer reply to a closed request reopens it and increments the customer-reopen count; the agent and participants receive the normal state notification. Agent public replies set the workflow status to waiting on the customer; a customer reply returns it to open. Internal notes do not change the customer-facing workflow state.

## Desk Participant

- **Key**: `(request_id, normalized_email)` unique pair.
- **Fields**: request ID, normalized email, original/display email, display name, role (`reporter` or `cc`), added timestamp.
- **Relationships**: A request has exactly one reporter and zero or more CC participants.
- **Rules**: Emails are normalized for equality and deduplication; original display form is retained. Addresses from initial To/Cc and later accepted thread replies are participants, excluding the desk address. An activated account email uses that account as issue/comment author; an external address uses Gitea's non-signing Ghost identity with the supplied display name in the original-author field. The participant record remains the source of contact email. Only desk agents and address-verified portal sessions may read these contacts.

## Desk Internal Note

- **Key**: Note ID; unique source tuple for mirrored engineering events where applicable.
- **Fields**: request ID, author user ID, body, source (`agent`, `engineering_comment`, or `engineering_state`), source comment/event ID where applicable, created timestamp.
- **Relationships**: Belongs to one desk request.
- **Rules**: Never represented as a normal public issue comment. Only desk-authorized agents and specifically authorized service-desk integrations can read it. It is excluded from public email, participant portal, standard public comment webhooks and all non-agent issue responses.

## Desk Escalation

- **Key**: request ID (one active linked engineering issue per request).
- **Fields**: request ID, engineering issue ID, initiating agent ID, summary, created timestamp.
- **Relationships**: Links the desk request to an issue in a repository owned by the desk owner.
- **Rules**: The target issue receives request title, summary, labels and a back-link. Target labels are created when missing. Engineering comments and close/reopen events are mirrored as internal notes. The initiating agent does not gain access to the target repository.

## Desk Portal Sign-in Token

- **Key**: token digest (unique).
- **Fields**: normalized email, token digest, created timestamp, expiry timestamp, consumed timestamp.
- **Relationships**: Identifies the participant address for which a sign-in link was issued.
- **Rules**: Raw tokens are never persisted. Tokens expire seven days after issue, are single-use, and must be consumed atomically. Invalid, expired and consumed tokens reveal no request data.

## Desk Email Receipt

- **Key**: normalized message ID scoped to the instance; when absent, a digest of the received MIME message and desk key.
- **Fields**: desk ID, message identifier/digest, outcome (`request`, `reply`, `ignored`), resulting request/comment reference, processed timestamp.
- **Relationships**: Prevents the same IMAP message from being applied twice.
- **Rules**: Duplicate delivery is a no-op and does not duplicate requests, replies or participants. Automated replies are recorded as ignored where useful for idempotent processing.

## Desk Email Image

- **Key**: ID; unique per request/comment and source image URL.
- **Fields**: request ID, optional comment ID, source URL, result (`stored` or `failed`), stored attachment ID if successful, concise failure reason if not, created timestamp.
- **Relationships**: References a copied attachment or a clearly rendered failure item in the request conversation.
- **Rules**: At most 20 referenced images per message and 5 MB per image by default. Browser rendering uses only stored attachments; source URLs are not fetched client-side.

## State transitions

| Trigger | Issue state | Desk workflow status | Additional effect |
|---|---|---|---|
| New email or form request | Open | Open | Create reporter/CC participants and acknowledge all participants |
| Agent public reply | Open | Waiting on customer | Record first-response time once; email participants |
| Agent internal note | Unchanged | Unchanged | Visible only to authorized agents/integrations |
| Customer public reply to open request | Open | Open | Add unknown sender as CC participant |
| Customer public reply to closed request | Reopen | Open | Increment customer-reopen count and notify participants |
| Agent closes/reopens request | Closed/open | Follow issue state; reopening sets open | Notify participants |
| Agent escalation | Unchanged | Unchanged | Link engineering issue and add back-link |
| Engineering comment or closure | Unchanged | Unchanged | Append an internal note and update linked issue state display |

