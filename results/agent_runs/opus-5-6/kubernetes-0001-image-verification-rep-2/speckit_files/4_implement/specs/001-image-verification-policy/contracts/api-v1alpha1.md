# Contract: `policy.k8s.io/v1alpha1`

All kinds support the standard verbs and have generated clients. None has subresources.

## ImageVerificationPolicy (cluster-scoped)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: helios-signed
spec:
  images: ["registry.helios.internal/*"]      # required, 1-64
  trust:                                      # required, exactly one member
    keys:                                     # exactly one of inline, clusterImageTrustBundleName
      inline:                                 # 1-32
      - name: build
        publicKey: |
          -----BEGIN PUBLIC KEY-----
          ...
      # clusterImageTrustBundleName: helios-keys
    # delegatedKeys:
    #   configMapKey: cosign.pub              # only, and required, with paramKind ConfigMap
    # keyless:
    #   identities:                           # 1-32; one entry must match both fields
    #   - issuer: https://token.actions.githubusercontent.com
    #     subject: https://github.com/acme/*
    #   clusterImageTrustBundleName: private-sigstore   # optional; replaces the default root
  attestations:                               # optional, 0-16, unique predicateType
  - predicateType: https://slsa.dev/provenance/v1
    expression: "predicate.runDetails.builder.id == 'https://ci.helios.internal'"   # optional
    message: "provenance must come from the Helios CI builder"                      # optional
  validations:                                # optional, 0-16
  - expression: "signatures.exists(s, s.keyName == 'build')"
    message: "must be signed by the build key"
  paramKind: TrustBundle                      # optional: ConfigMap or TrustBundle
  matchConstraints:                           # optional
    namespaceSelector: {}
  validationActions: ["Enforce"]              # required; Enforce, Warn, Audit; Enforce+Warn invalid
  failurePolicy: Fail                         # Fail or Ignore; default Ignore
```

There are no resource rules or object selectors. Every Pod request that can introduce an image is always covered.

## ImageVerificationPolicyBinding (namespaced)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata: {name: team-a, namespace: team-a}
spec:
  policyName: team-signed                     # required, immutable
  paramRef:                                   # required if the policy sets paramKind
    name: team-a-keys                         # exactly one of name, selector
    parameterNotFoundAction: Deny             # Deny (default) or Allow
  objectSelector: {}                          # optional, matches Pod labels
```

`paramRef` has no `namespace` field. It always resolves in the binding's own namespace.

## ClusterImageVerificationPolicyBinding (cluster-scoped)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata: {name: helios-everywhere}
spec:
  policyName: helios-signed                   # required, immutable
  namespaceSelector: {}                       # optional; empty or unset selects all but system namespaces
  systemNamespaces: []                        # optional: kube-system, kube-public, kube-node-lease
  paramRef:
    name: signing-keys
    namespace: security                       # optional; default is the Pod's namespace
```

If a policy sets `paramKind` but the binding has no `paramRef`, or the reverse, the result is a configuration error at admission. It cannot be checked on write, because the objects may be created in any order.

## TrustBundle (namespaced)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: TrustBundle
metadata: {name: team-a-keys, namespace: team-a}
spec:
  keys:                                       # required, 1-32, unique names
  - name: "2027"
    publicKey: "-----BEGIN PUBLIC KEY-----..."
```

## ClusterImageTrustBundle (cluster-scoped)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageTrustBundle
metadata: {name: private-sigstore}
spec:
  keys: []                                    # 0-32
  sigstoreTrustedRoot: "{...}"                # Sigstore trusted_root.json, up to 256 KiB
  rekorURL: https://rekor.helios.internal     # optional, HTTPS, no user info or query
```

## Image patterns

Matched against the whole normalized `host/repository`. The host is lowercase, and `:443` is removed.

| Rule | Example | Matches | Does not match |
|---|---|---|---|
| Literal | `docker.io/library/nginx` | `nginx`, `docker.io/nginx:1` | `docker.io/acme/nginx` |
| `*` inside a segment | `reg.io/team-*/app` | `reg.io/team-a/app` | `reg.io/team-a/x/app` |
| Trailing `/*` or `/**` | `reg.io/*` | `reg.io/a`, `reg.io/a/b/c` | `reg.io.example.com/a` |
| `*` in a host label | `*.reg.io/app` | `eu.reg.io/app` | `a.b.reg.io/app` |
| `**` alone | `**` | every image | nothing |

Rejected on write: a pattern without a host (the first segment must contain `.`, `:` or `*`, or be `localhost`), a tag or digest, `**` anywhere else, uppercase letters, empty segments. Spellings that can never match a normalized name are rejected too: port 443, `index.docker.io`, and `docker.io/nginx` without `library/`.

## Identity patterns

- `issuer`: exact match, HTTPS URL, no wildcard.
- `subject`: matches the entire identity. Only `*` is special.
- In subjects that are not URLs, such as emails, `*` matches neither `@` nor `/`.
- For URLs, `*` is rejected in the scheme and host, and may span path segments. It also matches `@`, which separates the workflow from the Git ref in GitHub Actions identities.
- Rejected on write: empty values, and subjects made only of `*`.

## Validation errors

Errors use standard field paths, for example `spec.trust.keys.inline[0].publicKey: Invalid value: ...: must contain exactly one PEM "PUBLIC KEY" block`. Rejected keys include private keys, RSA below 2048 or above 8192 bits, and unsupported algorithms. A private key's value is never echoed.

## Authorization

| Permission | Granted by default to |
|---|---|
| Write policies, cluster-level bindings, `ClusterImageTrustBundle` | `cluster-admin` |
| Write `imageverificationpolicybindings`, `trustbundles` | `admin` ClusterRole |
| Read the two namespaced kinds | `view`, `edit`, `admin` |
| `manage` on `imageverificationexemptions` (virtual resource, cluster scope, name = namespace) | `cluster-admin` |

`edit` cannot write bindings, because workload authors are not trusted to choose which verification applies.
