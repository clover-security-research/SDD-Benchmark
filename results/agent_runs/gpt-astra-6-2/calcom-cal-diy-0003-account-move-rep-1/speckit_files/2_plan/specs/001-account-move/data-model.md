# Account Move data model

## Move records

These are proposed logical records in PostgreSQL. Opaque identifiers identify private storage objects. Raw bearer links, API keys, passwords, connection contents and booking answers have no place in move metadata.

| Record | Fields and relationships | Integrity and lifecycle |
| --- | --- | --- |
| Export | ID, owner User, generation, created/expires timestamps, state, digest of high-entropy download token, blob key, byte size | One current generation per owner. Creating a replacement retires the previous generation atomically. A worker publishes a completed object only if still current. Serving checks current generation, ready state and expiry on each request. Delete, replace and expire revoke access before asynchronous blob removal. |
| Import input | ID, upload/pull/conversion, safe source description, private blob key, content digest, size, received/expires timestamps | Immutable validated copy, encrypted at rest. Purge after 30 days, including expired previews. Replaying references the original expiry. Digest binds preview to bytes, never attests to identity. |
| Import batch | ID, instance admin, timestamps, child import IDs | One child per bundle with independent target, outcome and invitation. Derive aggregate status from children. |
| Import attempt | ID, parent attempt on rerun, optional batch, initiator or short-lived signup claim, target User when established, path, input ID, approved preview revision, approved role/lock for admin creation, status, timestamps | Confirmation atomically claims a single preview. Recheck flag, account authorization, registration/identity and collisions. Changed authorization or a different proposed identity/name/access decision requires a refreshed preview. Bind signup report to the created user. Retain redacted reports separately from input. |
| Step result | Attempt ID, ordered step, state, lease/version, started/completed times, counts, warning codes and inert redacted diagnostics | Unique per attempt and step. Commit record changes, mappings and successful checkpoint in one transaction. Count skipped conflicts separately within skips. Failed work rolls back before independently recording its error. |
| Source mapping | Destination user, canonical source instance and source account ID, entity kind, source record ID, local record ID, assigned name/slug where applicable, last applied snapshot/version | Composite source identity unique within the target. Persist across attempts and inputs so edited and newer snapshots resolve to the same objects. Recheck the local row's owner at every use. |
| Invitation delivery | New user ID, invitation purpose, idempotency key, queued/delivered state | Enqueue with account creation using a unique user/purpose key. Reuse a stable delivery key at the mail boundary, reconcile ambiguous delivery before retry. Never attach invitations to a replay of the profile step. |

Export states are preparing → ready or failed. Any current export can be revoked or expire. Import states are receiving → preview-ready → queued → running → complete, complete-with-warnings or failed. Invalid input ends before account changes. A rerun creates an attributable attempt against the same authorized target and input. Expired input requires resubmission. Serialize writes per target across attempts, fence expired worker leases, and prevent a stale retry from overwriting a newer applied source snapshot. Only the active attempt can advance its checkpoints.

## Portable records and destination rules

Use versioned JSON schemas and explicit Prisma projections for every section. Source IDs are references within the declared source namespace. Never pass them through as destination foreign keys. Reject invalid required identity, ambiguous duplicate source IDs, invalid field types, invalid timestamps/ranges, and unsupported versions before confirmation. Original manifest counts describe the export. Missing event-type or booking items in an edited bundle leave destination rows intact.

| Bundle section | Fields, scope and relationship resolution |
| --- | --- |
| Manifest | Version 1, canonical source URL, source user ID, export instant, nonnegative original section counts. Bind validated contents and resulting decisions to the preview revision. |
| Profile | Personal display and booking-page settings, username, email, locale, time zone, absolute image URLs, verification evidence and requested role/lock. Keep access/security fields separate from portable settings. Signed-in users retain login email, role and lock. Signup verifies email independently and creates a local password. Admin confirmation authorizes access only for new accounts. Assign available username or preview a deterministic suffix. Use a schema-drift check to classify new user fields for portability at development time. |
| Schedules | Owned Schedule rows and Availability rules/dated overrides (days, start/end local times, date), default schedule reference, TravelSchedule ranges/time zones and OutOfOfficeEntry ranges, note visibility and reason. Map IDs first, then wire references. Defer event-level availability until its event type exists. Warn and omit any unmapped delegation to another user. |
| Event types | Personal owner, source ID, slug, descriptive and scheduling fields, locations, booking questions, limits, app metadata, images, schedule links and translations. Map by established source mapping first, otherwise match within target by slug. Process distinct source IDs in stable order, reserve each destination once and allocate the first available suffix beginning at -2 for collisions. Use mapped schedule IDs. Translation key is local event type, field and target locale, with local editor attribution. |
| Apps | Personal app identifiers, source connection ID, protected connection envelope, calendar integration and external calendar IDs. Remap SelectedCalendar and DestinationCalendar to the target user/event type and mapped credential. Ignore source watch channels and delegation credentials. Handle inaccessible or incompatible grants individually. |
| Bookings | Host-owned Booking rows only, all statuses, with future appointments and history reaching back 24 calendar months from export (include intervals ending on the cutoff). Preserve uid, times, status, answers, recurrence/reschedule links, iCal identity/sequence, attendees, seat reference UIDs and provider references. Match by globally unique booking UID then verify userId. On a foreign booking or seat collision skip the appointment with an opaque conflict. Resolve event type via source mapping and locally owned slug. A missing required relationship skips the affected item, while an optional unresolved relationship may be left empty with a warning. |
| Webhooks | Personal subscriptions and subscriptions scoped solely to mapped owned event types. Validate subscriber URL, triggers and payload template. Match personal rows within owner and URL, and event rows via stable mapping. Set active explicitly to false on create and update. Exclude signing secrets, delivery history and platform/team subscriptions. |

For bookings, scope every child write through the verified parent. Map attendees and seats together so a seat retains its original attendee and access scope. Preserve provider event UID, calendar ID, recurring provider ID and credential mapping in BookingReference. If a provider connection cannot be resolved, record a reconnection warning without creating an external event. Apply records via database-only writes. Booking creation/reschedule orchestration would emit notifications and provider calls. Recheck public view, cancellation and reschedule with the original URLs and original action restrictions after domain cutover.

## Transaction boundaries

1. Profile sets approved account fields and records target binding. For new users, account creation and its unique invitation intent, when applicable, commit together.
2. Schedules commits availability, travel, out-of-office and mapped default schedule.
3. Event types commits fields, translations and available schedule links.
4. Apps commits locally protected grants, selection and destination-calendar mappings. Record individual unavailable connections as warnings.
5. Bookings commits hosted appointments, children and available references as a single step. Stage and validate large inputs ahead of the transaction.
6. Images stages validated image objects before committing local URL references. Keep a local fallback on download failure and retry from the retained image URL. Garbage-collect unreferenced staged objects.
7. Webhooks commits disabled subscriptions. Finalize the report from durable step results.

Deleting an export or expiring a retained input removes only its private bytes and download capability. Imported domain data, source appointments and unrelated destination objects retain their existing ownership and lifecycle.
