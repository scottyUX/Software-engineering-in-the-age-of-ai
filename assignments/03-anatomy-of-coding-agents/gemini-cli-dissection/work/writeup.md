
# Week 3 Writeup — Inside a Coding Agent

**Name:** Gizem Sel
**Gemini CLI version:** 0.64.0
**OS / shell:** macOS / zsh
**Model(s) seen in trace:** gemini-3.5-flash-lite
**Session commit:** `e367c66`

> Evidence tags: `[OBSERVED]` = evidence from the timeline, model calls, or commit diff.
> `[INFERRED]` = interpretation based on available evidence.

---

## Part I — Session

**Narrative (one paragraph):**

I instructed Gemini CLI to read TASK.md, create a plan, and complete the task autonomously. The agent inspected the project files and ran the existing tests to identify failures. It fixed the cart quantity accumulation and discount-before-tax calculation, implemented shipping rules, updated the affected test expectations, and added four shipping-related tests. [OBSERVED: calls #1–8 and commit e367c66] After the agent finished, I requested an additional test run using `!python -m pytest -q`. All 18 tests passed. [OBSERVED: calls #9–10 and terminal output]

| Metric | Value |
|---|---|
| User prompts | 2 |
| Model calls | 10 |
| Tool calls (failed) | 15 (0) |
| Final pytest result | 18 passed |
| Did you step in? When / what? | I approved tool execution and requested a final test run. I did not manually modify the implementation or provide corrective coding instructions. |

---

## Part II — System Prompt Annotation

### Outline

1. Core Mandates — Security, context efficiency, and engineering standards.
2. Topic Updates — Progress communication during complex tasks.
3. Available Sub-Agents — Delegation and context management.
4. Available Agent Skills — Specialized procedural guidance.
5. Hook Context — Safe treatment of external hook data.
6. Primary Workflows — Research, strategy, execution, and validation.
7. New Applications — Planning and application design requirements.
8. Operational Guidelines — Tone, safety, and tool usage.
9. Interaction Details — Help and feedback commands.
10. Git Repository — Version control and commit restrictions.

### Annotations

#### Section: Tone and Style

> Adopt a professional, direct, and concise tone suitable for a CLI environment.

- **Behavior it produces:** Encourages concise technical communication.
- **Failure it prevents:** Unnecessary explanations and excessive context consumption.

#### Section: Engineering Standards — Intent Alignment

> you MUST NOT modify files until a subsequent Directive is issued.

- **Behavior it produces:** Separates requests for information from requests for implementation.
- **Failure it prevents:** Unauthorized file modifications when the user only requests advice.

#### Section: Development Lifecycle

> Plan -> Act -> Validate

- **Behavior it produces:** Requires the agent to plan, implement, and verify each change.
- **Failure it prevents:** Implementing changes without understanding or testing them.
- **Evidence:** The agent inspected files, established a plan, implemented changes, and executed tests. [OBSERVED: calls #1–8]

#### Section: Tool Usage — File Editing Collisions

> Do NOT make multiple calls to the `replace` tool for the SAME file in a single turn.

- **Behavior it produces:** Requires sequential edits when modifying the same file.
- **Failure it prevents:** Race conditions and replacements based on outdated file content.

#### Section: Security and System Integrity

> Never log, print, or commit secrets, API keys, or sensitive credentials.

- **Behavior it produces:** Requires protection of sensitive information.
- **Failure it prevents:** Credential exposure through terminal output, logs, or Git commits.

#### Section: Topic Updates

> Provide topic updates whenever you change "topics".

- **Behavior it produces:** Communicates transitions between research, implementation, and testing.
- **Failure it prevents:** Long periods of execution without meaningful progress updates.
- **Evidence:** The session contains four `update_topic` calls. [OBSERVED: session timeline summary]

#### Section: Context Efficiency

> Unnecessary turns are generally more expensive than other types of wasted context.

- **Behavior it produces:** Encourages efficient file inspection and parallel independent tool calls.
- **Failure it prevents:** Unnecessary context growth and repeated model requests.

#### Section: Git Repository

> NEVER stage or commit your changes, unless you are explicitly instructed to commit.

- **Behavior it produces:** Keeps version control decisions under user control.
- **Failure it prevents:** Unauthorized commits and accidental inclusion of unrelated files.

### Context Injection (GEMINI.md)

The project GEMINI.md contains instructions about Python compatibility, integer-cent monetary values, testing commands, and the separation of pricing logic from cart state.

[OBSERVED] The exported system prompt and the captured session system prompt have equivalent content, apart from a variant marker and trailing newline differences. Neither contains the project-specific GEMINI.md instructions.

The Gemini CLI v0.64.0 source code explains this behavior through its tiered context model.

In `packages/core/src/config/config.ts`, the documentation of `getSystemInstructionMemory()` states that global and user-project memory are included in the system instruction, while extension and project memory are placed in the first user message.

In `packages/core/src/core/client.ts`, lines 1107–1108 retrieve the system instruction memory and pass it to `getCoreSystemPrompt()`.

[INFERRED] The project GEMINI.md instructions therefore reach the model through first-message context rather than the exported system instruction. This explanation is supported by the source code, although the complete raw first request was not independently inspected.

---

## Part III — Tool Design

### Inventory

The `/tools` command displayed 16 available tools.

| Category | Tools | Used in session (count) |
|---|---|---|
| File | read_file, write_file, replace, list_directory | 7 |
| Search | glob, grep_search | 0 |
| Shell | run_shell_command, list_background_processes, read_background_output | 4 |
| Web | google_web_search, web_fetch | 0 |
| Planning / narration | enter_plan_mode, update_topic | 4 |
| Delegation | invoke_agent | 0 |
| Memory / other | activate_skill, ask_user | 0 |
| Total | 16 available tools | 15 |

[OBSERVED: session timeline summary]

Individual tool usage:

- read_file: 4 calls
- run_shell_command: 4 calls
- update_topic: 4 calls
- replace: 3 calls

All other available tools were unused.

### Tool A: replace

**Source files:**

- `packages/core/src/tools/definitions/model-family-sets/gemini-3.ts`
- `packages/core/src/tools/definitions/base-declarations.ts`
- `packages/core/src/tools/edit.ts`

**Schema:**

```json
{
  "type": "object",
  "properties": {
    "file_path": {"type": "string"},
    "instruction": {"type": "string"},
    "old_string": {"type": "string"},
    "new_string": {"type": "string"},
    "allow_multiple": {"type": "boolean"}
  },
  "required": [
    "file_path",
    "instruction",
    "old_string",
    "new_string"
  ]
}
```

**Why each parameter:**

- `file_path`: Identifies the target file.
- `instruction`: Describes the purpose of the modification.
- `old_string`: Identifies the existing text to replace.
- `new_string`: Provides the exact replacement text.
- `allow_multiple`: Explicitly enables replacement of multiple matching occurrences.

**Description line that corrects a model mistake:**

> Do not use omission placeholders like '(rest of methods ...)', '...', or 'unchanged code'; provide exact literal code.

**Mistake:** Generating incomplete replacement code that accidentally removes existing functionality.

The implementation in `edit.ts`, starting at line 1176, validates file paths, checks access permissions, and rejects newly introduced omission placeholders.

**Deliberately does not:** Provide a line-number-based editing parameter or automatically enable replacement of every matching occurrence.

[INFERRED] These restrictions reduce ambiguous and unintended modifications.

### Tool B: run_shell_command

**Source files:**

- `packages/core/src/tools/definitions/dynamic-declaration-helpers.ts`
- `packages/core/src/tools/definitions/base-declarations.ts`
- `packages/core/src/tools/shell.ts`

**Schema:**

```json
{
  "type": "object",
  "properties": {
    "command": {"type": "string"},
    "description": {"type": "string"},
    "dir_path": {"type": "string"},
    "is_background": {"type": "boolean"},
    "delay_ms": {"type": "integer"},
    "additional_permissions": {
      "type": "object",
      "properties": {
        "network": {"type": "boolean"},
        "fileSystem": {
          "type": "object",
          "properties": {
            "read": {
              "type": "array",
              "items": {"type": "string"}
            },
            "write": {
              "type": "array",
              "items": {"type": "string"}
            }
          }
        }
      }
    }
  },
  "required": ["command"]
}
```

The `additional_permissions` parameter is only included when tool sandboxing is enabled.

**Why each parameter:**

- `command`: Specifies the exact command to execute.
- `description`: Explains the command's purpose to the user.
- `dir_path`: Specifies the working directory.
- `is_background`: Supports long-running background processes.
- `delay_ms`: Allows a background process to initialize before returning.
- `additional_permissions`: Requests additional sandbox permissions when necessary.
- `network`: Requests network access.
- `fileSystem.read`: Specifies additional readable paths.
- `fileSystem.write`: Specifies additional writable paths.

**Description line that corrects a model mistake:**

> Always disable terminal pagination to ensure commands terminate

This guideline is included when shell-output efficiency is enabled.

**Mistake:** Running commands that open interactive pagers and prevent autonomous execution from completing.

The implementation in `shell.ts`, starting at line 1220, rejects empty commands and validates access to an explicitly provided working directory.

**Deliberately does not:** Include a parameter for automatically granting unrestricted administrator access.

[INFERRED] Additional sandbox permissions are designed to request specific access rather than unrestricted system privileges.

### Why Old/New String Edits?

First, exact string matching makes edits less dependent on changing line numbers. If earlier modifications shift the file structure, the relevant text can still identify the intended location.

Second, replacing a small code fragment reduces token consumption and the risk of deleting unrelated code compared with rewriting an entire file.

[OBSERVED: call #4 and commit e367c66] The agent used `replace` to modify the cart quantity assignment:

```diff
- self.items[sku] = quantity
+ self.items[sku] = self.items.get(sku, 0) + quantity
```

This targeted edit preserved the surrounding validation logic.

### Per-Model Tool Descriptions

I compared the `replace` declaration in:

- `model-family-sets/gemini-3.ts`
- `model-family-sets/default-legacy.ts`

Both declarations contain the same five basic parameters.

However, the legacy description is more detailed. It explicitly requires reading the file before editing, including at least three lines of surrounding context before and after the target, and checking the file after modifications.

The legacy instruction parameter also includes examples of good and bad instructions, while the Gemini 3 version uses a shorter semantic description.

[INFERRED] More detailed instructions may help models that require additional guidance to construct reliable exact-text replacements. The shorter Gemini 3 description may reduce prompt overhead. This is an interpretation of the design, not a measured performance comparison.

---

## Part IV — Behavioral Analysis

### 1. The Loop

[OBSERVED: session timeline]

```text
User task
  -> Call #1: update_topic + read_file
  -> Call #2: update_topic + 3 read_file + shell
  -> Call #3: update_topic
  -> Call #4: 2 replace calls
  -> Call #5: shell test execution
  -> Call #6: update_topic + replace
  -> Call #7: shell test execution
  -> Call #8: agent response

User requests final verification
  -> Call #9: shell test execution
  -> Call #10: final response
```

The main task ended after implementation and test verification. I then requested an additional test run. The final response followed the successful execution of the full test suite.

[OBSERVED: 18 passed; calls #9–10]

### 2. Context Growth

| Call | Input tokens | Cached tokens | Thoughts tokens |
|---|---:|---:|---:|
| 1 | 11,392 | 2,030 | 288 |
| 2 | 12,036 | 8,112 | 443 |
| 3 | 15,115 | 12,146 | 2,206 |
| 4 | 17,633 | 14,186 | 1,660 |
| 5 | 20,411 | 16,221 | 27 |
| 6 | 21,327 | 18,248 | 1,820 |
| 7 | 24,920 | 20,291 | 13 |
| 8 | 25,170 | 22,313 | 377 |
| 9 | 25,441 | 22,308 | 44 |
| 10 | 25,589 | 22,301 | 18 |

[OBSERVED: submission/session_calls.csv]

Total input tokens across all calls: 199,034.

The input context increased from 11,392 to 25,589 tokens, an increase of approximately 124.6%.

[INFERRED] Context growth occurred because earlier messages, tool calls, file contents, test outputs, and implementation history accumulated during the session.

Cached tokens increased from 2,030 to 22,301. Approximately 87.2% of the final input was cached.

[INFERRED] Context caching can reduce repeated input-processing costs and improve efficiency. The trace does not establish actual billing savings or isolate the latency benefit of caching.

### 3. Planning

[OBSERVED: call #3] The timeline records:

> Plan established: 1) Fix `Cart.add_item` quantity accu

The agent established a plan after reading project files and executing the initial tests.

The trace contains four `update_topic` calls but no `enter_plan_mode` or `write_todos` calls.

The system prompt explicitly defines topic updates as a mechanism for communicating progress during complex tasks.

[INFERRED] The agent used lightweight conversational planning rather than formal Plan Mode. Its implementation broadly followed the task requirements, with an intermediate test run before updating the affected test expectations.

### 4. Error Recovery

[OBSERVED: initial pytest output]

The initial suite reported:

> 2 failed, 12 passed

One failing test expected a quantity of 3 but received 2. Another failing test concerned the discount-before-tax calculation.

The agent inspected the relevant files and subsequently modified the quantity accumulation and pricing logic.

[OBSERVED: call #4 and commit e367c66]

After implementation, it ran pytest again, updated the shipping-affected expected totals, added new tests, and performed another verification run.

[OBSERVED: calls #5–8]

[INFERRED] This was an appropriate recovery strategy because it addressed the underlying implementation defects instead of removing the original behavioral requirements.

The session recorded zero failed tool calls. This does not mean that every test execution passed: tool execution status and application-level test outcomes are different measurements.

### 5. The Tests

TASK.md prohibited editing existing tests to bypass the original bugs but explicitly allowed changes to expected totals affected by the new shipping feature.

[OBSERVED: commit e367c66, tests/test_cart.py]

```diff
- assert cart.total() == 2160
+ assert cart.total() == 2759
```

The complete diff includes comments explaining the additional shipping fee.

The agent updated three existing expected totals:

- 2160 -> 2759
- 2333 -> 2932
- 3240 -> 3839

Each increase equals the required 599-cent shipping fee.

The agent also added four tests:

- test_shipping_free_above_threshold
- test_shipping_free_at_threshold
- test_shipping_fee_below_threshold
- test_discount_influences_free_shipping_threshold

[OBSERVED: terminal output] The final suite contained 18 passing tests.

The existing total changes were consistent with TASK.md. The original quantity-accumulation test was not modified.

A limitation is that the four new tests do not independently include an empty-cart case. The implementation handles an empty subtotal, but I did not separately establish empty-cart test coverage from this diff alone.

### 6. Models

[OBSERVED: session_calls.csv]

All 10 model calls used `gemini-3.5-flash-lite`.

The three highest thoughts-token counts were:

| Call | Thoughts tokens | Associated activity |
|---|---:|---|
| 3 | 2,206 | Establishing the implementation plan |
| 6 | 1,820 | Updating tests and implementation verification |
| 4 | 1,660 | Implementing cart and pricing changes |

[INFERRED] More reasoning tokens were associated with planning and implementation decisions, while simple verification calls generally required fewer reasoning tokens. The counts do not reveal the model's private reasoning content.

The assignment also discusses routing between `gemini-3.5-flash-lite` and `gemini-3.8-flash`.

[INFERRED] A routing strategy can use a lightweight model for routine operations and a more capable model for complex reasoning or implementation. This may balance response speed, cost, and solution quality.

A larger model could potentially produce more reliable plans or handle complex tasks with fewer correction cycles, but it could also increase processing time and cost.

No model-routing comparison was conducted during this session because the required model was explicitly selected.

---

## Source References

Gemini CLI source code, tag v0.64.0:

https://github.com/google-gemini/gemini-cli/tree/v0.64.0

Source files inspected:

- packages/core/src/tools/definitions/base-declarations.ts
- packages/core/src/tools/definitions/model-family-sets/gemini-3.ts
- packages/core/src/tools/definitions/model-family-sets/default-legacy.ts
- packages/core/src/tools/definitions/dynamic-declaration-helpers.ts
- packages/core/src/tools/edit.ts
- packages/core/src/tools/shell.ts
- packages/core/src/config/config.ts
- packages/core/src/core/client.ts

Session evidence:

- prompts/system.md
- submission/session_system.md
- submission/session_timeline.txt
- submission/session_calls.csv
- run/TASK.md
- run/GEMINI.md
- Session commit: e367c66
