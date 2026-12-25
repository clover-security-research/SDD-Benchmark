# Promotion interfaces

## Controller actions

Attach a Stapler action named `promotion` to eligible jobs and folders through `jenkins.model.TransientActionFactory`, and a root action for the administrator import surface. The destination is the item addressed by the route. Resolve item names using Jenkins full names and authorize the resolved item. Jelly pages use localized labels, escaped text and the same service methods as HTTP and CLI. All POST operations reached through a browser use Jenkins crumb protection. API-token requests use existing Jenkins authentication and crumb handling. Attribute the operation to the authenticated principal.

The following paths are relative to the addressed object's `promotion/` URL. POST bodies use JSON unless indicated. `apply` defaults to false. Session UI submits an explicit apply action after preview. The authenticated scripting interfaces also accept `apply=true` on import and pull.

| Method and path | Input | Success |
|---|---|---|
| POST export | Form containing selection beneath this item, secret mode and, for portable secrets, passphrase | Stream attachment with .jbundle extension. Check every visible included item's ExtendedRead and export authority before sending bytes. |
| POST import | Multipart fields bundle, optional passphrase, optional apply | Preview, committed result or pending request. Root requires Overall/Administer. |
| POST browse | Link identifier and optional in-scope parent | Immediate visible children with relative path and item type. |
| POST pull | Link identifier, selected relative paths, optional apply | Fetch from accepted source, then follow import outcomes. |
| GET previews/{id} | Requester's authenticated destination context | Current staged preview with identifier, revision, expiry and item rows. |
| POST previews/{id}/apply | Expected preview revision | Apply once or return a pending request for the whole batch. |
| GET requests; GET requests/{id} | Destination context and optional state filter | Authorized request summaries or a filtered detail view with revision and expiry. |
| POST requests/{id}/refresh | Expected revision | Requester refreshes open linked request in place. Return new preview and original expiry. |
| POST requests/{id}/approve | Expected reviewed revision | Reauthorize requester and reviewer, re-pull linked content and re-evaluate impact. Return applied result or a revised open request that needs approval. |
| GET history | Addressed item's Item/Read | Committed item entries with requester, reviewer, time and source. Filter manifest and masked diff by current visibility and configuration access. |
| POST settings | Folder configuration and protection toggle | Folder Item/Configure required. Changes affect future checks, including pending applies. |
| POST links/save; POST links/test | Folder link name, URL and scope proposal | Folder Item/Configure required. Test returns observed identity and status. Editing a trust-bound field requires acceptance of the new binding. |

Preview rows contain destination path, type, create/update/unchanged, escaped side-by-side configuration, secret change markers shown as ••••, omissions, and accessible dependency warnings. Return a blocking validation issue when a required omitted value has no destination value. Resolve permissions across the complete batch before revealing differences. A committed result identifies affected items and their outcomes. A held result gives request ID, revision, state and expiry. The apply and approve operations serialize transitions and return the existing applied result on a repeated successful submission. Protect handles from cross-user access.

HTTP 200 indicates a completed read, preview, refresh or apply. HTTP 202 identifies a newly held or revised open review. Use 400 for malformed input, 413 for size limits, 422 for unusable configuration or bundle, 409 for stale revisions, target drift or trust changes, 410 for expired staging or review and 502 for unavailable linked sources. Use the existing security realm's authentication entry point for anonymous browser users and 403 for insufficient rights. Hide undiscoverable objects with 404. JSON errors carry a stable code and sanitized message and include a path only when visible. Protect downloadable bundles, previews and secrets with private no-store responses.

## Linked controller protocol

1. An administrator configures permitted outbound HTTPS destinations. Folder owners define a named source and compare its observed controller fingerprint. Use the existing RSA instance identity public key, require TLS verification, and fail linked operations if the provider is unavailable. Build the proxy-aware client with `hudson.ProxyConfiguration.newHttpClientBuilder()` and automatic redirects disabled. Check the scheme, authority, port, resolved addresses and connected destination on each hop, including proxy routing. Bound redirect count and timeouts. Send signed requests only to the accepted participant. The test UI displays safe status categories and at most 2 KiB of sanitized diagnostic text for permitted endpoints. Exclude raw bodies, credentials, headers and exception dumps.
2. At the source controller's management page, Overall/Administer compares the verified target fingerprint, confirms the target folder, selects the source subtree, and explicitly grants or withholds recoverable-secret access. Persist the fingerprint pair, destination binding, exact source scope, grant ID, secret authority, acceptance time and administrator identity. A folder link refers to that grant. Rekeying or expanding the binding requires new acceptance.
3. Provide dedicated machine POST endpoints under `promotion-peer/v1/` for tree and pull. Authenticate signed requests using the accepted target key and established signature libraries. Bind method, operation, body digest, both controller identities, grant, destination folder, selected paths, issue time and a unique nonce. Reject signatures beyond five minutes in either direction and atomically reject reused nonces for their acceptance window. Authenticate and bind the response to this request, operation and recipient. Tree and export run with the accepted limited source grant and visibility, including the separate secret-transfer bit. Restrict any machine authentication integration to these endpoints and protocol. Ordinary user cookies do not authorize a peer request.
4. Promote from… on a linked destination browses the shared tree and submits a pull. Promote to… on a source offers only accepted destinations. Browser navigation carries a short-lived opaque selection handle bound to source, target, destination folder and selected item. The GET landing page authenticates the destination user, preserving intent across sign-in. A crumb-protected POST opens the target preview by pulling the selection through the accepted link. Apply is a separate target action. A target release lead can start a direct pull under their own identity. Source sessions, tokens, passphrases and bundles never travel in browser URLs.

## CLI, administration and audit

Implement args4j commands as server-side `hudson.cli.CLICommand` extensions. Use the CLI transport authentication, keep stderr for diagnostics, and use Jenkins CLI exit conventions. Binary export writes only the archive to stdout. Import and inspect consume stdin. For a passphrase and archive on the same stdin, provide an explicit `--framed-input` mode with a four-byte big-endian UTF-8 passphrase byte length (maximum 4096), the passphrase bytes, then archive bytes through EOF. A client-side wrapper can prompt without echo and construct this stream locally. File paths and passphrases are never resolved on the controller from CLI arguments.

| Command | Behavior |
|---|---|
| export-bundle ITEM [--include-secrets] | Redacted by default. With secret authority, read the passphrase from stdin and write a file-mode bundle. |
| import-bundle DEST [--framed-input] [--apply] | Read the bundle, return the same JSON preview, committed result or held request as multipart import. |
| bundle-inspect [--framed-input] | Validate archive structure, digest and available authentication data. Output manifest, omissions and dependencies. Never print protected values. |
| list-promotion-requests DEST [--state STATE] | Emit the permitted request summaries. |
| approve-promotion-request DEST ID --revision REV | Approve exactly the revision shown, subject to the same checks as HTTP. |

Expose limits and expiry in GlobalConfiguration with Overall/Administer. Publish a post-commit extension notification with stable operation ID, item identifiers, requester, reviewer and filtered audit evidence. Aggregate successful exports, imported creates/updates, pulls, requests opened/approved/expired, and preview-to-apply median. FINE logging records correlation ID, stage and safe status. Keep payloads, credential values, passphrases, signatures and handoff handles out of logs and metric labels.
