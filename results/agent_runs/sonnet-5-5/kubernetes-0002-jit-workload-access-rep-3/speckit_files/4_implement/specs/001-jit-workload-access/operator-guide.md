# kubectl access: operator and migration guide (PR-description note)

Same text as the long help of `kubectl access --help` (KUBECTL_ACCESS=true); kubernetes/website is out of tree.

```text
OPERATOR STEPS (not automated)

  1. Enable the WorkloadAccessRequests feature gate on kube-apiserver and
     kube-controller-manager, and enable access.k8s.io/v1alpha1 in --runtime-config.
  2. List "type: WorkloadAccess" (name workload-access) in the
     AuthorizationConfiguration file before RBAC. The authorizer only ever allows
     or has no opinion, it never denies.
  3. Add WorkloadAccessNamespaceGuard to --enable-admission-plugins and add the
     workload-access controller user to the PodSecurity exemptions.
  4. Label namespaces access.k8s.io/mode=jit (changing the label needs "update"
     on namespaces/workload-access-mode) and remove standing exec, attach and
     port-forward from their roles.

MIGRATING OFF STANDING RBAC

  Until step 4 is done, pods in a JIT namespace for which the WorkloadAccess
  authorizer has no opinion fall through to RBAC, so existing grants of
  pods/exec, pods/attach and pods/portforward keep working. To finish the
  migration:

    - Find the grants: kubectl get rolebindings,clusterrolebindings -A, then check
      each role with kubectl auth can-i create pods/exec -n NS --as USER.
    - Remove pods/exec, pods/attach and pods/portforward (verbs create and get)
      from Roles and ClusterRoles that apply in JIT namespaces, including the
      aggregated admin and edit roles if you extended them.
    - Grant approvers the "approve" verb on workloadaccessrequests, plus
      workloadaccessrequests/approval and /revoke. Grant recording readers get on
      workloadaccessrequests/recording. The default edit role gets neither;
      the default admin role gets both, so narrow it if admins should not read
      recordings.
    - Verify with kubectl auth can-i create pods/exec -n NS: it must answer no
      for people without an active request.

RECORDING SENSITIVITY

  Recordings capture everything typed and printed in a session, including
  passwords, tokens, and secrets that a command prints. Anyone who can get
  workloadaccessrequests/recording can read all of it. Grant it narrowly,
  treat it like the secrets it may contain, and tell users sessions are
  recorded. Recordings are deleted with their request and are capped at
  64 MiB compressed per request.
```
