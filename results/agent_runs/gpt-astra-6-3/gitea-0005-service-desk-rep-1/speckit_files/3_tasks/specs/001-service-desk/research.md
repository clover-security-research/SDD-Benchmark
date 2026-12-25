# Phase 0 research

## Issue integration and privacy

**Decision** Keep the issue as the numbered work item. Use a permanent issue flag, related desk records and audience checks before query pagination and notification fan-out.

**Rationale** [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/) uses project issues for email support. Gitea already has assignment, projects, milestones and issue events. The repository permission alone cannot separate a public issue from a request. Use models/perm/access and models/unit for grants, models/issues/issue_search.go for scoped queries and services/notify for distribution. Exclude desk content from shared indexes and combine authorized database matches with ordinary search before counting and paging.

**Alternatives considered** Separate tickets duplicate issue behavior. Template filtering leaves API results, counts and exports exposed.

## Mail, identity and commands

**Decision** Branch in services/mailer/incoming/incoming.go after automatic reply detection and before personal token decoding. Use enmime parts and incoming/reply.go. Give agent watcher mail a personal reply token bound to user and issue, separate from participant mail. Require successful token verification, matching verified sender and current agent rights for agent actions.

**Rationale** [GitHub notification settings](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) distinguish watching and participation. Here the predictable customer address delegates participation by design. Anyone sending there can acquire public history after mailbox verification. Explain this explicitly to operators. A matching From only attributes content.

**Alternatives considered** Subject matching breaks on edits. Splitting a token at hyphens cannot disambiguate repository names. Resolve against complete generated aliases and reject collisions. Preserve ordinary token and unsubscribe handling.

## Content processing

**Decision** Prefer plain text, otherwise walk golang.org/x/net/html nodes into escaped Markdown for paragraphs, emphasis, links, lists, quotes, code and image placeholders. Resolve cid parts locally. Use modules/queue and the transport pattern in services/webhook/deliver.go for remote copies.

**Rationale** The existing stack supports MIME, storage and background work. Recheck public destinations at redirects and dial time, honor the instance proxy and require equivalent destination enforcement at a resolving proxy or fail closed.

**Alternatives considered** Synchronous retrieval blocks intake. Raw HTML and remote Markdown images allow browser tracking. Use the same safe renderer for all desk content and mail.

## Persistence and access

**Decision** Use XORM transactions, unique delivery keys and durable pending work. Exchange a random one-use mailbox link for a scoped server session. Recompute verified address and team membership on access. Use an owner-bound bot service with narrowly scoped create and mirror operations.

**Rationale** This handles retries, grant removal and new repositories without provisioning collaborators. A desk-only team needs a request-specific route through private repository middleware. Keep selected teams in repository-scoped grants so editing a shared organization team does not change other repositories.

**Alternatives considered** Permanent mailbox URLs outlive revocation. Static account links retain inactive addresses. Broad bot membership grants unnecessary code access. No additional service or database is required.
