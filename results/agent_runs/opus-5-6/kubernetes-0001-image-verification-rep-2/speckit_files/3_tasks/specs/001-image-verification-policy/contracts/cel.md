# Contract: CEL environment

Expressions return `bool`. A runtime error, or exceeding the cost budget, is a verification failure whatever the failure policy.

| Variable | Type | Available in |
|---|---|---|
| `image` | `{registry, repository, digest, tag, reference}` strings; `tag` may be empty | all |
| `signatures` | list of verified signatures, never empty | `validations` |
| `attestations` | list of verified attestations of the required types | `validations` |
| `predicate` | parsed predicate of the attestation being checked (`dyn`) | `attestations[].expression` |
| `params` | the bound ConfigMap or TrustBundle | all, only if `paramKind` is set |

- Signature: `{keyName, issuer, subject}`. `keyName` is empty for keyless; the other two are empty for keys.
- Attestation: `{predicateType, predicate, keyName, issuer, subject}`.

## Guarantees

- Untrusted signatures and attestations never appear in any variable.
- `validations` run only after a trusted signature and every required attestation have been found. They can add restrictions but cannot replace trust.
- For each required predicate type, one trusted attestation that satisfies the expression is enough.
- `object`, `request`, `authorizer`, `namespaceObject` and anything that performs I/O are not declared.
- Libraries are those in the Kubernetes base CEL environment for the server's compatibility version.
