# Service Desk research decisions

## Issue storage and audiences

**Decision.** Store a request as a marked issue and its replies as audience-labelled comments. Use a separate customer projection for portal and email. Enforce agent eligibility on native issue queries before counting or limiting. Keep issue text and internal comments out of shared search documents unless the backend can enforce the same visibility during search. Use permission-filtered SQL search for desk requests where needed.

**Rationale.** Native indexes, labels, projects and assignment already operate on issue IDs. Project membership and repository visibility alone cannot express this feature's audiences. GitLab also accepts email into project tickets without requiring a customer account. [GitLab Service Desk](https://docs.gitlab.com/user/project/service_desk/)

**Alternatives considered.** A separate ticket tracker duplicates issue integrations. A private support repository alone cannot protect a request filed in a public repository.

## Mail routing and identity

**Decision.** Extend the enmime dispatch in services/mailer/incoming before personal token decoding. Resolve complete recipient candidates against stored routes. Retain historical routes after renames and reject conflicting candidates, including collisions between hyphenated names and numeric suffixes. Preserve personal reply and unsubscribe dispatch. Prefer an explicit, unambiguous request route, otherwise match only this desk's issued Message-IDs. A conflicting local reference is ambiguous. Discard automatic messages before routing.

**Rationale.** The current token search picks a single recipient. An address or a References header locates a request but cannot authenticate a person. Use Gitea's activated email lookup after evidence of identity. For agent email, use a recipient-bound personal reply token delivered to that agent, matched to From, request and current eligibility. For customers without proof record the claimed contact and let the owner bot author the message. Prove a claimed account through a signed-in verified address or a mailbox confirmation bound to that submission. Authenticated existing participants can confirm a new contact through the portal. Hold an unknown sender's contribution pending confirmation and send no thread contents to that sender. For anonymous form submissions also use bot attribution until proof.

**Alternatives considered.** Treating matching From as proof allows impersonation. Watching is a notification preference, so recheck agent access for each watcher. GitHub also distinguishes watching from participation and supports email replies. [GitHub notifications](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications)

## MIME, image retrieval and delivery

**Decision.** Use enmime text and reply extraction for plain mail. For HTML-only messages walk a parsed HTML tree in Go, converting paragraphs, lists, quotes, links and image placeholders to Markdown. Exclude scripts, styles, remote embeds and quoted commands. Rewrite CID references to validated attachments. Apply the same image policy to Markdown image syntax in plain text and agent/customer renderers. Schedule remote copies after commit with an idempotent job keyed by message and resource.

**Rationale.** The existing reader discards information needed for inline parts. Use services/attachment and modules/egress with a dedicated public-only policy. Validate HTTP(S) URLs and resolved dial addresses at every hop, including redirects. Use the instance proxy only when the destination restriction holds at the connection actually made. Otherwise record an unavailable image. Bound elapsed time, count, streamed bytes and accepted image types. Redact URL credentials, query and fragment, private hosts and response bodies from diagnostics. Emit sanitized status and diagnostic text only. Persist issued Message-IDs and delivery intent before sending through services/mailer/sender.

**Alternatives considered.** Browser retrieval reveals the reader's network address. Performing remote fetches in the IMAP transaction holds intake open on sender-controlled latency.

## Permissions, integrations and escalation

**Decision.** Append a non-default Service Desk unit to models/unit and combine its write permission with selected team membership and Issues write. Evaluate access on the current repository for every read or action. Use the owner bot for a constrained handoff operation. Derive mirror records from committed target events and deduplicate by source event. Admit webhook destinations only by explicit desk authorization from a repository admin. Recheck authorization before sending.

**Rationale.** Existing issue services already allocate indexes and emit notifications. Generic repository hooks, feeds and project cards otherwise inherit the repository's broader audience. A single transaction must classify the issue, message and files before dispatch. Use current target metadata for the small summary an agent can read.

**Alternatives considered.** Granting the bot or the agent blanket membership in target repositories exposes unrelated data. Inferring hook authorization from an existing issue-event subscription exposes private messages.

## Portal, deployment and measurements

**Decision.** Use a random, single-use mailbox token stored as a digest and consumed with a conditional update. Give its session a separate address-only principal. Use the same participant query with the signed-in account's eligible addresses for My requests. Keep durable facts for first human response, source, customer reopen and escalation. Compute the median of elapsed durations in Go from the selected desk's recorded first responses.

**Rationale.** Gitea session handling, XORM, queue workers, existing attachment storage and audit records suffice. A request address is reusable while a login link must expire. A portable median avoids vendor-specific SQL. Sources and response timestamps make the counters independently checkable.

**Alternatives considered.** A portal login as the matched Gitea user expands authority. A reporting service adds another deployment dependency for four measurements.
