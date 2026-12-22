# Live Data Tables Data Model

## Document block and binding

A live table node has a document-local UUID, a source reference, a format and optional JSON array path, ordered source column keys with display labels, and refresh policy (5m, 15m, 1h default, 6h, daily, manual). Managed sources reference a connection UUID and relative request target. Quick links use public HTTPS URLs without userinfo. Sheets references identify the spreadsheet and range, credential owner and recorded range grant. Configuration participates in document revisions. Rows, publication grants, credentials and diagnostics live on the server.

The binding projection is keyed by canonical document UUID and block UUID and indexed by source and due activity. It stores workspace, verified configuration generation, binding status, source authorization generation, fetch key and authenticated last-view time. Compare against current document configuration before use. Within-workspace moves retain the existing binding; selection/rebinding honors current collection scope. Fresh IDs and destination checks apply to paste, duplicate, templates and imports. Rebinding across workspaces requires setup. Removing a block removes its active schedule and publication grants. Configuration imports are untrusted and cannot confer a grant by supplying its identifier.

## Data connection and Google grant

A connection has UUID, workspace, creator, name, base URL, auth kind and encrypted auth fields, optional identity forwarding, allowed collection IDs, internal reach preference, source generation, and deletion time. An admin sets credential placement and rotates by replacing encrypted fields. Authorization, destination or identity changes invalidate the old fetch key. Preserve a non-secret tombstone for retention and erase credentials on deletion. Validate HTTP(S), require TLS for credentials and identity, and reject unapproved destinations on each hop. Store allowlist defaults in instance configuration with a scoped workspace setting.

Google grant records member and workspace IDs, provider subject, encrypted token material, state and generation. An exact authorized spreadsheet/range record binds that grant to a table configuration change. Routine mapping or schedule updates preserve the owner. Source changes require current owner approval or a successful “Use my Google account” flow. Revocation, suspension and workspace removal revoke fetch eligibility immediately. Recoverable disconnection prompts reconnect. Ownership loss prompts reassignment, with incoming owner range consent required before use.

## Result, inspection and publication

A fetch key is a versioned canonical digest of workspace, source kind and generation, normalized upstream request, format and row selectors, column mapping and authorization context. Authorization context includes credential owner/grant generation where applicable and signed-in viewer UUID plus identity generation for personalized requests. Schedule, display sorting and block identity are excluded. Equivalent reusable mappings share a result. Store bounded mapped rows, column schema, last successful time, row/byte counts and truncation reason in PostgreSQL. Use an indexed key and monotonically fenced attempt sequence so late jobs cannot overwrite new results. Preview uses a separate ephemeral attempt and has no published result write.

Inspection records are keyed by fetch context and attempt sequence with timestamp, method, redacted URL/headers, response status, duration, parse outcome and optional sanitized excerpt. Retain only the latest attempt per context and prune with unreferenced results. Validate editor access and source and viewer context on every inspection. Store cURL-safe placeholders in place of sensitive arguments and shell-quote rendered values.

Publication grants bind share ID, document/block ID, configuration generation, publication actor and approved shared context. Revoke on share/audience or relevant configuration changes. Public/open shares resolve eligible common results using current share policy and the grant where required. A signed-in export may resolve its own personalized result. Only the requested audience's authorized snapshot can be selected.

## Lifecycle

| Trigger | Following state |
| --- | --- |
| Insert or import | Authorized binding with no current result, or setup required |
| Eligible successful retrieval | Fresh or empty result, with update time and optional truncation |
| Freshness interval elapsed | Stale, retain rows and update time, enqueue only where allowed |
| Failed retrieval | Retain last eligible success, update sanitized attempt only |
| Mapping, source or audience changes | Re-evaluate key and grants, suppress unrelated rows |
| Connection deleted or Sheets owner unavailable | Stop fetches, freeze last eligible result against original binding and audience for 30 days from removal, with early Sheets removal available to admins |
| Reauthorization or reassignment | Resume with new authorization key and suppress superseded frozen rows |
| Expiry | Hide frozen rows immediately on read and clean up asynchronously |

Viewing a result always rechecks current document/share access. Reusing a persisted snapshot never grants access to another document, workspace, or viewer. Coordinate lifecycle updates and job publication through transactions and generation checks. Enqueue follow-up work after commit.
