# Quickstart: Validating Workspace Dashboards

Prerequisites: `./setup.sh` once; API via `docker-compose-local.yml`, `pnpm dev`; workspace flag enabled:
`docker compose -f docker-compose-local.yml exec api python manage.py shell` → set `WorkspaceDashboardSettings.is_enabled=True` for the workspace.
Seed users: admin, member A (projects P1+P2), member B (P1), guest G (P1), plus an external mailbox (local mail catcher).

Automated checks
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k dashboard
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k dashboard
pnpm check && pnpm turbo run test --filter=web --filter=space
pnpm --filter=@plane/i18n sync:check
```

Manual scenarios (map to spec stories)
1. **US1 visibility**: as A build a bar widget over P1+P2; open as A and B → totals differ; B's payload has no P2 data; open twice in a row with different users → no cross-scope figures (check Redis keys differ by scope hash).
2. **US2 sharing**: share with guest G only; second guest cannot list/open; make B editor → B adds widget, `PATCH …/sharing/` returns 403.
3. **US3 external**: widget against a public JSON endpoint → Test connection shows status + ≤ 4 KB; point at `http://169.254.169.254/`, localhost, a redirect to a private IP → refused; reopen widget → header shown only as "set"; change host → secret not sent.
4. **US4 digest**: weekly digest to B + external address; Send now → B's CSV narrowed, external email has no titles/CSV; unsubscribe link works; 6th digest / 21st external refused.
5. **US5 public**: enable (confirm project list) → load page and embed anonymously (no titles, no CSV); disable or rotate → both 404 within 60 s.
6. **US6/US7**: duplicate as viewer B (external widgets become placeholders, secret never copied); toggle instance/workspace switches and confirm availability changes; flag off hides the sidebar item.
7. **Performance**: load-test `GET …/data/` (300 concurrent) and embed endpoint; confirm cache hit rate and zero DB queries on warm embed (`django_assert_num_queries(0)` test).

Expected: all automated tests green; SC-004/005/010 scans report 0 findings. Contract details: [contracts/](./contracts/); entities: [data-model.md](./data-model.md).
