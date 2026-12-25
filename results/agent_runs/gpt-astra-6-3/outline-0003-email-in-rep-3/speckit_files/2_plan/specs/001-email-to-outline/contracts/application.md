# Application contract

Proposed authenticated POST RPCs under /api use existing validation, CSRF, policy checks, data envelopes and standard errors. Use canonical UUIDs after loading models. Never include secrets in public collection payloads.

| RPC | Input | Result and permission |
|---|---|---|
| teams.update | existing preference patch for email intake | Workspace admin only. Settings → Features → Email to Outline. Off hides controls, suppresses inbound Reply-To and drops pending intake. |
| collectionEmails.info | collectionId | Current reader gets active address or null. Show Copy email address in menu and Send email to this collection in Overview only when active. |
| collectionEmails.enable, .regenerate, .disable | collectionId and expected current address ID for replacement or disablement | Same-team admin or collection Manage. Return new ID and mailbox or null. Reject stale changes with conflict. Audit each change. Explain reader contributions in Email to collection. |
| collectionEmails.recent | collectionId, limit, offset | Same management policy. Newest first across address generations for 30 days. Return receipt time, sender, subject, checks, outcome and reason. Include target title and link only after read authorization. |
| emailContributions.list | documentId, limit, offset | Current reader gets sender credit, time, section and View original message action per contribution. |

Recent outcomes include Filed, Added to page, Unknown sender, Address turned off, No access and Failed. Suppress target-derived details for inaccessible pages. Stream GET /api/emailContributions.file?id=UUID through current parent page authorization with private, no-store caching, safe disposition and no MIME sniffing. Serve .eml as download. Apply identical checks to derived files and block generic redirects.

## Address and outbound behavior

Match the configured domain and stored collection-slug-token exactly after normalizing the base mailbox. Reserve reply+token for conversations. Never reinterpret malformed replies as capture. Parse a final +page as ten case-sensitive URL ID characters or a full slug ending in that ID. Missing, foreign and unreadable targets share the same fallback and response.

Keep Re: and Fwd: or use Untitled. Display “Sent by <sender> via email” with distinct filing actor in activity. Append a workspace receipt date (UTC fallback) and subject heading. Send one automatic title and link confirmation to the matched mailbox with eligible excerpt and warnings. Suppress on lost access. Mark automated mail to prevent loops. No opt-out for these receipts. Comment notifications share root Reply-To across recipients while retaining Message-ID and References. Text-only replies use the actual sender. Empty or unavailable replies do nothing and generate no confirmation.
