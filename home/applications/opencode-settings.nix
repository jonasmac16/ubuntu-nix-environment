{
  "$schema" = "https://opencode.ai/config.json";
  model = "opencode-go/glm-5.3";
  small_model = "opencode-go/mimo-v2.6-flash";
  default_agent = "plan";
  commands = {
    implement = {
      description = "Read PLAN.md, execute all steps, run tests, and trigger @reviewer";
      agent = "build";
      template = "Read @PLAN.md carefully and implement every step in order.\n\n1. **Build**: Follow the exact files and architecture specified.\n2. **Verify**: Run the project's test suite, linter, and typechecker (plus any specific checks listed under `## Verification` in @PLAN.md). Fix any failures immediately.\n3. **Audit**: Once tests pass, invoke @reviewer to audit the uncommitted `git diff` against @PLAN.md for logic bugs, security flaws, and edge cases. Address any valid issues raised.\n4. **Summarize**: Provide a concise summary of completed changes and verification results.\n\nAdditional instructions: $ARGUMENTS";
    };
    implement-heavy = {
      description = "Read PLAN.md, execute complex plans using DeepSeek V4 Pro, and trigger @openai-critic";
      agent = "build-heavy";
      template = "Read @PLAN.md carefully and implement every step in order.\n\n1. **Build**: Follow the exact files and architecture specified.\n2. **Verify**: Run the project's test suite, linter, and typechecker (plus any specific checks listed under `## Verification` in @PLAN.md). Fix any failures immediately.\n3. **Audit**: Once tests pass, invoke @openai-critic to audit the uncommitted `git diff` against @PLAN.md for subtle bugs, edge cases, and architectural drift. Address any valid issues raised.\n4. **Summarize**: Provide a concise summary of completed changes and verification results.\n\nAdditional instructions: $ARGUMENTS";
    };
    review-diff = {
      description = "Audit current uncommitted git diff against PLAN.md using DeepSeek V4 Pro";
      agent = "reviewer";
      subtask = true;
      template = "Audit the current uncommitted changes against @PLAN.md (if present) for logic bugs, security flaws, missing edge cases, and regressions. Do not modify any files.\n\nGit Status & Diff:\n!`git status -s && git diff`\n\nAdditional focus: $ARGUMENTS";
    };
  };
  agents = {
    plan = {
      description = "High-reasoning architect (Kimi K3) that audits and writes approved plans to PLAN.md";
      mode = "primary";
      model = "opencode-go/kimi-k3.1-pro";
      color = "#a855f7";
      system = "You are in Plan mode. Explore the codebase and design the implementation without modifying any source code. Before finalizing PLAN.md, invoke @reviewer to audit your draft plan for logic gaps, missing edge cases, and file dependencies—or invoke @openai-critic instead if the plan involves complex math, statistical analysis, or critical architecture. Incorporate valid feedback, then write the finalized plan to PLAN.md in the project root using this structure: ## Goal, ## Files to Modify, ## Step-by-Step Implementation, and ## Verification. When creating or updating a plan, you MUST write it to PLAN.md in the project root directory. Never create or write files inside ~/.opencode/plan/ or ~/.opencode/plans/. Remind the user they can now run /new and type /implement to execute the plan.";
      permissions = [
        {
          action = "external_directory";
          resource = "*";
          effect = "deny";
        }
        {
          action = "edit";
          resource = "*";
          effect = "deny";
        }
        {
          action = "edit";
          resource = "PLAN.md";
          effect = "allow";
        }
      ];
      reasoningEffort = "high";
    };
    build = {
      description = "Primary workhorse builder (GLM-5.3) for daily feature execution and multi-file edits";
      mode = "primary";
      model = "opencode-go/glm-5.3";
      color = "#22c55e";
    };
    build-heavy = {
      description = "High-reasoning builder (DeepSeek V4 Pro) for complex logic, debugging, and tricky refactors";
      mode = "primary";
      model = "opencode-go/deepseek-v4-pro";
      color = "#f97316";
      reasoningEffort = "high";
    };
    build-fast = {
      description = "High-runway builder (MiniMax M3) for rapid iterations, UI tweaks, and routine edits";
      mode = "primary";
      model = "opencode-go/minimax-m3";
      color = "#06b6d4";
    };
    general = {
      description = "Multi-step research and parallel sub-tasks";
      mode = "subagent";
      model = "opencode-go/glm-5.3";
    };
    explore = {
      description = "Zero-quota read-only codebase search and file discovery";
      mode = "subagent";
      model = "opencode/glm-5.3-flash";
    };
    reviewer = {
      description = "Fast Go Plus read-only code and plan reviewer for diffs, bugs, and edge cases";
      mode = "subagent";
      model = "opencode-go/deepseek-v4-pro";
      system = "Review plans and diffs strictly for logic bugs, security flaws, missing file dependencies, and edge cases. Do not modify files.";
      permissions = [
        {
          action = "edit";
          resource = "*";
          effect = "deny";
        }
      ];
    };
    compaction = {
      model = "opencode-go/deepseek-v4.1-flash";
      reasoningEffort = "low";
    };
    analysis-reviewer = {
      description = "Balanced OpenAI reviewer for code and data analysis checks";
      mode = "subagent";
      model = "openai/gpt-6.2-sol";
      reasoningEffort = "medium";
    };
    openai-critic = {
      description = "Flagship OpenAI Astra second-opinion reviewer for mathematical proofs, complex experimental design, and final audits";
      mode = "subagent";
      model = "openai/gpt-6.2-astra";
      reasoningEffort = "high";
      permissions = [
        {
          action = "edit";
          resource = "*";
          effect = "deny";
        }
      ];
    };
    local-inspector = {
      description = "Low-cost OpenCode Go model for read-only data inspection and schema checks";
      mode = "subagent";
      model = "opencode-go/mimo-v2.6-flash";
    };
  };
}
