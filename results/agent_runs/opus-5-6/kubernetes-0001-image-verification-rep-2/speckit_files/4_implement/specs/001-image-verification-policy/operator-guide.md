# Operator Guide: Image Verification Policies

Draft for `kubernetes/website`. Feature state: Kubernetes v1.38 [alpha], off by default.

An `ImageVerificationPolicy` makes the API server check that container images are signed by someone you trust before it admits a Pod. There is no webhook to run. Policies work like ValidatingAdmissionPolicies: the policy says what to check, and a binding says where.

- [Before you begin](#before-you-begin)
- [Warn about unsigned images](#warn-about-unsigned-images)
- [Move to enforcement](#move-to-enforcement)
- [What a policy does not guarantee](#what-a-policy-does-not-guarantee)
- [Let namespaces bring their own keys](#let-namespaces-bring-their-own-keys)
- [Keyless signatures](#keyless-signatures)
- [Attestations and expressions](#attestations-and-expressions)
- [Registries](#registries)
- [Exempt a namespace](#exempt-a-namespace)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)
- [Settings and limits](#settings-and-limits)

## Before you begin

**Look for existing skip annotations.** The annotation `image-verification.k8s.io/skip: "true"` exempts a namespace. It is protected only while the feature is on, so anyone who can update a Namespace could have added it before. List the namespaces that have it, and remove it where you did not intend it:

```bash
kubectl get namespaces -o json |
  jq -r '.items[] | select(.metadata.annotations["image-verification.k8s.io/skip"]) | .metadata.name'
```

Repeat this after a rollback and before you enable the feature again. In a cluster with several API servers, repeat it once the last one has the feature, because the others do not protect the annotation until then.

**Enable the feature and its API** on every `kube-apiserver`:

```text
--feature-gates=ImageVerificationPolicy=true
--runtime-config=policy.k8s.io/v1alpha1=true
```

Both are needed. With only the first, the API server refuses to start, because it would look protected without being so.

**Check that the API server can reach your registries** over HTTPS. It fetches signatures itself and ignores proxy environment variables. If a registry has a certificate from a private CA, or needs credentials that Pods do not have, see [Registries](#registries).

## Warn about unsigned images

`Warn` never rejects anything, so this is the place to start.

1. Sign an image with a key pair. Skip this if you already do.

   ```bash
   cosign generate-key-pair
   cosign sign --key cosign.key registry.example.com/app@sha256:<digest>
   ```

   Policies with keys do not need a transparency log entry. To sign without one, see [Signing without a transparency log](#signing-without-a-transparency-log).

2. Create a policy with the contents of `cosign.pub`, and a binding for all namespaces:

   ```yaml
   apiVersion: policy.k8s.io/v1alpha1
   kind: ImageVerificationPolicy
   metadata:
     name: signed-by-build
   spec:
     images: ["registry.example.com/*"]
     trust:
       keys:
         inline:
         - name: build
           publicKey: |
             -----BEGIN PUBLIC KEY-----
             ...
             -----END PUBLIC KEY-----
     validationActions: ["Warn", "Audit"]
     failurePolicy: Fail
   ---
   apiVersion: policy.k8s.io/v1alpha1
   kind: ClusterImageVerificationPolicyBinding
   metadata:
     name: signed-by-build-everywhere
   spec:
     policyName: signed-by-build
   ```

3. Create a Pod with an unsigned image:

   ```bash
   kubectl run test --image=registry.example.com/unsigned@sha256:<digest> --dry-run=server
   ```

   ```text
   Warning: ImageVerificationPolicy "signed-by-build" (binding "signed-by-build-everywhere") image "registry.example.com/unsigned@sha256:..." (spec.containers[0].image): no signature from a trusted key was found
   ```

   The same command with the signed image prints no warning.

Pods that a controller creates cause their warnings in the controller, not in `kubectl`. Use the [audit log and metrics](#monitoring) to find these.

### Image patterns

Patterns match the full name, including the registry: `nginx` is `docker.io/library/nginx`. `registry.example.com/*` covers everything in that registry, and `**` covers every image.

Patterns match names, not servers. A registry that is also reachable under another DNS name or an IP address is not covered under that name. To make sure that nothing else runs, use a policy for `**`, or restrict registries with a ValidatingAdmissionPolicy.

### Signing without a transparency log

```bash
# cosign 2
cosign sign --key cosign.key --tlog-upload=false <image>@<digest>
# cosign 3
cosign signing-config create --out signing-config.json
cosign sign --key cosign.key --signing-config signing-config.json <image>@<digest>
```

**cosign 3 ignores `--tlog-upload=false`** unless you also set `--use-signing-config=false` (seen with 3.0.2). There is no error, and the signature is recorded in the public log, permanently.

## Move to enforcement

1. Wait until `apiserver_image_verification_decisions_total{policy="signed-by-build",outcome!="Passed"}` stops growing.
2. Refer to images by digest. **Tags are rejected**, because a node could pull something else than what was verified. The exact form is `registry.example.com/app@sha256:...`, optionally with a tag before the `@`.
3. Set `validationActions: ["Enforce"]`, or `["Enforce", "Audit"]`.
4. Set `failurePolicy: Fail` explicitly. **The default is `Ignore`.**

| | Image has no valid signature | Registry cannot be reached |
|---|---|---|
| `Fail` | rejected | rejected |
| `Ignore` | rejected | **admitted**, and recorded as `failOpen` |

Only outages count as "cannot be reached": DNS and connection errors, HTTP 408, 429 and 5xx, timeouts, and the concurrency limits. Certificate errors, refused credentials, blocked destinations, exceeded size limits and mistakes in the configuration are always rejections.

To go back, set `["Warn"]`. Changes to policies, bindings and keys take effect within seconds.

Sign images *before* you deploy them. A rejection is cached like any other result, so an image that is signed after a failed attempt can be rejected for up to five more minutes (`--image-verification-cache-ttl`).

## What a policy does not guarantee

- **Fail-open under `Ignore`.** Images run unverified while a registry is unavailable. A namespace owner can provoke this for their own requests, for example by exceeding the concurrency limits or by using a registry that never answers under a wildcard host. Only `Fail` gives a guarantee against people who can create Pods.
- **Static Pods** are started by nodes without admission. Protect the manifest directories of nodes instead.
- **Pods that already run** are not checked again, neither when a policy changes nor when a key is revoked. Relabelling and deleting them always works. Only new or changed images are checked on update.
- **Exempt namespaces** and, unless a binding lists them, the system namespaces `kube-system`, `kube-public` and `kube-node-lease` are not covered.
- **Results are up to one cache lifetime old.** A signature or an image that is deleted from the registry can count for that long. Changes to policies, bindings, parameters and trust bundles are not affected by the cache.
- **Delegated keys are as trustworthy as the namespace owner.** With `delegatedKeys`, whoever can write the parameter object decides who can sign.
- **A binding without its policy does nothing.** Check names after you create them.
- **OCI seccomp profiles** (`localhostProfile` sources that are pulled from a registry) are not images for this feature.
- **While API servers differ in version or configuration**, requests are only verified by those that have the feature on.

## Let namespaces bring their own keys

With `delegatedKeys`, the cluster operator writes the policy, and each namespace provides its keys in a `TrustBundle`:

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: team-signed
spec:
  images: ["registry.example.com/*"]
  trust:
    delegatedKeys: {}
  paramKind: TrustBundle
  validationActions: ["Enforce"]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: team-signed-everywhere
spec:
  policyName: team-signed
  paramRef:
    name: signing-keys   # in the namespace of each Pod
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: TrustBundle
metadata:
  name: signing-keys
  namespace: team-a
spec:
  keys:
  - name: "2027"
    publicKey: |
      -----BEGIN PUBLIC KEY-----
      ...
      -----END PUBLIC KEY-----
```

- To rotate a key, add the new one, sign with it, and remove the old one. No operator is needed.
- A namespace without the object is rejected. `parameterNotFoundAction: Allow` changes that, but then a namespace owner can switch the policy off by deleting the object.
- If `paramRef` has a `selector` that finds several objects, images must pass with **each** of them. Put keys that are alternatives into one object.
- ConfigMaps work as well, with `paramKind: ConfigMap` and `delegatedKeys: {configMapKey: <key in data>}`.
- With a namespaced `ImageVerificationPolicyBinding`, a namespace owner can opt in to a policy that has no cluster-level binding. The ClusterRole `admin` allows it, `edit` does not. Namespaced bindings can only add checks.

## Keyless signatures

```yaml
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/example/app/.github/workflows/release.yaml@refs/tags/*
```

- `issuer` and `subject` must match in the same entry. In a URL, `*` also spans `/` and `@`, so `https://github.com/example/*` accepts every workflow on every branch of every repository there.
- Signatures need proof of when they were made: a transparency log entry with a signed time, or a timestamp from an authority in the trust root. If the trust root lists transparency logs, an entry in one of them is required.
- Identities in the `otherName` field of certificates are not supported.

**The default trust root is a copy of the public Sigstore instance's, and it is not updated in the background.** When that instance rotates its keys, new signatures are rejected until you upgrade or provide a newer file with `--image-verification-default-trust-root`. The file is watched, so later changes need no restart. A file that cannot be read or parsed is ignored in favour of the last good one, with an error in the log. `apiserver_image_verification_trust_root_info` shows the hash and load time of the root in use.

For a private Sigstore instance, put its `trusted_root.json` into a `ClusterImageTrustBundle`, and name it in `keyless.clusterImageTrustBundleName`. Verification needs no connection to Sigstore. The exception is `rekorURL` in the bundle, which is asked about signatures that carry no log entry.

## Attestations and expressions

```yaml
  attestations:
  - predicateType: https://slsa.dev/provenance/v1
    expression: "predicate.runDetails.builder.id == 'https://ci.example.com'"
    message: "provenance must come from our CI builder"
  validations:
  - expression: "image.repository.startsWith('prod/')"
    message: "only images from prod/ may run"
```

Attestations are required in addition to a signature. A signed SBOM or provenance document is not a signature of the image. Both must come from the trusted keys or identities.

Expressions see only verified data: `image`, `signatures`, `attestations`, `predicate` and `params`. An expression that fails to evaluate, for example because a field is missing, is a rejection under either failure policy. Test for optional fields with `has()`.

## Registries

The API server uses the pull secrets of the Pod, then those of its ServiceAccount, then its own credentials, and anonymous access only if none match. More settings go into the file for `--admission-control-config-file`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: ImageVerificationPolicy
  configuration:
    apiVersion: imageverification.admission.k8s.io/v1alpha1
    kind: Configuration
    registryCredentialsFile: /etc/kubernetes/registry-auth.json   # like ~/.docker/config.json
    registryCAs:
    - host: registry.example.com
      caFile: /etc/kubernetes/pki/registry-ca.crt
    destinations:
      allowed: ["registry.example.com", "10.20.0.0/16"]
      denied: ["10.96.0.0/12"]
```

- The names in Pods decide which hosts are contacted, so **set `destinations`** if the API server can reach things that Pod authors cannot. If `allowed` is set, everything else is blocked, including the storage and token hosts that registries redirect to. `denied` wins over `allowed`.
- Loopback, link-local, multicast and cloud metadata addresses are always blocked. A registry on `localhost` cannot be used.
- Plain HTTP is not supported. HTTP/1.1 is used even if the registry offers HTTP/2.
- Exec-based credential providers of the kubelet are not used. Short-lived cloud credentials have to be in a pull secret or in the credentials file.
- When the server's own credentials were used, messages leave out digests, identities and attestation contents, so that they do not tell Pod authors about images that they cannot read.

### Registries inside the cluster

With `Fail`, a registry that runs in the cluster it protects must not be covered by its own policy. After a restart of the cluster, its Pods could otherwise only start once it is running. Keep them in a namespace that the binding does not select, or in `kube-system`. The same goes for everything the registry depends on, such as its database, storage and ingress.

## Exempt a namespace

```bash
kubectl annotate namespace legacy image-verification.k8s.io/skip=true
```

This needs the verb `manage` on `imageverificationexemptions.policy.k8s.io` at cluster scope, which only `cluster-admin` has by default. To delegate it for single namespaces, set `resourceNames` to their names in a ClusterRole.

The same permission is needed for a label change that takes a namespace out of a cluster-level binding, because that has the same effect. Tools that manage namespace labels may need it.

The annotation covers all policies. Exempt Pods are still recorded in the audit log.

## Monitoring

Every decision is in the audit log, if the audit policy records Pod requests at level `Metadata` or higher, in the annotation `image-verification.k8s.io/decision`:

```bash
# Everything that ran without verification
jq -r 'select(.annotations["image-verification.k8s.io/decision"]) |
  (.annotations["image-verification.k8s.io/decision"] | fromjson) as $d |
  select($d.failOpen or $d.exempt) |
  [.objectRef.namespace, .objectRef.name, (if $d.exempt then "exempt" else "failOpen" end)] | @tsv' audit.log
```

The value is JSON with one entry in `results` per image and binding. It is at most 10 KiB. If it does not fit, passing results are left out first, `truncated` is set, and `omitted` counts what is missing. If storage has to retry an update, the record shows the first decision.

| Metric | Use |
|---|---|
| `apiserver_image_verification_decisions_total` | Results by policy, action, outcome and reason |
| `apiserver_image_verification_fail_open_total` | **Alert on this.** Images that ran unverified because of `Ignore` |
| `apiserver_image_verification_exempt_total` | Requests in exempt namespaces |
| `apiserver_image_verification_duration_seconds` | Time added to requests |
| `apiserver_image_verification_cache_requests_total` | Cache hits and misses |
| `apiserver_image_verification_inflight` | Running and waiting verifications |
| `apiserver_image_verification_trust_root_info` | Default trust root in use |

## Troubleshooting

| Message or reason | What to do |
|---|---|
| `image must be referenced by digest` | Use `name@sha256:...` |
| `no signature from a trusted key was found` | Check that `cosign verify --key cosign.pub <image>` succeeds. If the image was signed only after the first attempt, wait for the cache to expire |
| `could not verify image` with `Timeout` or `RegistryUnavailable` | The API server cannot reach the registry in time. Its log has the connection error at verbosity 4 (`--v=4`) |
| `CapacityExceeded` | More than 100 images of the namespace are waiting. Usually a sign of a slow registry |
| `TLSError` | Add the CA to `registryCAs` |
| `DestinationBlocked` | Look at `destinations`, and at hosts to which the registry redirects |
| `AccessDenied` | The pull secret or credentials file has no access to the *signature*, which is in the same repository unless configured otherwise in cosign |
| `ConfigurationError` | The policy and its binding do not fit together, for example only one of `paramKind` and `paramRef` is set, or a `ClusterImageTrustBundle` is missing |

Messages to clients do not contain addresses, response bodies or connection errors. Those are only in the log of the API server, at verbosity 4.

## Settings and limits

| Flag | Default | Range |
|---|---|---|
| `--image-verification-timeout` | `10s` for all images of a request | `1s` to `30s` |
| `--image-verification-cache-ttl` | `5m` | `0s` (no cache) to `1h` |
| `--image-verification-default-trust-root` | copy of the public Sigstore root | file |

In the plugin configuration: `cacheSize` (4096), and `maxConcurrent` with `perNamespace` (10), `perRegistry` (25) and `total` (50). The limits are per API server.

| Fixed limit | Value |
|---|---|
| Manifest or index | 1 MiB |
| Attestation or bundle | 4 MiB |
| Downloaded per image | 8 MiB |
| Signatures, and attestations, per image | 64 each |
| Redirects per call | 3 |
| Waiting verifications per namespace | 100 |
| RSA keys | 2048 to 8192 bits |

Exceeding a size or count limit is a rejection. ECDSA (P-256, P-384, P-521) and Ed25519 keys are supported as well.
