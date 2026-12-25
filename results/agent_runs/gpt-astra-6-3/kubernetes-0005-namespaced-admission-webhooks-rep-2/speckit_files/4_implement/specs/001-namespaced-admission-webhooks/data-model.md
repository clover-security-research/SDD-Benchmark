# Data model

## Configuration

Both kinds have TypeMeta, namespaced ObjectMeta, top-level webhooks and status. Identity is kind, home namespace, name and immutable UID. Record the home namespace UID as server-managed metadata at creation. A mismatched home UID makes the configuration ineligible. Generation advances on desired rule changes. Ordinary writes preserve status and cannot forge home identity. Count stored objects across kinds, including paused configurations. Existing objects remain editable and removable above a lowered limit.

## Entry

Use distinct validating and mutating structs to exclude unsupported fields from schemas. Adapt to corresponding cluster validators for DNS webhook name, rules with operations, API groups, versions, resources and resource scope, matchPolicy, objectSelector, matchConditions, sideEffects, failurePolicy, timeoutSeconds, admissionReviewVersions and mutating-only reinvocationPolicy. Require unique names within each ordered list of at most ten. Require v1 among review versions. Reject namespaceSelector even with permissive field validation by retaining a forbidden presence marker through decoding and validation. Reject unknown coverage scopes.

- scope defaults to Namespace. Team selects matching verified owners. Rule resource scope remains independent.
- clientConfig contains exactly one HTTPS url or service with namespace, name, optional path and port (default 443), optional caBundle and optional authSecretRef with required name and key and namespace defaulting to home.
- timeoutSeconds defaults to 10 within 1–30. failurePolicy defaults to Fail or accepts Ignore. Preserve corresponding cluster defaults elsewhere.

## Membership and selection

Resolve target from request namespace, except Namespace CREATE and UPDATE use the proposed name and verified proposed owner. Ignore other cluster requests. Local entries match only home. Exclusions apply to Team on both sides. Missing, empty or unverified values never match Team. Trusted provisioning records bind namespace UID to owner, revoke on transfer or deletion and require fresh confirmation on recreation. For CREATE use authenticated provisioning intent bound to name and owner until the new UID is available. Publish confirmation before admitting dependent traffic. Never carry forward a previous UID's grants.

Union covered target UIDs across entries for status, independent of pause and object predicates. Sort eligible configurations by name, namespace and kind, then retain list order. Identify each invocation by configuration UID, entry name, round and ordinal.

## State transitions

- Active → paused on authorized future deadline → active on removal or expiry. Compare wall clock on every selection. A timer refreshes metrics without a write.
- status.coveredNamespaces is an integer. lastCallTime is the latest observed completion timestamp. lastError is a safe diagnostic cleared on successful delivery, including valid denial. Track per-entry consecutive call failures in status keyed by name and generation. Reset on valid response or entry revision. Emit an event on each failure from the second onward.
- Workers merge status by resourceVersion, discard stale UID/generation observations, retry conflicts and avoid coverage-only writes when unchanged. Limit status writes to the control plane. Queue loss during a crash can lose pending observations, never enforcement state.
