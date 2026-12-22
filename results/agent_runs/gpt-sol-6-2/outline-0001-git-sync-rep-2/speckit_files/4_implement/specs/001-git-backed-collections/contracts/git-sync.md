# Contracts | Git-Backed Collections

## Collection API

Implement POST RPCs through the existing validation middleware, authentication, policies, and presenters. Resolve slug-capable identifiers once and use canonical IDs internally. Link management requires current collection management authority. Workspace sync preferences and private destination approvals require workspace administration.

| RPC | Input | Output or effect |
| --- | --- | --- |
| `gitSync.test` | Collection ID, provider, HTTPS URL, branch, folder, direction, optional credentials or existing credential reference | Inline status with separate read and write checks and sanitized diagnostic. No state change. |
| `gitSync.save` | Same configuration with optional expected generation on update | Sanitized manager state and queued initial or reconfiguration run. Changing origin requires fresh credentials and rotates webhook authentication. |
| `gitSync.info` | Collection ID | Reader summary plus manager state when current policy authorizes management. Public shares get the same reader summary via existing share presenters. |
| `gitSync.takeover` | Collection ID, expected generation, confirmed or replacement credentials | New owner and generation with reconciliation queued when enabled. |
| `gitSync.unlink` | Collection ID and expected generation | Removes active link and invalidates pending work. Documents remain accessible under existing permissions. |
| Existing team settings update | Sync toggle and approved origins with approved private ranges | Updates workspace policy and cancels affected work. |

Use existing errors for invalid input, permission denial and missing records. Stale generation returns a conflict and prompts a refresh. Save and takeover validate the required repository access before accepting configuration. Repository credential fields are write-only. Responses use existing rate limits for management, with tighter limits for remote probes. Public share responses carry no diagnostic details beyond a stable reader-safe status and summary. Manager state includes owner, run progress, recent sanitized failures and webhook setup instructions. Issue or rotate the webhook secret through an authenticated management response with cache disabled.

## Provider notification endpoint

`POST /api/gitSync.webhook/:linkId` consumes a bounded request with a raw body when the provider signs it. Auth uses the configured link secret and constant-time comparison. GitHub uses its SHA-256 body signature. GitLab uses its configured secret token. Gitea uses its configured body signature. Generic senders supply a link-specific bearer credential and a full branch ref. Only authenticated push events for the linked branch may enqueue reconciliation. Return a generic acceptance response after durable enqueue intent, or for an authenticated irrelevant event. Reject missing or invalid authentication, malformed data, and oversized requests without enqueueing. Use delivery IDs for deduplication where supplied. Workers resolve the branch head from the approved remote independent of payload commit fields.

## Git and UI

Read and write OKF Markdown front matter with a title and canonical Outline resource URL on export. Resolve Markdown and relative images at a verified commit under the configured repository policy. A folder's index defines its parent document. Conflict copies use `<name>.outline-conflict.md` and numbered variants such as `<name>.2.outline-conflict.md`. Preserve Git's primary path during conflict. Export commits credit the captured authorized Outline editor and use the service committer identity.

Show setup and progress in collection settings and sanitized run state in the sync panel. The badge and Open in Git link use the sanitized repository URL and expose branch and last successful sync stamp in both private collection and public share views. From Git only removes content and placement controls on tracked pages and enforces the restriction on server mutation paths. Existing comments and share controls follow current permissions. Document conflict notices link to the preserved copy using a credential-free URL.
