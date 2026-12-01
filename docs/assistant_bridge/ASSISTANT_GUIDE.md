# Assistant Bridge Guide

CareerEng can be called by external AI assistants such as Codex, Claude Code, Cursor, or future memory/router systems.

The bridge is intentionally generic. Do not treat it as Codex-only.

## When To Use The Bridge

Call the assistant bridge when the user message is about:

- CareerEng commands or workflows.
- Job search, target companies, career sites, applications, or application status.
- Resume, CV, persona, profile, or project progress that may affect job search.
- Career intent, target roles, learning plans, role strategy, or capability gaps.
- Application feedback such as rejection, in-process status, interview signals, or matching strategy.
- Interview preparation, interview records, or interview follow-up.
- User corrections about a CareerEng route, action, or stored memory.

Use:

```bash
python -m careereng assistant ingest --client codex --thread <thread_id> -m "<message>"
```

Replace `codex` with the active assistant client if needed, for example `claude-code`, `cursor`, or `other`.

After reading this guide, also read `docs/assistant_bridge/CODEX_CONTEXT.md` when it exists. That file is the lightweight assistant-facing overlay that evolution runs may update with current routing lessons and memory-intake guidance.

## Explicit Trigger

`@career` is the explicit trigger.

Examples:

- `@career 检查投递状态`
- `@career 总结一下投递情况`
- `@career 我想投 AI infra，需要补什么？`
- `@career 帮我准备 NVIDIA SDET 面试`

When a message starts with `@career`, send it to `assistant ingest`.

## Thread Scope

For multi-turn career conversations, the user should start a new assistant thread and begin with `@career`.

An explicit `@career` message can open a CareerEng scope for the current thread when it is about:

- profile/resume signals
- career intent or strategy
- application feedback
- interview records

Follow-up messages in that same dedicated thread can be sent to `assistant ingest` even if they do not repeat `@career`.

In a mixed software-development thread, do not automatically inherit CareerEng scope. Only ingest explicit `@career` messages unless the user clearly confirms that the thread is now a CareerEng career conversation.

Close scope with:

```bash
python -m careereng assistant end --client codex --thread <thread_id>
```

or by ingesting:

```bash
python -m careereng assistant ingest --client codex --thread <thread_id> -m "@career end"
```

## Execution Rule

### Desktop Identity And Cleanup

Pause retains the selected site's frozen plan and resumes only on user intent.
Cancel archives that site's execution, fences its leases/actions and prohibits
checkpoint recovery; a new run starts fresh while retaining application dedupe.
Cancellation receipts may still expose real runtime cleanup, but obsolete
history must not block a new task. Use batch-scoped browser release when handling
old cleanup; never release a replacement browser using only a stale site name.

Use `careereng_get_batch_progress` to answer user progress questions read-only;
do not send a guidance query that makes a worker switch to replying. Due ordinary
notifications include bounded `summary_context` snapshots. Let the LLM combine
them into a natural summary with reliable counts, meaningful changes and user
actions, rather than translating raw phase events. Preserve configurable cadence,
urgent delivery and final presentation receipts; unknown quantities are not zero.

If Desktop reports a completed/idle turn but the site remains unfinished,
prepare a read-only probe and record actual task/epoch/revision-fenced evidence.
The existing supervisor can plan a bounded continuation from the current work
item; consume those actions independently of notification cadence. Do not infer
idle from a registry label or resume user-paused/waiting/cancelled work. Do not
reset the phase or Apply Plan or send duplicate pending continuation commands.

CareerEng reads the actual caller task from Desktop MCP request metadata.
Register the calling main task before launching work; only it may control workers
and acknowledge Desktop action receipts. Register reused child tasks again for
their new work item. Children may read and execute only their assigned scope;
they report login completion but must not call the supervisor resume tool.

Business completion/cancellation and lifecycle cleanup are separate. Read
`reconciliation` from monitoring, batch status or action listing even after the
batch becomes terminal. Keep receipt-only monitoring until `cleanup_complete`,
or report the explicit unresolved actions when Desktop cannot perform them.
Do not automatically resume cancelled business work to finish cleanup.

Prepare every probe/interrupt/close action before using Desktop tools. To record
actual task state, pass `observation` to `careereng_ack_worker_action` with the
returned `observation_fence` fields (`agent_id`, `control_epoch`,
`worker_revision`), a supported `runtime_state` and a non-empty evidence
`summary`. Refresh a rejected stale observation rather than changing the fence
to match blindly. A transport receipt alone never proves that a task stopped.
Browser release is confirmed independently by CareerEng's runtime owner.
If launch specs return `blocked_workers`, handle their read-only `probe_action`
before requesting launch specs again. Probe and cleanup actions never authorize
new applications or restoration of an archived Apply List.

The bridge returns structured JSON with:

- `data_category`
- `suggested_action`
- `suggested_command`
- `should_save`
- `should_execute`
- `thread_scope`

First version rule:

- Save and classify relevant messages.
- Suggest commands.
- Do not automatically execute high-impact commands unless the user explicitly asks and the assistant is already allowed to run project commands.
- If there is no `@career` and no active scope, use the bridge for suggestion first.

## Running Site Workflows

Codex Desktop or another main assistant coordinates CareerEng; it does not create a separate runtime host per site.

Before starting browser work, start the one workspace host in the local user terminal when it is not already running:

```zsh
cd /Users/alexlee/Desktop/gh/careerEng
.venv/bin/python -m careereng runtime-host serve
```

Do not search for its socket, invent another launch command, start a second host, directly launch another browser runtime, or switch to a provider backend when host access fails. If `careereng_runtime_host_status` reports a permission error, report that error; it does not prove the host is stopped.

1. Use `careereng_get_context` to inspect the active batch and target site before changing its execution state.
2. Multiple sites may run concurrently up to `agent.site_parallelism`. Native launch and resume share CareerEng's durable capacity queue. A user-waiting site retains its reserved slot unless its worker explicitly reports a release decision; siblings may use other available slots.
3. When the user completes a browser-only step, continue the same target site from its retained page and durable state. Do not restart unrelated sites or create another host.
4. The configured execution backend is fixed for a running host. Do not switch between provider and Codex execution during a run.
5. Use site-scoped pause, stop, or cancel when changing one worker. These commands revoke that work item's execution lease and do not stop sibling sites in the batch.
6. Treat `pause_unconfirmed` as transport uncertainty, not job failure. Resume reconstructs the worker from durable state instead of trusting the unconfirmed thread.
7. Ordinary phase completion keeps the same site work item, Codex thread, and browser. CareerEng advances phase context synchronously and automatically continues a non-terminal item if its current turn ends.
8. Internal heartbeat traffic is not a Desktop progress stream. Register the current main task and consume durable phase, attention, recovery, evolution, and terminal events through CareerEng. Registration alone does not start a push service.
9. For ranking-enabled sites, `ranking_pending` completes evaluation only; CareerEng materializes `ready_to_apply` and `deferred_by_rank`, then continues selected jobs to real application outcomes.
10. If bounded technical recovery is exhausted, report `waiting_user` rather than a job failure. A user continuation reissues the same durable work item, recreates only a dead scoped browser runtime when necessary, and resumes the current phase/item.
11. Recovery never reruns completed phases. Retrieval continues its saved checkpoint with dedupe; apply uses the frozen Apply List and reconciles an uncertain active item from that item's Job URL before continuing.
12. Explicit continuation uses the original batch and retained work item. Pass its `source_batch_id`; resource loss or a failed attempt does not authorize creating a recovery batch. Restore required services/browser, then continue the retained phase/item under the existing Skills. Login is a temporary prerequisite, not a reset of completed phases or the frozen Apply List. Report unavailable or ambiguous retained state rather than silently cloning it. Completed, cancelled or archived execution is not resumable.
13. Evolution is non-blocking side work. A completed site releases its browser worker and the business batch remains terminal. The main agent handles durable evolution requests through the existing proposal, snapshot, apply, evaluation, and rollback flow.
14. External network/provider/service/browser-process interruptions enter checkpoint recovery and notification only. They do not trigger evolution unless later evidence explicitly diagnoses a CareerEng-internal defect.
15. After CareerEng accepts a job workflow, retain its scoped records and lifecycle controls. Execute returned actions using supported Desktop tools and record real results. Ordinary guidance uses Desktop messaging without an extra CareerEng execution queue; pause/resume/cancel still require formal lifecycle actions. Infrastructure diagnosis may inspect an underlying worker read-only.
16. While the current main-agent turn is monitoring active work, call `careereng_wait_agent_events` with the last observed cursor. Handle returned events and acknowledge only the cursor actually processed. If user input interrupts the wait, read the durable inbox first on the next CareerEng turn.
17. CareerEng does not run the old App Server push/retry bridge. Urgent notifications use the worker-mediated relay described below; actual periodic main-task polling remains the fallback. A child's completion notification is separate and does not consume CareerEng events.

### Visible Desktop Launch And Monitoring

For existing resume variants, read `workspace/cv/README.md` and pass explicit
`resume_selection` to `careereng_start_jobs_batch`. Omission keeps the default
English export. Example shape (site keys and job references must be real):
`{"default":"default","sites":{"site-key":"chinese_cv"},"jobs":{"site-key":{"exact-job-id-or-url":"default"}}}`.
Selection is job > site > default. Job overrides are declared before starting;
this is not an automatic JD-driven CV rewrite or an in-flight file switch.
Use exactly one PDF per variant's exports directory and its matching `cv.md`.
The batch freezes those artifacts; recovery and appended work retain them.
An explicit missing/ambiguous variant is an error, not permission to fall back.

1. Check formal MCP/host reachability and current batch state. Do not use temporary Python wrappers to bypass a stale Desktop MCP connection.
2. A request to apply to sites without explicit continuation is a new run: first register the current main task and verify the active site selection, then call `careereng_start_jobs_batch`. This entry retires prior session batches before creating new execution. Archived site checkpoints cannot be resumed; historical dedupe remains available. For explicit continuation of the current batch, use the resume entry. Reusing a visible task does not restore its previous Apply List. The supervising LLM chooses between these two intents; the runtime does not infer intent from keywords.
3. Obtain `careereng_list_worker_launch_specs`. Its `desktop_task` contract requires a visible Desktop task, not `spawn_agent`. For a new task, use Desktop `create_thread`, following its project/environment rules, with the supplied work-item prompt and a clear company title. For reuse, use the returned existing task ID; do not guess another task by site name.
4. Register the resulting ID and current main task ID through `careereng_register_native_worker`, including session ID and control epoch, and acknowledge the actual launch action. Confirm the task is accessible; expose its returned task link. Do not claim an action succeeded merely because a plan exists.
5. Before executing subsequent lifecycle actions, call `careereng_prepare_worker_action`. It rejects obsolete activity/epoch/binding plans. A `probe` is read-only task inspection, not interruption. Fresh tool/phase evidence can be reported through the state tool; an unchanged active label cannot be used to manufacture heartbeats. If Desktop lacks the required control operation, record a failed receipt and report it, without switching transports.
   Launch specs expose only admitted work; `scheduling.queued` is not permission
   to start a task. Re-read launch specs/actions when capacity changes. Do not
   manually free a login-waiting site's slot. The shared jobs Skill guides the
   child to report `wait_decision` (slot_policy, reason, evidence, resume_condition)
   through its native state report. Released work remains resumable and rejoins
   the FIFO queue through the explicit batch/site resume entry. Browser resources
   and slot ownership are separate; retaining a page does not authorize execution.
6. Immediately after dispatch, read `monitor_policy` from context, launch specs, or monitor results and start the bounded monitoring loop described below. Poll the durable inbox with the explicit current `batch_id` and process control actions irrespective of notification timing. Re-read the policy between waits; do not replace `poll_interval_seconds` with a hard-coded value. Sending work or registering the main task does not start this loop automatically.
7. The main Agent summarizes due `notifications` in a non-empty **final reply**, including the site, verified result/blocker and any required user action. Commentary or transport acceptance alone is not presentation. On the next supervising turn, first acknowledge the previously rendered reply using `careereng_ack_notifications(delivery_id, final_response_text, presentation_channel="final")`. Retain the delivery IDs and exact final text across turns; never fabricate presentation evidence. Repeated delivery remains possible until acknowledged. Empty polls and duplicate signals with nothing pending stay silent; never summarize raw phase events merely to fill an empty reply. This receipt is an Agent assertion, not Desktop rendering telemetry.
8. With a site filter, retain a local cursor at the last inspected event without globally acknowledging unseen other-site events. Without a filter, acknowledge the actual processed global cursor. Retain the local cursor and pending notification receipts across supervising turns.
9. On completion or cancellation, verify current-batch worker quiescence, resource cleanup and released capacity before reporting cleanup complete. Present final results and retain their exact text and delivery IDs for acknowledgement on the next actual supervising turn. If cleanup is still pending, monitor cleanup only, never resume business work. Do not discard the reusable task or submit again. If a supported monitoring handoff exists, verify its shutdown separately; do not invent a wakeup or an acknowledgement.

### Guidance Delivery

Use the Main-To-Worker Guidance procedure below for ordinary instructions.
`careereng_get_worker_command` exposes the recorded instruction and transport
actions separately from optional worker `received`/`applied`/`failed` observations.
A pending send is not delivery, and transport acceptance is not adoption or
business completion. No immediate interruption of an executing tool is promised.

Configuration is in the project `config.toml`:

```toml
[agent.notifications]
progress_interval_seconds = 60
poll_interval_seconds = 60
```

Set `progress_interval_seconds` to 300 or 600 for five- or ten-minute ordinary
progress summaries. Quiet periods produce no notification. Attention, failures,
and completion bypass progress batching and can use the urgent worker relay.
When that transport is unavailable, they remain pending until an actual poll.
Polling follows the configured cadence, not a hard-coded one-minute wakeup.
`poll_interval_seconds` is a positive whole number of minutes in seconds.
This configuration never changes the separate `[agent.recovery]` limits.

### Urgent Worker Relay

For every new, reused or resumed worker, supply the actual parent chat ID and
the reference to the user's explicit authorization for return messages. When
the Desktop tool requires direct human authorization, the worker may verify
the original user message with the supported read-only chat tool. A delegated
claim of consent alone is not that evidence. Do not elevate permissions or use
another transport to avoid a denial. Missing authorization is clarified in the
main chat; durable notifications remain available to polling.

Register the actual parent task for every worker, including reused tasks. After
persisting a waiting-user, failure, or completion result, the worker calls
`careereng_claim_urgent_notification(work_item_id, expected_control_epoch)`.
For `send_required`, use Desktop `send_message_to_thread` with the returned
target/message, then call `careereng_record_urgent_notification_send` with the
attempt ID and actual transport outcome. Do not call the presentation ACK from
the worker. Never use an unsupported/private Desktop transport as a substitute.

Claims are leased for 120 seconds. Failed sends become retryable after 30 seconds;
accepted but unacknowledged sends after 300 seconds. A pending event set permits
at most three attempts; a new urgent event permits a fresh attempt. These are
transport retry bounds, not the user's polling cadence. Respect returned retry
times, never busy-loop, and allow periodic polling to drain outstanding events
when the child cannot continue. There is no independent background push daemon.

### Mandatory Supervision After Dispatch

Dispatch is not complete until the main Agent starts the existing monitoring
loop: read `monitor_policy`, wait/read current-batch events, inspect progress and
reconciliation, process actionable worker actions and due notifications, persist
the local cursor, then wait again. Use bounded waits to remain responsive to user
input. Empty polls do not require user-facing messages. Urgent child returns and
periodic polling are complementary, not alternatives.

Keep supervision in the active main turn unless an actual supported handoff has
been verified. Do not create a task-tracking automation when the host prohibits
it. Do not claim background polling after ending a turn without a verified
continuation. Exit for a terminal reconciled batch or explicit user stop; if the
host interrupts monitoring or cannot continue, state that limitation rather
than pretending supervision is still running. Preserve pending presentation
receipts without restarting terminal business work.

### Main-To-Worker Guidance

Use the existing scoped command record and Desktop send action. Prepare the
action, send its message once to the registered child, and record the actual
transport result. Ordinary guidance is sent even while that child is running;
CareerEng does not intercept the next browser/state call to deliver it. Desktop
owns reception, and the worker decides how to apply the instruction while
preserving actual progress. Optional adoption receipts are observations, not
permission to perform the next business operation.

Do not infer completed execution from an accepted message. Check actual turn
evidence when needed; a busy send need not interrupt a currently executing tool.
Pause/cancel/resume still use their formal lifecycle interfaces and fences.
This does not change the worker-to-main urgent queue or polling fallback.

The main task consumes a signal by reading the indicated batch/site inbox,
presenting pending notifications, and acknowledging their delivery IDs. A signal
does not authorize resume or application operations. Transport acceptance does
not prove execution, user visibility, or durable Desktop queueing while busy.
Busy/idle behavior of the Desktop tool is a live-validation requirement, not an
assumption. The existing local polling interval is configured to 300 seconds;
do not hard-code that value or reactivate a paused monitor during development.

For direct lifecycle commands, see `docs/assistant_bridge/COMMANDS.md`.

## MCP Execution Tools

Use MCP tools in this order:

1. Inspect host and batch context with `careereng_runtime_host_status` and `careereng_get_context`.
2. For an active site task, call `careereng_get_work_item_context`.
3. Discover the current task's browser or state capabilities with its `careereng_work_item_list_*_tools` tool.
4. Execute only through the matching `careereng_work_item_*` tool. Pass the task context's `lease.context_revision` unchanged to every mutating browser/state call.
5. Finish a phase with `careereng_work_item_phase_result`. During apply, also pass the single current `scope.apply_target_job_ids` value unchanged; a stale revision or target is rejected and must not be retried against refreshed context.

Do not maintain a static list of browser controls in this guide. Browser and state tools are discovered from the current work item because they are scoped to its site and phase.

## Action Cards

When CareerEng needs Codex/user review instead of immediate execution, it may create an action card under:

```text
workspace/action_cards/open/
```

Use these commands:

```bash
python -m careereng action-card list
python -m careereng action-card show <card_id>
python -m careereng action-card close <card_id> --result "<summary>"
```

Action cards are review tasks. Do not treat them as automatic permission to modify files or run high-impact workflows.

## Data Categories

The bridge classifies data into six first-version categories:

- `careereng_command`: user wants CareerEng to do something.
- `profile_resume_signal`: resume, CV, profile, capability, or project progress signal.
- `career_intent_strategy`: target roles, target companies, role strategy, learning plan, or career direction.
- `application_feedback`: application outcome, status, rejection, in-process, or strategy feedback.
- `correction`: user correction for wrong route/action/memory.
- `interview_record`: interview preparation, live interview notes, or interview follow-up.

## Local Source Of Truth

CareerEng local files are the source of truth.

Adapter backends may classify, summarize, or retrieve long-context memory, but they must write results back into CareerEng local storage.

For user-facing analysis, prefer this read order:

- Summary JSON/JSONL first: machine-readable facts and lifecycle state.
- Markdown reports second: quick human-readable views rendered from facts.
- Evidence last: events, traces, snapshots, metrics rows, and action cards for root-cause inspection.

Do not treat Markdown reports as a separate source of business truth. If a report and summary disagree, inspect the summary and evidence before answering.

Primary paths:

- `workspace/assistant_bridge/intake_events.jsonl`
- `workspace/assistant_bridge/action_events.jsonl`
- `workspace/assistant_bridge/correction_events.jsonl`
- `workspace/assistant_bridge/routing_examples.jsonl`
- `workspace/assistant_bridge/thread_state.json`
- `workspace/memory/profile_signals.jsonl`
- `workspace/memory/intent_signals.jsonl`
- `workspace/memory/application_feedback_signals.jsonl`
- `workspace/application_summary/application_summary.json`
- `workspace/metrics/`
- `workspace/reports/`
- `workspace/sites/<site>/events/`
- `workspace/interviews/events.jsonl`

## Career Memory Promotion

Assistant bridge stores raw intake events and typed raw signals. Long-term job-search memory is owned by `careereng/career_memory/`, not by the bridge.

Promote stored assistant signals into unified memory units with:

```bash
python -m careereng career-memory promote
```

Memory units are stored at:

```text
workspace/memory/memory_units.jsonl
```

When Codex can see a long current thread, it may curate the recent career-relevant messages into JSON/JSONL memory candidates and import them:

```bash
python -m careereng career-memory import-candidates /path/to/memory_candidates.jsonl
```

This keeps Codex responsible for thread-level understanding, while CareerEng validates, deduplicates, and persists local memory.

When the user asks to summarize or persist a dynamic number of recent assistant messages, keep that number as explicit evidence metadata instead of hard-coding a fixed window:

```bash
python -m careereng assistant import-recent /path/to/memory_candidates.jsonl \
  --limit 100 \
  --source-client codex \
  --source-thread <thread_id>
```

Use the requested number directly. For example, `总结最近 30 条对话` should use `--limit 30`; `总结最近 100 条对话` should use `--limit 100`.

`assistant import-recent` is the preferred wrapper for recent-N conversation intake. It imports the candidate file through the existing career-memory validator, records `workspace/assistant_bridge/intake_state.json`, and refreshes `workspace/assistant_bridge/context/latest.md`.

Before creating the candidate file:

- Read `workspace/assistant_bridge/context/latest.md`.
- Inspect existing `workspace/memory/memory_units.jsonl`.
- Inspect existing `workspace/evolution/browser_control/lessons.jsonl`.
- Import only missing, evidence-backed content.
- Use the existing categories: `profile_resume_signal`, `career_intent_strategy`, `application_feedback`, `correction`, `interview_record`, `evolution_lesson`.
- Do not invent a new schema for one new observation.

Split recent-N summaries before importing:

- Career profile, intent, application feedback, interviews, and reusable evolution lessons may become career-memory candidates.
- Current development tasks, next steps, boundaries, and verification instructions belong in the taskboard, not career memory.
- One-off process control, transient command chatter, and temporary debugging narration should be ignored unless it produced a durable lesson.
- Taskboard updates must be proposed to the user first. Only write them after explicit confirmation with `python -m careereng taskboard update <file>`.

The imported memory units should preserve:

- `facts.source_message_limit`
- `facts.source_client`
- `facts.source_thread_id`
- `evidence_refs[].scope`, such as `recent_100_messages`

First version rule: CareerEng does not automatically read Codex thread history. Codex curates the visible/recent thread context into candidates; CareerEng validates, deduplicates, and stores them.

## Adapter Boundary

Processor adapters are pluggable.

The default adapter is local rule-based classification. Future adapters can use stronger long-context or typed-memory systems.

The adapter may help with:

- classification
- semantic labels
- detected entities
- signal extraction
- routing example generation
- thread summarization

The adapter must not own CareerEng storage, command execution, or business history.

## Evolution Outputs For Assistants

Assistant-router evolution may update:

- `workspace/assistant_bridge/routing_examples.jsonl`
- `docs/assistant_bridge/CODEX_CONTEXT.md`

Assistant-router evolution should only propose changes to this guide or `AGENTS.md`; it should not automatically rewrite those stable policy files.
