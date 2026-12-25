# Contract: kubectl

## `kubectl admission pause`

```text
kubectl admission pause -n <namespace> <config> --for=<duration> [--type=validating|mutating]
```

- `--for` is required, more than 0 and at most 30m.
- Without `--type`, both kinds are looked up. If both have that name, the command fails and asks for `--type`.
- Patches only the `admission.k8s.io/paused-until` annotation. The server has the final say on the range.
- Output: `namespacedvalidatingwebhookconfiguration/no-latest-tag paused until 2027-01-10T03:15:00Z`
- To end a pause early: `kubectl annotate nvwc <config> admission.k8s.io/paused-until-`

## `kubectl create nvwc|nmwc`

```text
kubectl create nvwc NAME --webhook=<name> --rule=<operations>:<resource>[.<group>] \
  (--service=<name>[:port][/path] | --url=<https-url>) \
  [--scope=Namespace|Team] [--ca-file=<path>] [--auth-secret=[<namespace>/]<name>:<key>] \
  [--failure-policy=Fail|Ignore] [--timeout=10s]
```

- `--rule` may be repeated, for example `--rule=CREATE,UPDATE:deployments.apps`.
- Creates one webhook, with `sideEffects: None` and `admissionReviewVersions: ["v1"]`. `nmwc` also takes `--reinvocation-policy`.
- Supports the usual `--dry-run` and `-o` flags. Use a manifest for anything more.

## `kubectl describe nvwc|nmwc`

Shows, per webhook: scope, target, rules, failure policy, timeout and credential reference (name and key only). For the config: authorized team, covered namespace count, pause expiry if active, last call, last error and events.
