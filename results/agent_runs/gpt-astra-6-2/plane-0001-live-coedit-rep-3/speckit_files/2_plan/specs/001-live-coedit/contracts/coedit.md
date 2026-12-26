# Co-edit interface contracts

All additions below are proposed, gated interfaces. Existing clients continue with the current protocol for legacy pages. For an activated page, negotiate a compatible client or return an upgrade-required result before any legacy write.

## Connection, delivery and offline recovery

Use the existing Live WebSocket at `/collaboration` under the configured Live base path. Authenticate each join/reconnect with the session, verify claimed identity, then ask Django's workspace/page `live-access/?action=view` on the primary. Bind the returned read/write capability to this connection and canonical page. Published clients exchange an active publication binding for a page-specific read-only session. Return authorized baseline plus sequence or a contiguous tail, current presence, and the preceding five minutes of visible activity.

| Message | Contract |
|---|---|
| submit | Protocol version, bound page, change UUID, dependency position and binary Yjs update. Only writers may send content. Hold causally unready updates locally for ordered retry, returning dependency-needed without acknowledging. Prohibit alternate raw sync, title and stateless mutation paths from bypassing validation. |
| committed / ack | After database commit send ordered (page, sequence, update) to authorized subscribers and (page, change UUID, sequence) to sender. A matching retry gets its original receipt. Read-only sessions can submit awareness only. Fill sequence gaps from durable storage on every reattachment and periodic head check. |
| rejected | Typed forbidden, invalid-message, too-large, dependency-needed, conflicting-id or retryable-unavailable response. No shared mutation on error. Authenticate before looking up receipts. A denied client retains its outbox and identity-specific local view. |
| awareness | Accept only validated positions/selection/section and server-bound connection identity. Send current and recent entries projected per recipient, with authorized display name/avatar and email only when profile rules allow it. Public entries omit email and use anonymous guest identity when no public profile exists. |
| projection | Request by host revision and node handle. Return a resolved subtree or the same generic unavailable atom for inaccessible, deleted, cyclic and over-depth targets. Process page and issue sources individually. On source update/grant change re-resolve active projections. Never put resolved content in shared updates or outboxes. |

Set configurable frame, decoded document, operation and rate budgets before applying data. Start with a 1 MiB update cap, use existing API page-size policy for accepted projections, and split large legitimate local transactions at supported causal boundaries. Validate on an isolated, bounded worker with a copy of committed state and enforce schema, node attributes and allowed shared types. Reject invalid changes before applying to the room.

A grant change establishes a delivery barrier before the policy change becomes effective. Mark the scope closing, block new admissions and commits, and have every serving instance pause affected sends, discard queued output and acknowledge the barrier. Use leased instance registration and fail closed on loss of the control channel or lease. Wait for acknowledgements or lease expiry before completing the policy change. Advance the durable generation in the policy transaction, then resume only freshly authorized connections. Order concurrent joins against this barrier. Recheck the generation in the commit transaction. Apply the same fence to source projections and identity visibility changes.

## Page HTTP operations

Member paths below are relative to the existing `/api/workspaces/{slug}/projects/{projectId}/pages/{pageId}/` prefix. Resolve the active project link and current reader for every request. Use 401 for missing authentication and the existing non-disclosing 404 for hidden resources. Error bodies provide a stable code.

| Operation | Request and result |
|---|---|
| GET versions/ and versions/{id}/ | List dated revisions and preview a page-scoped revision through the audience resolver. Preserve legacy entries. |
| POST versions/{id}/restore/ | Writer supplies operation UUID and observed base position. Return committed sequence and restore revision UUID. Retry gives the original result. Reject foreign revisions or unavailable restore bases explicitly. Broadcast a normal committed change. |
| GET changes/?after={position}&limit={n} | Position binds page and sequence. Freeze the current high-water mark on first read. Return ordered changes strictly after input, next position and a continuation bound to that upper bound for additional batches. Limit defaults to 100, maximum 500. The last next position starts a fresh poll. Current position returns 200 with an empty array and identical position. Foreign, malformed and future positions return 400 invalid-position. Expired position returns 410 baseline-required with authorized baseline location. |
| GET baseline/ | Return coherent Yjs state and position from the same page head. Client durably saves them together, reapplies its own pending updates and retries after current authorization. |

The mobile storage adapter supports atomic save of local edits, receipt application and baseline replacement, keyed to the signed-in account. Mobile reads can use HTTP alone. Expose writer submissions through an authenticated POST changes/ using the same submit validator, receipt and capability checks as Live. A native consumer must pass the restart/reconnect scenarios in the validation guide.

## Export and audience interfaces

Extend the existing Live POST `/pdf-export` for an authenticated page reader with optional revision and template IDs. Keep legacy request fields compatible. Derive computed fields and access from server records. Add a published-page download route under the Space publication anchor with its own page binding, and an internal authenticated archive render operation bound to the Vault job's authorized audience. Public or member inputs cannot select an archive identity. All three use one projection and rendering implementation.

Freeze host and accessible source versions under a consistent database read for each export. Authorize attachment IDs against the audience. For public images, allow permitted HTTP(S) destinations only, validate and pin the actual public destination on every connection and redirect, exclude private/reserved addresses and strip credentials. Bound bytes, decoding dimensions, redirects and duration. Render failed media as positioned placeholders. Render supported diagrams without remote code or resource loading.

Validate template ownership, entitlement, declared fields and allowlisted operations. Run evaluation in an isolated worker without network, filesystem or dynamic code, with bounded input, output, memory and recursion. Terminate after two seconds of evaluation, separately from media and pagination. Success returns a complete application/pdf attachment. Unsupported layouts or exceeded budgets return 422 with field or budget guidance and no PDF bytes. Recheck all affected audience generations before sending the buffer, rerender or deny on change.
