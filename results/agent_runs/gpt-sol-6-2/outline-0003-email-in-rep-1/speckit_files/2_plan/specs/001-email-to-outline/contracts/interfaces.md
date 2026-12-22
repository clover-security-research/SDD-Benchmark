# Email to Outline interface contracts

RPC names are proposed and follow the repository's collection and team conventions. Use existing response envelopes and validation errors.

| Interface | Input and authorization | Observable result |
| --- | --- | --- |
| Provider receipt, `POST /webhooks/inbound-email/:provider` | Configured SES SNS notification or subscription confirmation, signed Mailgun raw MIME or store callback. Resolve integration within configured trust scope | Acknowledge a valid accepted or duplicate delivery after durable recording. Reject invalid authentication or malformed events. Signal retry on transient receipt persistence failure. Acknowledge terminal routing drops without revealing workspace or page information |
| Collection address mutation, `collections.emailAddressUpdate` | Collection ID or slug and enable, regenerate or disable. Manager or workspace admin. Resolve canonical collection and use its workspace | Current active address or disabled status. Enabling an already enabled collection returns its existing address. Regenerate and re-enable issue a new generation. Lifecycle actions emit audit events |
| Collection presenter | Authenticated reader | Active address only when effective enablement applies. Copy from collection menu and show instructions on Overview. Manager-only controls depend on server capabilities |
| Collection history, `collections.emailMessages` | Collection ID or slug and standard pagination. Manager or workspace admin | Receipt time, sender, subject, outcome and reported checks over 30 days. Canonical destination link and details only after an independent destination read check |
| Workspace preference | Existing team settings update conventions, admin only | Features page controls effective availability. Self-hosted availability requires provider/domain configuration. Cloud defaults on for enrolled workspaces |
| Page originals and assets | Authenticated page reader, contribution or attachment ID | Document surface links to originals. Download the original as `.eml`. Deliver copied images and attachments with current page authorization and private caching. Unauthorized requests disclose no asset bytes |
| Collection delivery address | `<collection-slug>-<token>@<domain>` with optional `+<page-url-id-or-slug>` before `@` | Resolve by envelope routing and active generation. Readable same-workspace targets append. Missing or unreadable targets use normal filing |
| Comment notification Reply-To | Stable root-thread address at the configured domain while enabled | Preserve Message-ID, References and In-Reply-To behavior. Authorized replies create normal attributed comments and reopen resolved threads |
| Page confirmation | One dispatch intent per successful file or append | To the verified sender's current account mailbox if eligible and still able to read. Include page title and link, omitted oversized files, and the prior paragraph snapshot for append when available |

Provider receipt never trusts arbitrary MIME headers for routing or authority. Public share viewers cannot retrieve source mail or email assets via forwarded download links.
