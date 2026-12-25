# Contract: HTTP routes and API visibility

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md)

Paths are relative to the instance root. `{owner}` and `{repo}` are the repository's names; `{index}` is the request number. Routes are registered in `routers/web/web.go` under the repository group, which already applies `RepoAssignment` and unit checks.

## Repository routes (web)

| Method | Path | Who | Purpose | Spec |
|--------|------|-----|---------|------|
| GET | `/{owner}/{repo}/desk` | Agents | Desk view: open requests with reporter, last activity, assignee and labels. Filters: `unassigned`, `mine`, `waiting` (customer), `escalated`. | FR-016, User Story 2 |
| GET | `/{owner}/{repo}/desk/{index}` | Agents | Request view. Shows public and internal comments, participants, escalation state. | FR-017, FR-021 |
| POST | `/{owner}/{repo}/desk/{index}/comments` | Agents | Save a public reply (emailed to reporter and participants) or an internal note. Quick actions run after save. | FR-017, FR-018 |
| POST | `/{owner}/{repo}/desk/{index}/escalate` | Agents | Escalate to `owner/repo` with a summary. Form fields: `target` (repository name), `summary`. | FR-020 |
| GET, POST | `/{owner}/{repo}/desk/new` | Anyone, when `WebFormEnabled` | Web form. Fields: `name`, `email`, `subject`, `description`, attachments, captcha. | FR-026 |

Non-agents calling the Desk view or a request view get 404, not 403, so the queue's existence is not revealed (FR-030).

A disabled web form responds with the page that says the form is not available (User Story 6, scenario 2).

Web form submissions use `services/context.VerifyCaptcha` (existing) before intake. A failed captcha re-renders the form and creates nothing (User Story 6, scenario 3).

## Portal routes (web, instance-wide)

| Method | Path | Purpose | Spec |
|--------|------|---------|------|
| GET | `/desk/portal` | Form: enter an email address. | FR-022 |
| POST | `/desk/portal` | Send a sign-in link if the address exists (same response either way). | FR-022 |
| GET | `/desk/portal/sign-in/{token}` | Redeem a link. Expired or used links return the refusal page with a link to request a new one. | FR-022 |
| GET | `/desk/portal/requests` | Signed-in list: every request where the address is reporter or participant, across desks. Public comments and attachments only. | FR-023 |
| GET | `/desk/portal/requests/{repo_id}/{index}` | Request view for the portal. | FR-023 |
| POST | `/desk/portal/requests/{repo_id}/{index}/comments` | Post a public reply. Accepts file uploads. | FR-024 |
| POST | `/desk/portal/sign-out` | Clears the portal session. | Spec Assumptions |

The portal responds the same way for known and unknown addresses (FR-022); the page never shows whether an address has requests.

Portal pages never render internal notes, participant lists or the reply secret.

## Account route

| Method | Path | Purpose | Spec |
|--------|------|---------|------|
| GET | A **My requests** tab on the user dashboard (exact path chosen at implementation) | **My requests** for a signed-in account: requests where `reporter_user_id` or a participant `user_id` matches. | FR-025, User Story 8 |

## API visibility

No new API endpoints are added in 1.27. Existing endpoints change as follows:

| Endpoint | Change |
|----------|--------|
| Issue comment list (`/repos/{owner}/{repo}/issues/{index}/comments` and related) | Internal notes are omitted for users who are not agents. Agents see them (FR-017). |
| Issue list (`/repos/{owner}/{repo}/issues`) and user issue search | Desk requests are omitted for users who are not agents (FR-030). |
| Issue search and indexer results | Desk requests are filtered for non-agents the same way (R-002). |

The new comment type for internal notes is not written to the Swagger response models; it appears as an ordinary comment with a `type` value that agents can read. No `make generate-swagger` change is needed unless the comment API's response type changes, which this plan avoids.

## Audit

Each of these records an audit event through `services/audit` (FR-033):

| Action | Trigger |
|--------|---------|
| `repo:service_desk:enable` | Unit enabled |
| `repo:service_desk:disable` | Unit disabled |
| `repo:service_desk:agent_teams` | Team unit grant on `TypeServiceDesk` changed |
| `repo:service_desk:web_form` | `WebFormEnabled` changed |
