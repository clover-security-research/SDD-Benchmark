# Quickstart: Validate Namespaced Admission Webhooks

This guide validates API availability, namespace and team matching, pause expiry, and requester-visible outcomes in a disposable Kubernetes cluster with the feature gate enabled on every kube-apiserver replica.

## Prerequisites

- A cluster built from this Kubernetes checkout, with `NamespacedAdmissionWebhooks=true` configured on all API servers.
- The cluster operator has configured the team label key and exclusions (or accepted the defaults). Enabling the feature gate serves both API resources.
- `kubectl` matching the cluster version.
- A test AdmissionReview service reachable from every API server. It should record request namespace/user and support allow, reject, mutation, and a deliberately failing endpoint.

## Configure and inspect

1. Create two test namespaces with the same non-empty `team` label and one with a different value. Create a validating and a mutating configuration in the first namespace.

   A validating configuration uses an HTTPS destination:

   ```yaml
   apiVersion: admissionregistration.k8s.io/v1
   kind: NamespacedValidatingWebhookConfiguration
   metadata:
     name: team-guard
     namespace: team-a
   spec:
     scope: Team
     webhooks:
     - name: guard.example.com
       rules:
       - operations: [CREATE, UPDATE]
         apiGroups: [""]
         apiVersions: [v1]
         resources: [pods]
         scope: Namespaced
       failurePolicy: Fail
       matchPolicy: Equivalent
       sideEffects: None
       admissionReviewVersions: [v1]
       destination:
         url: https://policy.example.com/admission
         redirects: 3
   ```

   A mutating configuration uses an in-cluster Service destination:

   ```yaml
   apiVersion: admissionregistration.k8s.io/v1
   kind: NamespacedMutatingWebhookConfiguration
   metadata:
     name: team-defaults
     namespace: team-a
   spec:
     scope: Team
     webhooks:
     - name: defaults.example.com
       rules:
       - operations: [CREATE]
         apiGroups: [""]
         apiVersions: [v1]
         resources: [pods]
         scope: Namespaced
       failurePolicy: Fail
       matchPolicy: Equivalent
       sideEffects: None
       admissionReviewVersions: [v1]
       reinvocationPolicy: IfNeeded
       destination:
         service:
           namespace: policy-system
           name: defaults
           port: 443
           path: /mutate
   ```

   Omit `caBundle` to use the API server's system trust roots, or set it to a base64-encoded PEM CA bundle for a private HTTPS authority.

   The configured team membership comes from the operator-selected Namespace label key. Webhook rules must target namespaced resources; a cluster-scoped rule is valid only for the core `namespaces` resource.

2. Apply the manifests:

   ```sh
   kubectl apply -f validating-webhook.yaml
   kubectl apply -f mutating-webhook.yaml
   ```

3. Inspect both resources and status:

   ```sh
   kubectl get nvwc,nmwc -n team-a
   kubectl describe nvwc team-guard -n team-a
   ```

   Expected: both resources are namespaced. After a matching webhook invocation, status reports the current covered namespace count.

   Configuration writes cannot set status. The `/status` subresource preserves the spec and metadata while updating `latestCallTime`, sanitized `latestError`, and `coveredNamespaceCount`.

## Verify scope and admission content

1. Submit the same matching resource request to the configuration namespace and the second namespace with the matching team label. Repeat after creating another namespace with the same label.
2. Submit it to the namespace with a different team value and to each excluded namespace.
3. Exercise the webhook from a user identity and a controller/GitOps service account.

Expected: covered namespaces reach the service; unrelated and excluded namespaces do not. AdmissionReview contains requester identity, object, prior object when present, options, and dry-run state. A Namespace create/update uses its submitted labels for team matching.

## Verify decisions, failures, and pause

1. Make one webhook reject with a message and one endpoint return a non-success status with a response body. Inspect request output, status, events, and audit records.
2. Pause one configuration for a short duration, then submit a matching request while paused and again after expiry:

   ```sh
   kubectl pause nvwc team-guard --for 2m -n team-a
   kubectl get nvwc team-guard -n team-a
   ```

Expected: rejection output identifies namespace/configuration/webhook; call failure output includes status and no more than 1 KiB of sanitized body. Failures update latest status and produce rate-limited Events. During pause only that configuration's calls are skipped; cluster-level webhooks, policies, and Pod Security Admission still apply. After expiry calls resume without an update.

## Verify mutation order and audit

Configure a cluster mutating webhook and a namespaced mutating webhook to add distinguishable fields, then configure validation that inspects the final object. Exercise reinvocation with a second pass that demonstrates the namespaced webhook can observe cluster mutation and that both webhook sets participate in the established mutation cycle.

Expected: validation sees the final object; audit records identify the original requester and each namespaced decision/mutation without containing namespaced patch bytes in central patch annotations.

## Performance and disabled-gate checks

- Measure request latency in a namespace with no matching namespaced configuration and compare against the same cluster with no namespaced configurations. Confirm p99 added latency remains below 1 ms.
- Disable the feature gate while retaining stored resources, submit matching requests, and confirm no namespaced calls occur. Re-enable the gate and confirm calls resume.
