# Data model

| Entity | Fields and ownership |
| --- | --- |
| Shared build link | Internal record ID, high-entropy bearer credential digest, stable job ID and build number, label, selected sections, creator ID and display snapshot, created and last extended timestamps, effective expiry, revocation time and actor, view and completed-download counters, optional cap, authorized related job IDs, delivery and rerun references |
| Sharing policy | Controller enabled state, install rollout decision, Job/Read implication flag, maximum lifetime and section allowlist. Jobs and folders can disable sharing. Jobs independently opt in to external reruns and define allowed edits and values |
| Related build | Stable job ID and build number, indexed cause edges and current presentation fields derived from the Run. Link membership derives from current eligible reachability from the main build |
| Artifact transfer | Opaque transfer ID, link ID, canonical artifact path, representation validator and length, reservation state and deadline, merged completed byte ranges, active writer and completion time |
| Rerun request | Opaque request ID, link ID, submission time, source build, queue ID, resulting build number, status and safe failure reason. Build parameters stay in Jenkins queue and build actions |
| Delivery | Link ID, destination type and protected value, immediate/deferred trigger, state, attempt count, next attempt, last safe diagnostic. Each destination can succeed or retry independently |
| Recent destination | Creator-owned history of up to five destinations, protected destination value, masked display and last used time |
| Weekly aggregate | Creation count, counts by section and delivery type, opened and eligible link counts per creation cohort |

## Validation and transitions

- Require a nonblank label and always include Summary. Reject requested sections unavailable for the build or disallowed by effective policy. Validate preset or future custom expiry and caps of unlimited, 1, 3, 5 or 10. A cap requires Artifacts.
- Creation produces an active link. Extension moves a live owned link’s deadline within the current maximum measured from the extension time. Revocation and expiry are final. Policy restrictions are evaluated dynamically. Build/job deletion removes records and associated state. Moves update lookup and apply destination policy. Creator deletion leaves attribution and bearer authority intact.
- Use only the bearer digest for lookup. Return the usable URL in the immediate creation response. Retain an encrypted credential only while delivery needs it, and clear it when all deliveries reach terminal states. Extend and Share again operate by internal record ID. Share again creates a fresh credential, deadline and counters, with permitted selections and a fresh delivery choice.
- An authorized transfer reserves one slot atomically with the cap check. Persist bounded checkpoints for successfully written intervals of the validated representation, including the written prefix of an interrupted response. A terminal write or flush failure leaves the transfer unsettled and resumable. Complete coverage settles once and releases its reservation while incrementing completed downloads. Interrupted transfers retain resumable state until timeout. Expired reservations and failed representations release their slots. Restart clears stale writer ownership and preserves committed coverage and counts.
- A rerun moves from accepted to queued, running and terminal, with cancellation or failure surfaced safely. Preserve approved original parameter values and reject changes outside the current job policy. Reconcile queue and build mappings on restart using stored request attribution.
- Delivery moves from waiting for build or ready to sending, then delivered, retry scheduled, permanently failed or canceled. Recheck link state and egress before sends. Use stable attempt IDs where the destination supports deduplication. An ambiguous remote acknowledgement may cause duplicate delivery on retry.
