# Data Model

## Configuration

Both kinds use Kubernetes ObjectMeta and a top-level ordered `webhooks` array. Namespace and name address the object, UID distinguishes recreations, and generation distinguishes spec revisions. Normal writes preserve status. The status subresource preserves specification and user metadata.

Each entry has a unique webhook name within its configuration and contains the rule set, object selector, CEL match conditions, failure policy, timeout, side effects, admission review versions, client configuration and coverage scope. Only mutating entries accept reinvocation policy. Apply existing admissionregistration validators where applicable, require v1 review support, and reject namespace selectors even under Warn or Ignore field validation (use a versioned decode sentinel consumed by registration validation and omitted from storage and published schema). Enforce the entry maximum and destination one-of validation at registration.

The pause annotation stores an RFC3339 instant. Validate newly set or changed values against server time and the 30-minute ceiling. Active becomes paused when the instant is in the future and resumes when cleared or elapsed. An expired annotation can remain on the object. Clearing or setting the annotation does not change Secret authority.

## Membership and coverage

Membership comes from the configured label on a namespace. Empty or missing values have no Team coverage. Namespace scope requires only the configuration's own eligible namespace. Team scope requires the same authorized, nonempty value on both namespaces. Namespace CREATE and UPDATE use the authorized effective object and its name. Before accepting a team Namespace patch, protect name, UID and other immutable identity fields, the membership key and operator-reserved labels, including `pod-security.kubernetes.io/*` and operator-configured exact keys or prefixes from the admission configuration. Reject the entire patch through failure policy when protected fields change or the patch touches them.

A namespace count is the distinct union of eligible namespaces across entries, independent of entry match rules and pause state. Status is an eventually consistent projection containing `coveredNamespaces`, `lastCallTime` and a bounded safe `lastError`. Successful later observations clear earlier errors. Ignore stale observations after spec changes or recreation.

## Authorization and call state

Excluded namespaces cannot host active configurations or receive team calls. Platform policy maps an authorized team to allowed destinations and optional Secret namespace/name/key bindings. For Namespace scope without a team label, allow platform destination grants bound explicitly to the configuration namespace. Policy configuration is separate from team objects. Server-only provenance binds webhook entry, destination and credential reference to the author identity that supplied that tuple. Recompute it when any field of the tuple changes, and preserve it for unchanged entries. Keep provenance private in storage and exclude it from external serialization and status.

Each call records configuration UID and generation, qualified entry identity, admission stage and invocation index, outcome, applied mutation flag, completion instant and safe failure category. An optional Secret value and original request payload live only in invocation memory. Count state uses one private record per namespace. Only successful changes to physical object membership change that record, including final deletion after finalizers.
