# Service Desk Research

## Issue storage and disclosure

- **Decision.** Use ordinary issue and comment rows with explicit protected markers. Apply shared object policy for agents and verified participants. Generic lists and global search exclude desk issues by default. Authorized desk search uses scoped queries, and direct issue and comment integrations use role-specific projections.
- **Rationale.** Ordinary issue rows preserve indexing within the repository, milestones, labels, projects and assignment. Repository visibility alone cannot express participant access or internal notes. Desk-only grants belong to a separate organization team unit. Apply policy before pagination and counts. Keep restricted text out of generic external indexes and use scoped database search for authorized desk content. GitLab demonstrates email tickets and external participation. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/using_service_desk/)
- **Alternatives considered.** Separate ticket storage duplicates issue workflows. Private repositories alone cannot enforce participant access within a desk or support public desk repositories.

## Mail routing, identity and retries

- **Decision.** Extend the existing incoming dispatch in `services/mailer/incoming/`. Resolve exact generated destinations before interpreting thread headers, with uniqueness across intake and request names and preservation of existing personal token routes. Bind outbound message IDs to desk and request. Use canonical mailbox membership for customer access and require trusted mailbox proof for agent email actions.
- **Rationale.** A hyphen-delimited slug is ambiguous when owner or repository names contain hyphens. Exact claims and guarded request address allocation avoid guessing. An asserted From address can associate an account for attribution but cannot confer its permissions. Use an agent-specific unguessable reply capability delivered only to the verified agent mailbox, bound to the mailbox and request, and recheck current agent access. Customer reply addresses and forwarded customer thread headers carry no agent authority.
- **Alternatives considered.** Splitting address strings or trusting From would allow misrouting or inappropriate role grants. A separate inbound mail server would duplicate the existing IMAP path.

## Form, portal and uploads

- **Decision.** Use Go templates and existing form validation, CSRF, captcha and upload rules. Email an opaque one-use sign-in token and consume it on an explicit confirmation POST. Give the resulting session mailbox scope with a fresh check of membership on each request. Use existing account email queries for primary and activated secondary address history.
- **Rationale.** An explicit confirmation makes ordinary link previews harmless. Existing Gitea sessions remain account sessions. GitHub illustrates structured issue intake and account-scoped support history. The Gitea spec also requires an accountless mailbox flow. [GitHub issue forms](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/configuring-issue-templates-for-your-repository) · [GitHub Support tickets](https://docs.github.com/en/support/contacting-github-support/creating-a-support-ticket)
- **Alternatives considered.** Mandatory accounts would prevent accountless customer intake. Permanent ticket URLs would expose access through ordinary link sharing.

## Rendering and remote images

- **Decision.** Convert sanitized HTML to readable Markdown with local attachment references. Fetch remote images through the instance proxy configuration and a desk-specific public-destination policy built on `modules/egress/`, covering redirects and resolution at the connection boundary, including proxy-side resolution, with bounded time and bytes. Use a fallback when the configured proxy cannot enforce public destinations. Strip original image fetch URLs from renderable content and render a local fallback on failure.
- **Rationale.** An agent should be able to read a report even when its assets are unavailable. Enforce existing upload limits alongside the desk thresholds and use safe diagnostics with credentials and query secrets removed.
- **Alternatives considered.** Rendering original HTML or loading remote images in agent browsers would expose browsing activity and bypass instance controls.

## Engineering handoff and integration delivery

- **Decision.** Use an internal scoped workflow keyed by source issue ID. Recheck source agent permission, same owner and target issue eligibility. Create or resolve labels, create the engineering issue and link transactionally, and notify after commit. Allow support to see only the link projection and mirrored internal events. Authorize desk webhook subscriptions explicitly and recheck their scope before delivery.
- **Rationale.** Scoped creation handles newly created and private targets without repository membership. Standard webhook credentials or successful subscription creation alone cannot authorize unrestricted delivery to a destination. Use a configured, revocable agent principal for protected subscriptions. Suppress participant identities, bodies and attachment data from generic events and send internal notes only through authorized agent views.
- **Alternatives considered.** Granting the agent access to the engineering repository expands privileges. Copying the request thread would broaden disclosure. Treating all webhooks attached to the desk repository as authorized would inherit public repository assumptions.

## Transaction and lifecycle decisions

- **Decision.** Use `db.WithTx` and portable conditional updates or unique constraints as described in the backend guide. Fetch IMAP mail without setting Seen and acknowledge processing after persistence. Persist a deduplication claim with the issue or comment and a durable logical mail intent. Use per-recipient stable outbound IDs across retries. Preserve request privacy when intake is disabled. Existing participants retain portal access and existing agents retain access to protected history.
- **Rationale.** IMAP redelivery and concurrent escalation are normal. Database uniqueness guarantees one logical operation. SMTP acknowledgement after an uncertain send can still result in transport-level duplicate delivery, so validate the normal staging delivery outcome and preserve stable message IDs across retries. Feature toggles must never turn protected records public.
- **Alternatives considered.** In-memory deduplication loses state on restart. Removing visibility metadata on disable would disclose existing history.
