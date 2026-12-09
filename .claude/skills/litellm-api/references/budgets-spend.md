# Budgets and spend — semantics, traps, drift

Line numbers @ `4d543245` (v1.95.0-dev, 2026-07-29). Issue states @ 2026-07-30. Maintainer context: #30484 "Stability Sprint Roadmap" (open) lists "P0: Virtual key spend limits are not being enforced" — this whole area is acknowledged unstable.

## Budget mechanisms: two per entity, plus access-group pools

1. **`max_budget` + `budget_duration`** — classic columns. Setting `budget_duration` computes `budget_reset_at`; clearing nulls both (`key_management_endpoints.py:1925-1935`). The ResetBudgetJob resets on schedule — for *some* entity types (below).
2. **`budget_limits`** — plural concurrent windows, a separate JSON column (`:1937-1951`). Its OpenAPI schema documents **wrong field names** (`budget_limit`/`time_period` vs actual `max_budget`/`budget_duration`, #32695 closed unfixed).
3. **Access-group pool (v1.100.0+)** — `PUT|GET|DELETE /access_group/{group}/budget`. Charged **only** when the caller was granted the group by name: `models: []`, `["*"]`, `all-proxy-models` or a wildcard skip the pool and are not capped by it. Every matching group is charged in full; any exhausted pool refuses (`docs/proxy/model_access_group_budgets.md`).

## The unset problem

- `budget_limits: []` → 200, **silently ignored**; `null` → 400; omission → ignored (#28021 closed unfixed). No removal path short of a new key (or absurd max_budget).
- `budget_duration: null` doesn't clear it either (#27734 closed variant).
- On `/team/member_update`, `max_budget_in_team: null` leaves a **null budget row → every subsequent request from that team's members fails 401/Pydantic** (#29066/#30437 closed unfixed; #25508's orphaned-row variant closed). Never send it.

## Update ≠ reset

Applying `budget_duration` to an existing key/user/team via update does **not** reset carried spend — the entity starts its "fresh" window already over budget → instant 429 (#34492 open, #34270 dup). The update path is inconsistent with both the create path and ResetBudgetJob. Workaround: `POST /key/{key}/reset_spend` first (in-path key; note `/key/regenerate` is premium-gated), or recreate.

## Per-entity-type inconsistencies

| Aspect | Inconsistency |
|---|---|
| Limit boundary | team check uses `>` while key/org use `>=` (`_team_max_budget_check`, #28020 closed unfixed) — teams admit at exact limit (#33321 open family: team/end-user/tag/model all admit at limit) |
| Resets | organizations were simply omitted from ResetBudgetJob (#25495 — **closed as stale, not fixed-confirmed**); tag budgets never reset (#27481 closed unfixed); `max_end_user_budget_id` ignores resets (#24675 closed unfixed); auto-created end-users never get their budget_id persisted (#25386 open) |
| Reset timing | `model_max_budget` shares one window start across models/durations (#33326, fixed v1.99.0); `litellm_settings.timezone` skews window resets (#34896, fixed v1.112.0); large s/m/h durations compute wrong reset times (#17993 closed unfixed) |
| Enforcement | `model_max_budget` for customers not enforced at all (#31842, fixed v1.109.0 by #48815, a breaking change); project spend never tracked → project budgets never enforce below v1.103.0 (#33871, fixed by PR #41354); `max_budget_in_team` not enforced (#19105 closed unfixed) |
| `soft_budget` | alerts only, never blocks (`utils.py:5773-5820`); on `/team/new` must be strictly `<` max_budget or 400 (`team_endpoints.py:1043-1050`) |

## Team spend vs personal budgets — changed twice; read your version first

This behaviour flipped on, broke, and was reverted within one stable release. Which
rule applies is a version question, not a configuration question.

| Version | Rule |
|---|---|
| **v1.94.0 only** (also v1.95.0-rc.1 and dev builds) | Team-key spend **also** increments each member's personal user spend (#32005, maintainer-confirmed intentional after #26239: "we changed the default in 1.94 rc"). Members with personal budgets get `BudgetExceededError` on their *personal* keys because of team usage. The opt-out `skip_user_budget_on_team_key: true` **does not work** (#35076). |
| **v1.94.1+, every stable v1.95+** | **Reverted.** Team keys are governed by team and team-member budgets **only** (PR #35271, `revert(proxy)!:`, backported to v1.94.1 and v1.95.0). The `skip_user_budget_on_team_key` flag was **removed entirely** — config, `ConfigGeneralSettings` field and Admin UI toggle — so a config still setting it is referencing something that no longer exists. |
| **v1.97.0+** | A deliberate opt-**in** returns: `general_settings.apply_user_budget_to_team_keys`, **default off** (PR #36102, merged 2026-08-07). Set it only if you actually want personal budgets to cap team keys. |

**Why this matters more than a normal version note.** The v1.94 behaviour was
the surprising one, so guidance written against it says "model personal budgets
as personal + team spend". On v1.94.1 and later that **over-provisions** — the
team key never touches the personal budget unless you opted in. Correct advice
for one release became wrong advice for every release after it.

## Member budgets: clone-on-write + auto-disconnect

- Team-member budget rows pointing at the team's shared default **fork on first edit** (`management_helpers/common_utils.py:490-499`) — later changes to the team default no longer reach that member.
- A member budget row is **auto-disconnected when no meaningful limit remains** (`:412-423`, `:476-478`, `:506-509`), silently reverting the member to team default; `_is_set_budget_value` treats `[]` as unset (`:415-416`). Only fields in `_TEAM_MEMBER_BUDGET_LIMIT_FIELDS` (`:400-409`) count as "meaningful".

## Scope composition: AND, not precedence

`parallel_request_limiter_v3.py` builds an independent `RateLimitDescriptor` per scope — key, team, team-member, user, org, end-user/customer, `model_per_key`, `model_per_organization`, `tag_per_key`, `mcp` (`:790-830`, `:1580-1700`) — and enforces **all of them**. Effective limit = minimum across scopes; a 429 or BudgetExceededError does not name the tripping scope (read `x-ratelimit-*` headers — though they're dropped on streaming, #27748 closed unfixed). Budgets likewise: key, team, member, user, org, customer, tag budgets are independent rows all checked.

## Spend numbers: eventually consistent, lossy, both directions

- Enforcement uses cached counters that can exceed DB truth → false 429 while `/key/info` shows under-budget (#27735 open); or lag it → admission despite over-budget (#26672 open, fresh v1.82.3 deploys). Redis counter inflation on multi-pod: #30460 closed unfixed (see litellm-valkey skill).
- **Silent spend-log loss** (open unless marked): batches dropped on DB write failure (#33873, reopened: Prisma and transient errors requeue from v1.101.0, but a non-Prisma exception still drops the batch, #43483 closed as a duplicate), Redis buffer loses dequeued transactions on commit failure (#33872, fixed v1.98.0), rows lost on cancelled flush (#34820, fixed v1.98.0), in-memory buffers dropped on shutdown (#34805), GC race loses streaming Responses-API logs (#31059, fixed v1.109.0 by #31074), success-logger crash → request uncharged (#32487 closed unfixed), rows dropped on non-unique provider response IDs (#28376).
- Attribution gaps: Azure Model Router logs the router model not the selected one (#27942), Vertex passthrough batch cost unattributed (#33316), **org-level `spend_logs_metadata` silently ignored** — only key/team merge (#33663), failed requests lose call_type/router metadata (#35068).
- Privacy mismatches: `store_prompts_in_spend_logs: true` may still persist `messages` as `{}` (#34747 closed unfixed) and UI viewers can't see request/response data anyway (#23636/#32564/#34099; #28859 fixed v1.102.0); `false` still stores full embedding **vectors** (#24928).
- `fail_closed_budget_enforcement: true` (documented, `users.md:737-746`) only became trustworthy after #33923 (closed 2026-07-23) — before that it failed open despite the flag.

## Operator rules of thumb

1. Set budgets at **create** time; treat post-hoc `budget_duration` addition as "reset spend first, then update".
2. To *raise* a budget: update `max_budget` only, minimal body. To *remove* one: recreate the entity — don't fight the unset bugs.
3. Reconcile spend against `/spend/logs/v2` + the DB, not the enforcement counters; expect the counters to disagree.
4. Alert on `BudgetExceededError` rates, not just occurrences — a step change fleet-wide usually means counter drift, not user behavior.
5. Model personal budgets against the version: on v1.94.0 assume personal spend includes team-key spend; on **≥v1.94.1 do not**, unless `apply_user_budget_to_team_keys` is explicitly on (v1.97.0+, default off).
