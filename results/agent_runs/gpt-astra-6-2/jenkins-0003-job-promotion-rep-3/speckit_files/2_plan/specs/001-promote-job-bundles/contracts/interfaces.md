# Promotion UI, remote access and CLI contract

All names below are proposed interfaces. Let D be the Jenkins root or destination folder URL, including its context path and normal Stapler job segments. Use a folder action at D/promotion and the same service for all entry points. Reserve root imports for administrators. Enforce destination Create and the manual operation permissions, including Configure for each existing item to be overwritten. Check ancestor visibility and item type applicability under the current authentication. Perform current checks at both preview and apply. UI visibility never grants endpoint access.

| Operation | Request and result |
| --- | --- |
| Export bundle | POST `<item>/promotion/export` with passphrase in form body. Return application/zip attachment with .jbundle extension after checking each included item. |
| Import bundle | POST D/promotion/import multipart fields bundle and passphrase. Return preview JSON. Only a token-authenticated client may add apply=true to request immediate ordinary apply or a protected request. |
| Promote from… | GET D/promotion/sources lists available source names. POST D/promotion/browse with source and path delegates tree lookup. POST D/promotion/preview with JSON source and paths stages the linked selection. |
| Review or apply | GET D/promotion/previews/{id} renders classification, per-path side-by-side masked diff and dependency warnings. POST D/promotion/previews/{id}/apply with the reviewed revision applies or opens one protected request. Bind preview to initiator, destination and expiry. |
| Manage links and protection | Folder Configure permits POST D/promotion/settings and POST D/promotion/test-source. Display verified fingerprints. Overall/Administer permits POST at the source root promotion/trust endpoint to accept or revoke a target's verified key and scope. |
| Promote to… | Navigate to D/promotion/handoff with a configured source identifier and item name. Treat both as untrusted suggestions. GET renders a landing page under the signed-in destination session. A crumb-protected target POST stages the populated preview using the known source. Login may resume the landing page. Handoff never accepts a callback URL, upload, credentials or an apply instruction. |
| Requests | GET D/promotion/requests and GET D/promotion/requests/{id} return authorized summaries/details. POST .../{id}/refresh accepts only the requester of an open linked request. POST .../{id}/approve requires a different eligible user and the current review revision. Show the same-list/latest-source approval rule before submission. |
| History | GET `<item>/promotion/history` shows item-scoped successful changes to Item/Read holders. Apply configuration visibility checks before returning manifest fields or masked diffs. |
| Controller interfaces | Signed tree and pull requests and receipts follow [the transport contract](transport.md). |

Use Jenkins session authentication with crumbs on mutating web requests and Jenkins' normal API-token authentication for automation. Keep secrets out of URLs. Responses carrying previews, diagnostics and archives use private, no-store caching. JSON preview fields include id, revision, expiresAt, destination, items (path, action, maskedDiff, warnings), protectedFolders and allowedActions. Place secret change indicators beside the literal mask ••••. Request responses carry id, state, requester, approver if present, original expiry, reviewed revision and masked applied diff when available. Scope listings and error details to caller visibility.

Return 200 for a preview or completed apply and 202 for pending review. Use 400 for malformed input or bundle authentication failure, 403 for denied visible operations, 404 for inaccessible objects, 409 for stale revision, changed selection or concurrent state conflict, 410 for an expired stage, 413 for size limits and 422 for incompatible or unloadable configuration. After failed apply report rollback status without reporting successful changes. A retry of the same completed request returns its recorded result to an authorized client.

## Jenkins CLI

Register commands as CLICommand extensions using args4j and the built-in authenticated client. Use stdout for ZIP or JSON, stderr for diagnostics and standard Jenkins CLI exception-to-exit-code conventions. Example invocations below omit the normal java -jar jenkins-cli.jar prefix. A passphrase file is read on the client side and sent over the authenticated encrypted channel, never interpreted as a controller filesystem path. Implement explicit client-side handling for the local option and an interactive no-echo prompt when omitted. Keep archive bytes separate from the secret input.

```text
export-bundle team/job --passphrase-file local-pass > release.jbundle
import-bundle sandbox --passphrase-file local-pass < release.jbundle
import-bundle sandbox --preview-id ID --revision REV --apply
import-bundle sandbox --passphrase-file local-pass --apply < release.jbundle
list-promotion-requests release
approve-promotion-request release ID --revision REV
```

Require API-token identity for the combined upload-and-apply form, with the same protected-folder behavior as multipart apply=true. Authenticate preview ownership for the staged apply form. Respect caller attribution across all transports. Provide Jenkins CLI help and localized UI labels. Publish migration and scripted examples using the same public interfaces.
