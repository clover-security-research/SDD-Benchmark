# Phase 0 research — Service Desk

## Conversation and identity

**Decision** — Follow [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/) for account-free conversations and [GitHub notification replies](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) for account-specific agent routing. Keep the two channels separate. In services/mailer/incoming/incoming.go inspect the envelope after automatic reply detection and before personal token decoding. Preserve personal reply and unsubscribe handling.

**Rationale** — The shared desk token identifies a destination only. Require the personal reply credential, matching eligible sender and current agent rights for agent mail. Treat even a matched account on shared intake as a customer. Require confirmation before a new threaded sender receives history.

**Alternatives considered** — Subject matching breaks on edits. Trusting From for actions confuses attribution with authorization. Automatically enrolling forwarded correspondents exposes history.

## Access and storage

**Decision** — Extend the issue row and add related XORM records. Append an opt-in unit in models/unit/unit.go. Use live grants and separate customer projections. Search desk content in SQL.

**Rationale** — models/perm/access/repo_permission.go checks issue versus pull access without the individual row. Filtering after pagination leaks totals. Ordinary issue creation and comment hooks must know visibility before dispatch.

**Alternatives considered** — A separate ticket system duplicates issue facilities. A private repository alone excludes public projects. Shared search documents risk returning private snippets after revocation.

## Content processing

**Decision** — Prefer plain text. Walk HTML-only messages with Go's x/net/html parser, mapping paragraphs, lists, links, quotes, code and images to escaped Markdown. Resolve CID parts locally. Use the existing attachment service and modules/queue for deferred copying.

**Rationale** — Plain text conversion loses embedded image positions. Rendering external URLs directly exposes readers. Limit network work independently of accepting text.

**Alternatives considered** — Synchronous fetch makes intake dependent on external sites. A new rendering service adds deployment overhead.

## Operational choices

**Decision** — Keep historical access under live permissions when intake stops. Use a separate address session, with the invitation lifetime as its maximum duration from redemption. For installations without incoming mail, give portal reply instructions and omit an unusable Reply-To when no pattern exists. Reject a conflicting bot username at enablement.

**Rationale** — Existing customers retain access, the web path works independently, and no existing account is repurposed.

**Alternatives considered** — Removing the unit on disable can lose grants. A normal account session grants unrelated capabilities. Requiring IMAP blocks form-only installations.
