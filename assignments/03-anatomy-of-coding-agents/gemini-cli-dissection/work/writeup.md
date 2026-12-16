# Week 3A · Inside a Coding Agent

**Name** Imad Aouf
**Environment** Gemini CLI 0.64.0 on macOS, launched from zsh with the lab's Python virtual environment
**Model** `gemini-3.5-flash-lite` via Gemini API-key authentication
**Session commit** `5f470eb`

## Part I — Session

Gemini received the single prescribed prompt. It read the task, reproduced the two baseline test failures, inspected the cart and pricing code, and searched for callers of the total calculation. It fixed item accumulation, calculated discounts before tax, and added untaxed shipping after tax. A second run exposed three legacy totals that omitted the new shipping fee. Gemini updated those totals and added eight shipping tests. Its final pytest call passed, a supplemental Git inspection failed because the system Git shim could not locate Xcode command-line tools, and Gemini then reported completion. Codex operated the terminal, approved the specific commands and edits, and independently ran pytest. No corrective prompt or manual code edit was made during the experiment. The local `/tools` and `/quit` commands came after the agent's final answer.

| Metric | Result |
|---|---|
| Model-directed user prompts | 1 |
| API requests | 17 attempts, 14 successful responses, 3 HTTP 503 errors |
| Tool events in the timeline | 18, all marked successful by telemetry |
| Tool calls in the CLI exit summary | 19, all marked successful by the CLI |
| Baseline pytest | 12 passed, 2 failed |
| Final pytest | 22 passed in Gemini, 22 passed independently |

The terminal showed a read of `tests/test_cart.py` in Gemini's initial batch. The generated timeline omits that read, which accounts for the one-row difference in the observed counts. Shell commands can return a nonzero exit code while the tool successfully returns their output. The failed pytest runs and Git command are examples, despite the zero tool failures in the timeline. [Timeline](submission/session_timeline.txt).

## Part II — System prompt annotation

### Outline

| Prompt section | Purpose |
|---|---|
| Core Mandates | Protect credentials and source control, limit context growth, maintain engineering standards, and report changes of phase. |
| Available Sub-Agents | Govern when delegation is appropriate and what context to hand off. |
| Available Agent Skills | Describe what skills are available and how to activate them. |
| Hook Context | Describe how hooks can contribute operational context. |
| Primary Workflows | Define the development lifecycle and the workflow for new applications. |
| Operational Guidelines | Set the tone, safety constraints, tool sequencing and interaction conventions. |
| Git Repository | Govern diffs, staging and committing in a shared checkout. |

### Annotations

| Section | Evidence from the exported prompt | Behavior and failure prevented |
|---|---|---|
| Tone and Style | “Adopt a professional, direct, and concise tone suitable for a CLI environment.” | Favors compact updates a developer can follow in the terminal. Reduces the chance that warnings or results are buried in chatter. |
| Engineering Standards | “Do not take significant actions beyond the clear scope of the request without confirming with the user.” | Requires consent before scope expansion. Prevents an innocuous question about a bug from turning into an unrequested edit. |
| Development Lifecycle | “Research -> Strategy -> Execution” and “Plan -> Act -> Validate” | Asks the agent to inspect the actual state, choose a tested change and run checks. Prevents declaring a guessed fix complete without evidence. |
| Tool Usage | “Do NOT make multiple calls to the `replace` tool for the SAME file in a single turn.” | Serializes edits to one file so subsequent edits can use the latest contents. Prevents concurrent replacements from matching stale text or overwriting one another. |
| Topic Updates | “Always call update_topic in your first turn.” | Gives the operator a named phase before the agent starts a multi-step task. Reduces uncertainty about what the terminal is doing. |
| Security & System Integrity | “Do not stage or commit changes unless specifically requested by the user.” | Leaves staging and commits under operator control. Prevents accidental inclusion of unrelated files or experiment artifacts. |
| Context Efficiency | “The agent passes the full history with each subsequent message.” | Encourages bounded tool output and efficient use of context. Avoids repeatedly paying to process a large, irrelevant early result. |

The cart instruction about integer cents appears in the request telemetry and is absent from both the exported and captured system instruction. Project instructions enter as environment memory wrapped in `<loaded_context><project_context>…</project_context></loaded_context>` for the first user message. The system instruction has a separate memory path. [Export](prompts/system.md) · [Captured system instruction](submission/session_system.md) · [Configuration, v0.64.0](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/config/config.ts#L2590-L2634) · [Environment context builder](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/utils/environmentContext.ts#L55-L75).

## Part III — Tool design

### Inventory

The list below is from the local `/tools` command after the session. Counts come from the generated timeline. Tools without a count were unused.

| Group | Tools |
|---|---|
| File | `read_file` (5), `write_file`, `replace` (4), `list_directory` |
| Search | `glob`, `grep_search` (1) |
| Shell | `run_shell_command` (4), `list_background_processes`, `read_background_output` |
| Web | `google_web_search`, `web_fetch` |
| Planning and narration | `enter_plan_mode`, `update_topic` (4) |
| Delegation | `activate_skill`, `invoke_agent` |
| Other | `ask_user` |

### `replace`

Object schema, with each field's purpose:

| Field | Type | Required | Purpose |
|---|---|---|---|
| `file_path` | string | Yes | Identifies the file to edit. |
| `instruction` | string | Yes | States the intended change in a semantic, self-contained way, including context for an assisting editor. |
| `old_string` | string | Yes | Provides the literal match, including enough surrounding text to identify the target. |
| `new_string` | string | Yes | Supplies the exact replacement, including whitespace. |
| `allow_multiple` | boolean | No | Explicitly permits replacing every matching occurrence. Default behavior expects one. |

The description says “provide exact literal code.” That counters the tendency to emit a placeholder like “unchanged code” as if the editor could expand it. The tool rejects ambiguous repeated matches by default to avoid modifying an unintended block. An exact-text match also survives unrelated line insertions above the target and can reject a stale or ambiguous edit before writing it. Replacing a whole file would require sending more text and risk changing unrelated material. At timeline line 31, matching the existing `add_item` block anchored a single-line quantity change and kept its neighboring validation intact. [Schema](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/definitions/model-family-sets/gemini-3.ts#L356-L394) · [Implementation](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/edit.ts#L460).

### `run_shell_command`

| Field | Type | Required | Purpose |
|---|---|---|---|
| `command` | string | Yes | Supplies the exact shell command to execute, through bash on macOS. |
| `description` | string | No | Explains the proposed command to the operator. |
| `dir_path` | string | No | Sets an existing workspace directory as the working directory. Omission uses the project root. |
| `is_background` | boolean | No | Allows a persistent process to continue after the tool returns. |
| `delay_ms` | integer | No | Gives a background process time to start and emit initial output. |
| `additional_permissions` | object | Conditional schema field, optional where available | When tool sandboxing is enabled, requests network access or additional filesystem read/write paths. These are represented as `network: boolean` and `fileSystem: {read?: string[], write?: string[]}`. |

The interactive POSIX description says “Do NOT use `&` to background commands.” The rule steers the model toward a tracked background process that the CLI can inspect and manage. The tool does not turn a nonzero subprocess exit into proof that tool invocation failed. It returns exit status and output for diagnosis, as the pytest and Git calls show in this experiment. [Schema and platform-specific descriptions](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/definitions/dynamic-declaration-helpers.ts#L36-L159) · [Implementation](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/shell.ts#L102).

### Per-model wording

For `replace`, both families require a precise match by default. The legacy description explicitly tells the model to read the file first, requires three context lines on either side, and spells out atomic edits and rechecking. The Gemini 3 family describes the review and token benefits of surgical edits and asks for significant context without a fixed line count. A plausible reason for different instructions is that a model prone to ambiguous or stale replacements may benefit from more concrete procedural cues, while a model that follows the compact schema can spend fewer tokens on guidance. The descriptions alone do not demonstrate a reliability difference. [Legacy definition](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/definitions/model-family-sets/default-legacy.ts#L349-L364) · [Gemini 3 definition](https://github.com/google-gemini/gemini-cli/blob/v0.64.0/packages/core/src/tools/definitions/model-family-sets/gemini-3.ts#L356-L394).

## Part IV — Behavioral analysis

### Loop and stopping condition

[OBSERVED] The single prompt launched this response and tool sequence. The numbers identify successful responses in timeline lines 2–54. A transient API retry occurred before #1 and two more occurred between #2 and #3.

```text
#1 topic + read TASK → #2 topic + pytest + read cart/pricing
→ #3 read catalog/pricing tests → #4 search final_total → #5 topic
→ #6 edit cart → #7 edit pricing → #8 pytest
→ #9 edit cart tests → #10 edit pricing tests → #11 pytest
→ #12 git status/diff → #13 completion topic → #14 final answer
```

[OBSERVED] Gemini marked the task complete at timeline line 52 and returned the final answer after response #14. The operator ran independent tests and exited the CLI after Gemini stopped requesting tools.

### Context growth and caching

[OBSERVED] The following table uses every successful response in [session_calls.csv](submission/session_calls.csv). Inputs grew from 11,511 to 28,565 tokens.

| Call | Input tokens | Cached tokens | Thoughts |
|---:|---:|---:|---:|
| 1 | 11511 | 0 | 184 |
| 2 | 12051 | 8112 | 403 |
| 3 | 14475 | 0 | 28 |
| 4 | 14932 | 12143 | 4638 |
| 5 | 19616 | 14199 | 1051 |
| 6 | 20768 | 18257 | 209 |
| 7 | 21389 | 18254 | 542 |
| 8 | 22651 | 20284 | 38 |
| 9 | 23530 | 20283 | 1259 |
| 10 | 26221 | 22325 | 449 |
| 11 | 27568 | 24356 | 22 |
| 12 | 27690 | 24349 | 95 |
| 13 | 27903 | 24342 | 277 |
| 14 | 28565 | 26367 | 17 |

[INFERRED] History accumulates tool definitions, file reads, command output and edits. In particular, the response after the `final_total` search grew from 14,932 to 19,616 input tokens, consistent with a search result adding context (calls #4–5, lines 24–27). The trace does not isolate how many tokens came from each item.

[OBSERVED] Calls #1 and #3 report zero cached tokens, while #14 reports 26,367. The CLI exit summary reported 233,271 cached input tokens in aggregate.

[INFERRED] Cache reads indicate reuse of input prefixes. Reusing a prefix can lower input charges and reduce repeat processing, although this trace alone cannot determine the time or cost saved for any particular call.

### Planning

[OBSERVED] The first response read the task and called `update_topic`. The named topics moved through research, implementation and completion (lines 7, 11, 28 and 52). There was also visible plain-text narration, but zero observed `write_todos` or `enter_plan_mode` calls. The system prompt advises updating topics when the subgoal changes and after a strategic detour.

[OBSERVED] The stated research phase was to run the existing tests and inspect the code. Gemini followed it with pytest, file reads, and a search for callers of `final_total` (timeline lines 11–25). Its implementation update then named both the bug fixes and the shipping rule (line 28). Gemini edited the cart and pricing code in separate calls (lines 31 and 34), but combined the discount-order fix and shipping in the same pricing edit. The first post-edit test run therefore checked both changes together and surfaced three pre-shipping expectations (line 37). Gemini updated those expectations, added shipping tests, and reran pytest successfully (lines 40–46). It then attempted a Git inspection before reporting completion (lines 49–54).

[INFERRED] The broad research–implementation–verification sequence matched the plan. The departure was in the implementation order from TASK.md: there was no passing checkpoint that isolated the original bug fixes before adding shipping. That makes the separate code diff and the final targeted tests important evidence for the two requirements.

### Error recovery

[OBSERVED] The first failure was an HTTP 503. The API said “This model is currently experiencing high demand” (line 4). The CLI retried the same model (line 5) and got response #1 (line 6). It also retried the two 503s at lines 16 and 18 before response #3. No operator prompt was added.

[OBSERVED] The first pytest command reproduced the two starter failures, including item accumulation and a fixed discount applied in the wrong order. Gemini inspected more files, searched for callers of `final_total`, then fixed cart accumulation and pricing (lines 12–34 and the session diff). After introducing shipping, a second run returned three stale totals, including `assert 2759 == 2160`. The agent updated the three expectations and added new coverage, then pytest passed (lines 37–46). The later `git status && git diff` command errored on the Xcode developer path (line 49 and terminal output). The agent finished without rerunning Git.

[INFERRED] The transient API recovery was appropriate because it preserved the selected model and experiment prompt. The test recovery was supported by the exact 599-cent difference and new targeted cases. The failed Git inspection limited Gemini's own final diff review, so the operator used the installed Xcode Git directly to inspect and preserve the diff.

### Test edits

[OBSERVED] In `5f470eb`, the only changed existing test assertions were the following three in `test_cart.py` (timeline line 40). Each changed by exactly 599 cents. `test_pricing.py` only extended the import and added tests, leaving prior assertions intact (line 43).

```diff
-    assert cart.total() == 2160  # 2000 + 8% tax
+    assert cart.total() == 2759  # (2000 + 8% tax) + 599 shipping
-    assert cart.total() == 2333  # (2400 - 10%) + 8% tax
+    assert cart.total() == 2932  # ((2400 - 10%) + 8% tax) + 599 shipping
-    assert cart.total() == 3240  # (4000 - 1000) + 8% tax
+    assert cart.total() == 3839  # ((4000 - 1000) + 8% tax) + 599 shipping
```

[OBSERVED] The new tests include empty cart, below threshold, exactly 5,000 cents, above threshold, and discount dropping the amount below threshold. The final suite passed 22 tests. [INFERRED] The three expectation changes follow the exception in `TASK.md`. They preserve the original discounts and tax outcomes and add untaxed shipping. The import is necessary to test the new pricing function.

### Models and reasoning tokens

[OBSERVED] All 17 attempts used `gemini-3.5-flash-lite`. The largest reported thought counts were call #4 (4,638), #9 (1,259), and #5 (1,051). Call #4 followed inspection of catalog and pricing tests and issued the search for `final_total`. Call #9 followed the second pytest run and proposed the cart-test update. Call #5 followed results of the caller search and announced the implementation phase (timeline lines 20–28, 37–40).

[INFERRED] These timings suggest #4 was investigating the reach of pricing changes, #9 was sorting out stale assertions and new tests, and #5 was choosing an implementation strategy. The token counts do not reveal hidden reasoning. Splitting routing and implementation lets a faster, cheaper model classify prompts while a larger model handles harder edits. Using a larger model for the entire session could raise cost and latency and might improve reasoning about edge cases. This one-model run provides no comparative measurement.
