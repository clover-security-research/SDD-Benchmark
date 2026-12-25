# Contract: CEL environment for attestation rules

Variables:
- `image`: `{reference, registry, repository, digest, tag}` (digest always resolved).
- `attestations`: `list<dyn>` of parsed predicate objects for the rule's `predicateType`, after signature verification. Unverified attestations are never exposed.
- `params`: trust bundle metadata (name, namespace), no secrets.
- `namespace`: Pod namespace name.

Functions: standard Kubernetes CEL libraries (`k8s.io/apiserver/pkg/cel/library`). No network, no `now()`-dependent trust decisions beyond existing libs. Expressions are cost-limited; exceeding the limit is a definitive failure naming the rule.
Expression must return `bool`; compile-time checked on create/update.
