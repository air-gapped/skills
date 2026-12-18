# Sources — files, issues, docs

Freshened: 2026-12-17 — probed against v0.14.1 (latest stable, published 2026-12-17 09:10 UTC; `git diff v0.14.0 v0.14.1`): 5 new migrations (`7d2f4b9c1e60_add_resource_pin_table`, `99c4f364b9c2_add_note_link_and_note_history`, `b475faffe76a_archive_users`, `c4a9e2f71b36_add_canvas`, `e3b7a1c95d24_add_artifact_tables`) and the rolling-update warning, so floor v0.14.1 and nine schema-changing releases; `CHANGELOG.md` carries the unlisted-security-fixes notice; `redis==8.2.1` (PR #36372, merged 2026-12-14; redis-py v8.2.1 "Stop async Sentinel pools reusing connections to the old master" #4652) fixes stale-master writes after a Sentinel failover; `EMBEDDING_ENGINE` falls back to `RAG_EMBEDDING_ENGINE` (`config.py`); `DATABASE_MIGRATION_URL` (`env.py`, `migrations/env.py`); `ENABLE_RUNTIMES` (`env.py`, `main.py`); `/ready` and `/health/db` 503 details (`main.py`). `utils/redis.py`, `runs.py`, `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE` handling and the Redis key layout are unchanged; the socket changes (`socket/main.py`) only add canvas and artifact rooms, a logged connect error and archived-user checks. helm-charts PR #471 (0.14.1 bump) is open, latest chart still 19.0.0 with 19.0.1-dev prereleases. No open-webui issue since 2026-12-17 touches multi-pod. Earlier pass, 2026-12-09: every row probed: v0.14.0 still latest stable (no commit on `main` after the release merge), chart 19.0.0 ships appVersion 0.14.0 (2026-12-08), docs repo and issue/PR states unchanged since 2026-12-07; floor v0.14.0 (eight schema-changing releases since 0.11.0), continued replies stream deltas from v0.13.1, other-tab and Valkey full copies are fixed in v0.14.0, and the docs require `maxmemory-policy noeviction`.

Authoritative source files in the Open WebUI codebase, GitHub issue/PR numbers, and `docs.openwebui.com` URLs underlying every claim in this skill. Load this file to verify a specific fact or run `freshen` mode. Code anchors are file + symbol at tag `v0.14.1`; line numbers drift every release, so resolve by symbol (`git show v0.14.0:<path> | grep -n '<symbol>'`).

## Verification log

| Source | Notes |
|---|---|
| open-webui/open-webui releases (`gh release list`, `isLatest`) | Latest stable **v0.13.0** (2026-11-03; CHANGELOG dates it 2026-11-02). v0.12.5 2026-10-29, v0.12.4 2026-10-25, v0.12.3 2026-10-16, v0.12.1 and v0.12.2 2026-10-14, v0.12.0 2026-10-10. Previous line ended at v0.11.4 (2026-09-21). **Update 2026-12-07:** latest stable **v0.14.0** (published 2026-12-07 23:23 UTC; CHANGELOG 2026-12-07). v0.13.5 2026-11-25, v0.13.4 2026-11-17, v0.13.3 and v0.13.2 and v0.13.1 2026-11-08 (CHANGELOG dates v0.13.1 2026-11-03). No prereleases in the list. **Update 2026-12-09:** v0.14.0 still latest (`isLatest`), no newer tag or release, `git log v0.14.0..origin/main` empty; 167 security advisories, newest GHSA-vmv4-587g-282m (2026-12-01), none since; 85 issue/PR numbers in the skill re-probed by REST, no state changed (#16074 still 404, #23733 and #34752 closed not planned), no new open multi-pod issue created since 2026-12-07. |
| Security floor v0.13.0 — `gh api repos/open-webui/open-webui/security-advisories` (166 published, none since 2026-10-18) vs `gh api 'advisories?ecosystem=pip&affects=open-webui'` | Highest published ceiling `< 0.12.2` (GHSA-3vvh-g22g-jq6r, published 2026-10-18, patched 0.12.2); 17 advisories published 2026-09-27/28 patched 0.11.4. The global database's newest open-webui entry is still 2026-09-10 on 2026-11-04 (about 8 weeks behind the repo list; it does not carry the `< 0.12.2` one). v0.12.4, v0.12.5 and v0.13.0 notes (CHANGELOG.md at tag `v0.13.0`): security fixes "not listed in this changelog", so the floor is the newest release. The 2026-09-15 "all 69 have `first_patched_version` null" no longer held: 73 of 74 in that window had it set on 2026-10-27. **Update 2026-12-07:** 167 published, newest GHSA-vmv4-587g-282m (2026-12-01, `>= 0.1.124, < 0.12.0`, patched 0.12.0); highest ceiling still `< 0.12.2`. Global database newest open-webui entry still 2026-09-10. CHANGELOG.md at `v0.14.0` carries the "not listed in this changelog" security warning for v0.14.0, v0.13.1, v0.13.0 and a security-fix notice for v0.13.5 (none on v0.13.2–v0.13.4), so the floor is v0.14.0. |
| v0.12.0–v0.13.0 schema changes and mixed-version delivery — CHANGELOG.md at tag `v0.13.0`, `git diff --diff-filter=A <tag>..<tag> -- backend/open_webui/migrations/versions/` | Migrations added: 6 in v0.12.0 (incl. `a7d3e9f2b641_add_mfa_and_session_stamp`), 2 in v0.12.1, none v0.12.2–v0.12.5, 3 in v0.13.0 (`c41f8d9e2a10_add_resource_comments`, `6f8c2a91d4e7_add_tool_is_active`, `e42c8f710a36_add_notification_inbox`; chain starts at the v0.12.4 head `0bd252b206fb`). CHANGELOG.md carries the "rolling updates are not supported" warning for v0.12.0, v0.12.1 and v0.13.0. v0.12.5 renamed the note socket event `join-note` → `note:join` (`socket/main.py`, `NoteEditor.svelte`); the GitHub release body for v0.12.0 does not. v0.12.0 "Update Redis-backed instances together" (#28818): updates from an upgraded instance do not reach an older one unless `WEBSOCKET_REDIS_ROOM_CHANNELS=false`. **Update 2026-12-07:** migrations added per tag (`git diff --diff-filter=A`): v0.13.1 3 (`6a23bd107e54_add_chat_view_state`, `8bc7e5a902d1_add_auth_session`, `9f6c2a8d1b43_add_channel_lookup_indexes`), v0.13.2–v0.13.4 none, v0.13.5 4 (`5e7a2c9d4b13_move_chat_history_to_chat_message` batched and resumable, `b7d4f1a2c960_add_resource_tag`, `c4e1a7d93b20_rename_terminal_grants_to_machine`, `d2f86c0b41ae_add_folder_view_state`), v0.14.0 9 (incl. `3b7e1c9a5f20_hash_api_keys`, `96798982c779_add_team_tables`, `d8f2a6c41e7b_add_tasks`). CHANGELOG "rolling updates are not supported" warning on v0.13.1 and v0.14.0 (and v0.13.0); v0.13.5 words it as upgrade all workers and servers together. v0.13.4 CHANGELOG "Live update events renamed": notes, comments, inbox, access changes arrive as typed messages on the `events` channel. |
| `WEBSOCKET_REDIS_ROOM_CHANNELS` — `backend/open_webui/env.py` and `backend/open_webui/socket/redis_room_channels.py::AsyncRedisRoomChannelManager` at tag `v0.13.0` (file unchanged since v0.12.4); CHANGELOG.md 0.12.0 (#28818) and 0.12.3 (commit `362b01d0`) | Default `True`. Room channel = `f'{self.channel}#{namespace}#{room}'`, base channel is python-socketio's default `socketio` (the skill's earlier `flask-socketio` was Flask-SocketIO's default, never this one). 0.12.3: needs PUBLISH, SUBSCRIBE, UNSUBSCRIBE, PING and `&socketio`, `&socketio#*`; PSUBSCRIBE no longer used (0.12.0 required it). |
| Sentinel fixes v0.12.1 and websocket-reconnect fix v0.12.4 — `git diff v0.11.4 v0.12.1 -- backend/open_webui/utils/redis.py`; CHANGELOG.md 0.12.1 (#32234/#31918, #32241/#32240) and 0.12.4 (#33009/#33008) | `parse_redis_url` used `parts.hostname` (lowercases) for the Sentinel service name until v0.12.1; `build_sentinel_kwargs` (URL credentials + `socket_*` options for the Sentinel connections) added v0.12.1. 0.12.4: "since 0.12.3 every new connection could hang until the instance was restarted" with `retry_on_timeout` in `WEBSOCKET_REDIS_OPTIONS`. |
| Revocation at v0.13.0 (comment-only diff since v0.12.4) — `backend/open_webui/utils/auth.py::is_valid_token` (docstring: "Database failures fail closed. Redis failures retain the existing availability policy."), `models/auths.py` (`session_stamp` rotated with `uuid4`), migration `a7d3e9f2b641_add_mfa_and_session_stamp`; CHANGELOG.md 0.12.0 "Password changes sign out everywhere without Redis" (commit `24e30d1c`) | Per-token `:auth:token:<jti>:revoked` and per-user `:auth:user:<id>:revoked_at` keys still read from Redis inside the fail-open `try`. |
| Valkey key layout at v0.13.0 (new since v0.12.4: `note:<id>:presence:lock` v0.12.5, `chat:<id>:session` v0.13.0 in `utils/chat.py`, `YdocManager.MAX_DOCUMENT_SIZE` 2 → 16 MiB v0.13.0 commit `fa09d746`) — `backend/open_webui/tasks.py::save_response_stream` / `append_response_stream`; `git grep` for `PersistentConfig` and `:config` keys over `backend/open_webui` at `v0.12.4`; CHANGELOG.md 0.12.3 "Much lighter streaming with Redis" | Snapshot key `f'{REDIS_RESPONSE_STREAMS_KEY}:{task_id}'`, `redis.set(..., ex=REDIS_RESPONSE_STREAM_TTL)`, append via `redis.eval` with `strlen`/`append`/`expire`. No `PersistentConfig` class and no Redis `config` keys anywhere in the backend at v0.12.4, so the `open-webui:config:*` row was removed. **Update 2026-12-07 at v0.14.0:** `tasks.py` is gone; `backend/open_webui/runs.py` holds `REDIS_RUNS_KEY` (`{prefix}:tasks`), `REDIS_ITEM_RUNS_KEY` (`:tasks:item`), `REDIS_RESPONSE_STREAMS_KEY` (`:tasks:response_streams`, comment: "keys keep their old ':tasks' names, so runs in flight survive an upgrade"), `REDIS_PUBSUB_CHANNEL`, `save_response_stream` / `append_response_stream` (events appended; snapshot rewritten past `max(snapshot_size*2, 4096)`). `SESSION_POOL_TIMEOUT = max(WEBSOCKET_HEARTBEAT_INTERVAL*4, 120)`; `YdocManager.MAX_DOCUMENT_SIZE` 16 MiB; `chat:<id>:session` in `utils/chat.py`; `REDIS_CLUSTER_DYNAMIC_STARTUP_NODES` new in `env.py`; `RAG_*` env names gain fallbacks (`EMBEDDING_*`, `RETRIEVAL_*`), not multi-pod relevant. `utils/models.py` drops `meta.profile_image_url` from the Redis model dict (commit `4360aeee7`, v0.13.4). |
| v0.14.1 re-read 2026-12-17 (migrations, redis 8.2.1, `/ready`, `/health/db`; see the top line) | `gh pr view 36372 -R open-webui/open-webui`; `gh release view v8.2.1 -R redis/redis-py`; `git show v0.14.1:backend/open_webui/main.py` (`readiness_check`, `check_db_health`); helm-charts PR #471 open. |
| open-webui/helm-charts at `open-webui-18.0.0` (local clone, tags filtered for `dev`) | 18.0.0 2026-11-03 appVersion 0.13.0; 17.5.0 2026-10-30 (0.12.5); 17.1.0–17.4.0 all 2026-10-28 (0.12.1–0.12.4). `git diff open-webui-17.0.0 open-webui-18.0.0 -- charts/open-webui` touches only Chart.yaml, CHANGELOG.md and README.md; values.yaml (845 lines), workload-manager.yaml (516), websocket-redis.yaml (112) and service.yaml (38) byte-identical. Chart CHANGELOG: major bump because 0.13.0 "may include breaking migrations". `strategy:` (values.yaml:195) renders as `strategy` on a Deployment, `updateStrategy` on a StatefulSet (workload-manager.yaml:30-36). `service.appProtocol` added by `1b055bb` (2026-05-22), first stable tag containing it `open-webui-14.11.0`; #383 CLOSED 2026-06-28. `websocket-redis.yaml` still `kind: Deployment`, no PVC. Handle `westbrook-ai` 404s on GitHub, so the maintainer handle was dropped. **Update 2026-12-07:** tags `open-webui-18.1.0`–`18.5.0` (18.1.0 to 18.3.0 2026-11-12, 18.4.0 2026-11-18, 18.5.0 2026-11-25, appVersion 0.13.1 to 0.13.5); `git diff open-webui-18.0.0 open-webui-18.5.0 -- charts/open-webui` touches only Chart.yaml, CHANGELOG.md, README.md. Repo main is 18.5.0 / 0.13.5. PR #468 (bump to 0.14.0) is open; PR #467 (security-context defaults and a restricted bundled Redis) and #466 are open and unmerged, so the bundled Redis claims stand. **Update 2026-12-09:** PR #468 merged 2026-12-08; tag and release `open-webui-19.0.0` (Chart.yaml `version: 19.0.0`, `appVersion: 0.14.0`, GitHub release 2026-12-08 18:51 UTC) are on `helm.openwebui.com/index.yaml` next to `19.0.1-dev.*` prereleases. `git diff open-webui-17.0.0 open-webui-19.0.0 --stat -- charts/open-webui` touches only Chart.yaml, CHANGELOG.md, README.md, so values and templates stay byte-identical; CHANGELOG words 19.0.0 as the 0.x major bump that "may include breaking migrations". #467 and #466 still open. `helm.openwebui.com` Last-Modified 2026-12-09 15:52 GMT is the index rebuild, no content change beyond the 19.0.x entries. `image.tag` empty falls back to appVersion; ghcr.io manifests exist for `v0.14.0`, `0.14.0`, `v0.13.5`, `0.13.5`. helm-charts #326, #338, #341, #383 CLOSED COMPLETED. |
| Issue/PR states re-probed 2026-11-04 (one GraphQL query, 72 open-webui/open-webui numbers + 4 helm-charts; no state changed since 2026-10-27; #28818 is a merged PR) | #15162 CLOSED COMPLETED 2026-09-22, maintainer: "Fixed in v0.11.4" (commit `0180efec`). Closed **unmerged** PRs the skill had called merged: #22402, #24099, #24100, #16693, #23896, #19799. #23650 is a PR, closed unmerged 2026-09-22. #16074 returns NOT_FOUND (dropped; the 0.6.41 fix is cited by commit `70948f880`). Issues, not PRs: #19395, #19519, #24412. #17223 is a merged PR. **Update 2026-12-07:** the 73 open-webui/open-webui numbers in the skill re-probed in one GraphQL query (#16074 still NOT_FOUND): no state changed; #20803 is a PR closed unmerged 2026-09-05. New: #35445 (CLOSED 2026-12-01, "Fixed on dev by 209ffacbf"; in v0.14.0, not v0.13.5), #35446 and #35447 (CLOSED 2026-12-01), #35628 (CLOSED 2026-12-04, timeline commit `c8d07ed15`, "fix: open tabs no longer freeze the instance when the Redis Sentinel master stops answering (#35659)", in v0.14.0 only), #34752 (CLOSED 2026-11-21, declined in comment), #34594 / PR #34595 (v0.13.4), #35884, #35868, #35114, #35740, #33008 (v0.12.4). |
| v0.11.1–v0.11.4 release notes, read item by item | **Biggest find: #23733's amplification is fixed in v0.11.1** (commit `a1579a01f` — `utils/middleware.py::streaming_chat_response_handler` now emits `response.output_text.delta` events, not `{'output': full_output()}`), even though the GitHub issue stayed closed won't-fix. Also confirmed: #27622 and #27651 fixed in v0.11.1 (release notes match the earlier issue-state probe); `REDIS_RESPONSE_STREAM_TTL`, `WEBSOCKET_HEARTBEAT_INTERVAL`, `UVICORN_WS_PER_MESSAGE_DEFLATE` added v0.11.1; `REDIS_TASK_TTL`, `ENABLE_CHAT_RESPONSE_STREAM_INPLACE_APPEND` added v0.11.4; revocation fails open on `RedisError` since v0.11.4 (commit `c1615bec2`, `utils/auth.py::is_valid_token`); sign-in rate limiter (PR #29977) and session-pool reaper (PR #29976) no longer break on a Redis blip, both v0.11.4; per-worker model-registry cache (PR #28176) and Ollama-`expires_at` signature fix (commit `649c012e`), both v0.11.4. |
| GitHub issue #23987 (Sentinel coroutine regression) | CLOSED COMPLETED 2026-05-08; fix shipped in 0.9.4 (2026-05-09). |
| Yjs/streaming PRs #23735, #23736, #24124, #24126, #24171 | All CLOSED, not merged. |
| April–May 2026 batch | Merged PRs: #22507, #22980, #23571, #23572, #23573, #23642, #23649, #23709, #23829, #24015, #24420 (mergedAt 2026-03-15 … 2026-05-08). #22734 and #24412 are issues, CLOSED COMPLETED. #23896 is a PR CLOSED unmerged (dropped from the merged table). |
| Nov–Dec 2025 batch | Merged PRs: #18996, #19097, #19488, #19871, #19959, #20076, #20145. #19395 and #19519 are issues, CLOSED COMPLETED. |
| Earlier closed issues #11934, #12325, #14340, #16157, #16979, #18073, #18223, #18366, #18950, #19401, #20142, #21410, #10278, #10365, #16219, #22734, #27622, #27651, #19840, #23939, #23733 (NOT_PLANNED) | CLOSED. #17223 is a merged PR (2025-09-25). #23796, #27663, #28176, #28177, #29165, #29976, #29977 merged PRs. |
| Helm chart issues #326, #338, #341, #383 | All CLOSED COMPLETED (#383 on 2026-06-28). |
| docs.openwebui.com scaling, redis, multi-replica, env-configuration, hardening | All HTTP 200 on 2026-11-04. Raw source: `open-webui/docs` repo; the Redis tutorial is now `redis.md` (was `.mdx`). Refreshed 2026-11-03 (commit `58f0bcf`): WS manager reads only `WEBSOCKET_SENTINEL_*`; one `WEBSOCKET_REDIS_ROOM_CHANNELS` value fleet-wide (stop all, change, start); no rolling updates across a schema change; sticky sessions optional with Redis + WS, required without WS (`9428c87`, `5e1d2ca`) — all already consistent with the skill. **Update 2026-12-09:** all five pages HTTP 200; no commit to their sources in `open-webui/docs` after 2026-12-07 17:17 EST (`dad0609a`), so the Last-Modified bumps are rebuilds; `noeviction` (`redis.md` line 104), `THREAD_POOL_SIZE=500` and the sticky-session wording (`multi-replica.mdx`, "not needed" with Redis plus websockets) re-read and match the skill. **Update 2026-12-07:** all five pages HTTP 200. Docs repo `origin/main` at 2026-12-07: `redis.md` requires `maxmemory-policy noeviction` with no `maxmemory` cap ("stateful store, not a disposable cache"; text already present at `58f0bcf`, missed by the 2026-11-04 pass, so the skill's `allkeys-lru` block was wrong) and documents the `client-output-buffer-limit pubsub` check; `env-configuration.mdx` recommends `THREAD_POOL_SIZE=500` (the example was 2000) with `MALLOC_RELEASE_THRESHOLD`; `multi-replica.mdx` says sticky sessions are not needed with Redis plus websockets, and worth trying if an unstable network disturbs streamed replies. |
| GitHub handles tjbck, Classic298, Ithanil, adam-skalicky, luke-wren, HANIHALILI | Resolve. `westbrook-ai` 404s (dropped). |

## Local source files (`open-webui/open-webui`, anchors at tag `v0.14.1`)

### Configuration / env vars

- `backend/open_webui/env.py` — Redis core (`REDIS_URL`, `REDIS_KEY_PREFIX`, `REDIS_SENTINEL_*`, `REDIS_SOCKET_*`, `REDIS_RESPONSE_STREAM_TTL`, `REDIS_TASK_TTL`), websocket (`WEBSOCKET_*` incl. `WEBSOCKET_REDIS_ROOM_CHANNELS`, `WEBSOCKET_HEARTBEAT_INTERVAL`), `UVICORN_WS_PER_MESSAGE_DEFLATE`, `CHAT_RESPONSE_STREAM_DELTA_CHUNK_SIZE`, `ENABLE_DB_MIGRATIONS`, `ENABLE_STAR_SESSIONS_MIDDLEWARE`.
- `backend/open_webui/config.py` — `ENABLE_BASE_MODELS_CACHE`. No `PersistentConfig` and no Redis config cache.

### WebSocket / Socket.IO

- `backend/open_webui/socket/main.py` — manager boot (`manager_class = AsyncRedisRoomChannelManager if WEBSOCKET_REDIS_ROOM_CHANNELS else socketio.AsyncRedisManager`), `periodic_session_pool_cleanup`, `periodic_usage_pool_cleanup`, `disconnect_user_sessions`, `connect` (excludes `profile_image_url`, `profile_banner_image_url` etc. from the session pool), `heartbeat`.
- `backend/open_webui/socket/redis_room_channels.py` — `AsyncRedisRoomChannelManager` (room channel `f'{self.channel}#{namespace}#{room}'`, ACL error messages).
- `backend/open_webui/socket/utils.py` — `RedisLock`, `RedisDict`, `CachedRedisDict`, `YdocManager`.
- `backend/open_webui/utils/redis.py` — `parse_redis_url`, `build_sentinel_url`, `build_sentinel_kwargs` (v0.12.1+), `_build_sentinel`, `SentinelRedisProxy`, `_CONNECTION_POOL`.

### Tasks, streaming snapshot, auth

- `backend/open_webui/runs.py` (`tasks.py` before v0.14.0) — `REDIS_RUNS_KEY`, `REDIS_PUBSUB_CHANNEL` (`{prefix}:tasks:commands`), `save_response_stream` / `append_response_stream` (`{prefix}:tasks:response_streams:<run_id>`).
- `backend/open_webui/utils/auth.py::is_valid_token` — DB `session_stamp` check, then Redis revocation inside `except RedisError` fail-open.
- `backend/open_webui/utils/rate_limit.py::RateLimiter.is_limited` — Redis-backed sign-in limiter.

### Model icons / profile images

- `backend/open_webui/models/models.py` — `profile_image_url: str | None = None` (was `'/static/favicon.png'` at 0.9.x).
- `backend/open_webui/routers/models.py::get_model_profile_image` — `GET /model/profile/image`.
- `backend/open_webui/utils/validate.py::validate_image_url` (was `validate_profile_image_url` in `routers/auths.py`).
- `backend/open_webui/main.py` — `@app.get('/ready')`, `ENABLE_STAR_SESSIONS_MIDDLEWARE` wiring.

### Helm chart (`open-webui/helm-charts`, tag `open-webui-19.0.0`)

- `charts/open-webui/values.yaml` — `websocket:` block (bundled `redis:` sub-block, `existingSecret`), `replicaCount`, `service.appProtocol`, probes default `{}`.
- `charts/open-webui/templates/workload-manager.yaml` — `$kind` selection, env wiring for `ENABLE_WEBSOCKET_SUPPORT` / `WEBSOCKET_MANAGER` / `REDIS_URL` / `WEBSOCKET_REDIS_URL`.
- `charts/open-webui/templates/websocket-redis.yaml` — bundled Redis `kind: Deployment`, no PVC.

### CHANGELOG

- `CHANGELOG.md` — grep by version (`## \[0\.12\.1\]`) or keyword (`redis`, `sentinel`, `websocket`, `Database Migrations`, `Security Advisory`). It carries migration warnings the GitHub release body can omit.

## GitHub issues

```
gh issue view 23733 --repo open-webui/open-webui     # Socket.IO frame amplification (THE BIG ONE)
gh issue view 15162 --repo open-webui/open-webui     # direct-connection multi-worker routing — FIXED v0.11.4
gh issue view 19840 --repo open-webui/open-webui     # RedisCluster publish — FIXED, ships v0.11.2 (PR #29165)
gh issue view 23987 --repo open-webui/open-webui     # Sentinel coroutine regression in 0.9.1
gh issue view 23939 --repo open-webui/open-webui     # 0.9.0/0.9.1 loading and login issues — CLOSED 2026-04-22
```

## GitHub PRs — closed, not merged (the Yjs / streaming attempts)

```
gh pr view 23735 --repo open-webui/open-webui        # delta emission
gh pr view 23736 --repo open-webui/open-webui        # resumable WS streaming with seq replay
gh pr view 24124 --repo open-webui/open-webui        # Yjs streaming attempt 1
gh pr view 24126 --repo open-webui/open-webui        # Yjs streaming attempt 2
gh pr view 24171 --repo open-webui/open-webui        # Yjs streaming attempt 3
```

## GitHub PRs — merged April–May 2026 batch

```
gh pr view 22507 --repo open-webui/open-webui        # /ready endpoint
gh pr view 22980 --repo open-webui/open-webui        # WS heartbeat non-blocking
gh issue view 22734 --repo open-webui/open-webui     # RedisDict race fix (issue)
gh pr view 23571 --repo open-webui/open-webui        # TCP keepalive
gh pr view 23572 --repo open-webui/open-webui        # REDIS_SOCKET_CONNECT_TIMEOUT
gh pr view 23573 --repo open-webui/open-webui        # REDIS_HEALTH_CHECK_INTERVAL
gh pr view 23642 --repo open-webui/open-webui        # invalidate stale Socket.IO sessions
gh pr view 23649 --repo open-webui/open-webui        # REDIS_KEY_PREFIX for tool/terminal caches
gh pr view 23709 --repo open-webui/open-webui        # BaseHTTPMiddleware → pure ASGI
gh pr view 23829 --repo open-webui/open-webui        # chat:outlet stale write-back
gh pr view 24015 --repo open-webui/open-webui        # default avatar 302 redirect
gh issue view 24412 --repo open-webui/open-webui     # arena model profile images (issue)
gh pr view 24420 --repo open-webui/open-webui        # profile_image_url safe-scheme validation
```

## GitHub PRs — Nov–Dec 2025 batch

```
gh pr view 18996 --repo open-webui/open-webui        # user-specific Socket.IO rooms
gh pr view 19097 --repo open-webui/open-webui        # /api/models perf + drop profile_image_url
gh issue view 19395 --repo open-webui/open-webui     # Redis-shared MODELS state (issue)
gh pr view 19488 --repo open-webui/open-webui        # rediss:// TLS via python-socketio 5.15.0
gh issue view 19519 --repo open-webui/open-webui     # base64 stripped from most endpoints (issue)
gh pr view 19871 --repo open-webui/open-webui        # SCAN instead of KEYS
gh pr view 19959 --repo open-webui/open-webui        # model avatar Cache-Control
gh pr view 20076 --repo open-webui/open-webui        # MCP OAuth multi-node
gh pr view 20145 --repo open-webui/open-webui        # SentinelRedisProxy async-generator
```

## Helm chart issues / PRs

```
gh issue view 338 --repo open-webui/helm-charts      # confirms helm chart is supported
gh issue view 341 --repo open-webui/helm-charts      # WEBSOCKET_REDIS_URL from Secret (fixed v13.2.0)
gh issue view 383 --repo open-webui/helm-charts      # gateway-API appProtocol — CLOSED 2026-06-28
```

## Documentation pages (docs.openwebui.com)

```
https://docs.openwebui.com/getting-started/advanced-topics/scaling
https://docs.openwebui.com/tutorials/integrations/redis
https://docs.openwebui.com/troubleshooting/multi-replica
https://docs.openwebui.com/reference/env-configuration
https://docs.openwebui.com/getting-started/advanced-topics/hardening
```

Source repo for the docs (markdown lives here, useful for `gh api`):

```
https://github.com/open-webui/docs
```

Pull pages directly via `gh`:

```
gh api repos/open-webui/docs/contents/docs/getting-started/advanced-topics/scaling.md \
  --header "Accept: application/vnd.github.raw"

gh api repos/open-webui/docs/contents/docs/tutorials/integrations/redis.md \
  --header "Accept: application/vnd.github.raw"

gh api repos/open-webui/docs/contents/docs/troubleshooting/multi-replica.mdx \
  --header "Accept: application/vnd.github.raw"

gh api repos/open-webui/docs/contents/docs/reference/env-configuration.mdx \
  --header "Accept: application/vnd.github.raw"
```

## Repos

```
https://github.com/open-webui/open-webui                # the app
https://github.com/open-webui/helm-charts               # helm chart
https://github.com/open-webui/docs                      # documentation source
https://helm.openwebui.com/                             # helm repository URL
```

## Maintainer + key contributor handles

- `tjbck` — primary maintainer. Authoritative on architecture decisions (#23733).
- `Classic298` — collaborator. Authoritative on Postgres-vs-SQLite at scale.
- `Ithanil` — operator who reported #23733 with measurements.
- `adam-skalicky` — author of #19097 (group-IDs preload + profile_image_url strip).
- `luke-wren` — auditor of remaining icon-bloated endpoints (#18950 thread).
- `HANIHALILI` — author of the earlier, unmerged RedisCluster `publish()` fixes (#19840); the change that finally landed was PR #29165 (2026-08-29).

## GitOps with Argo CD (added 2026-12-17)

| Source | Claim | Version |
|---|---|---|
| https://github.com/open-webui/helm-charts/issues/469 , /issues/470 | `helm.openwebui.com` index.yaml empty (gzip clients), both open 2026-12-17 | — |
| https://github.com/open-webui/helm-charts/blob/main/.github/workflows/helm-release.yml | Charts pushed to `oci://ghcr.io/open-webui/helm-charts`; `helm show chart` there returned 19.0.0 / appVersion 0.14.0 on 2026-12-17; dev prereleases `19.0.1-dev.*` published several times a day | 19.0.0 |
| https://github.com/open-webui/helm-charts/blob/open-webui-19.0.0/charts/open-webui/templates/pvc.yaml | No PVC rendered when `persistence.existingClaim` is set; data mounted at `/app/backend/data` (`workload-manager.yaml`); `ollama.enabled`, `pipelines.enabled`, `websocket.redis` default on (`values.yaml`) | 19.0.0 |
| https://github.com/open-webui/open-webui/blob/v0.14.1/backend/open_webui/storage/provider.py | Local storage stores `os.path.join(UPLOAD_DIR, filename)` and `get_file` returns the stored path as-is: absolute paths in the `file` table | v0.14.1 |

## kubectl-to-chart takeover: cert-manager and apply mode (added 2026-12-18)

| Source | Checked | What it backs |
|---|---|---|
| cert-manager v1.22.0 `pkg/controller/certificate-shim/sync.go` l.460-467, `ingresses/controller.go` l.124-141, `pkg/controller/util.go` `onlyUpdateWhenResourceChanged` | 2026-12-18 | Non-owned Certificate skipped with an info log; delete event requeues only the controlling (old) Ingress; resync with an unchanged resourceVersion is dropped |
| cert-manager v1.22.0 `internal/controller/certificates/policies/policies.go`, `checks.go` | 2026-12-18 | A new Certificate adopts a Secret whose cert still matches issuer, key and spec (no reissue) |
| Argo CD v3.5.13 `docs/user-guide/sync-options.md` "Client-Side Apply Migration"; `gitops-engine/pkg/sync/common/types.go` l.55 | 2026-12-18 | Migration on by default (since 3.3.0), one manager, default `kubectl-client-side-apply`, annotation override |
| Lab move to the chart under Argo CD | 2026-12-18 | Certificate gone after old Ingress deletion, recreated after an annotation change on the new Ingress, existing Secret kept |

## Refresh procedure

To refresh this skill against current upstream state:

1. `git -C <open-webui clone> fetch --tags` and read files at the release tag (`git show <tag>:<path>`)
2. Read CHANGELOG entries since the last skill update for `websocket`, `redis`, `valkey`, `scaling`, `multi-pod`, `replica`, `thumbnail`, `profile_image`.
3. `gh issue view 23733 --repo open-webui/open-webui` — check status.
4. `gh issue list --repo open-webui/open-webui --state open --label scaling` (or `multi-pod`, etc.)
5. `gh pr list --repo open-webui/open-webui --state merged --limit 50 --search "redis OR websocket OR scaling"` — note new fixes.
6. Update `references/known-issues.md` "Fixed" table and `references/configuration.md` if new env vars appeared.
