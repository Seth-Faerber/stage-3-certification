# Prompt Evaluation Pipeline

A CLI-based framework for systematically evaluating and measuring the quality of prompts/skills over time.

## Overview

This tool allows you to:
- Run evaluations against prompts using deterministic checks and model-based rubrics
- Track evaluation results over time
- Mark when prompts change and monitor their impact
- Generate an interactive HTML dashboard to visualize trends and pass rates

## Installation

Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Create an Evaluation Configuration

Create a YAML file in the `evals/` directory:

```yaml
# evals/my-skill.yml
prompt_reference: /.agents/skills/my-skill/SKILL.md
model_for_eval: claude-haiku-4-5-20251001
model_parameters:
  temperature: 0.7
  max_tokens: 2000

test_input:
  user_story: |
    As a [user type], I want to [action]
    so that [benefit].

deterministic_checks:
  - name: "Has required structure"
    type: "contains"
    values:
      - "Given"
      - "When"
      - "Then"
  - name: "No placeholders"
    type: "does_not_contain"
    values:
      - "TODO"
      - "[PLACEHOLDER]"

model_evaluation:
  enabled: true
  model: claude-sonnet-5
  rubric: |
    # Scoring Rubric
    
    **Completeness (1-5):**
    - Does it cover the happy path?
    - Does it cover edge cases?
    
    **Clarity (1-5):**
    - Is the language clear?
    - Can a developer implement this?
    
    Scoring: 4-5 = PASS, 1-3 = FAIL
    
    Return JSON: {"score": <N>, "reasoning": "..."}
```

### 2. Run Evaluations

Run evaluations for your prompt:
```bash
# Run 20 evaluations (default)
python prompt_eval.py run evals/my-skill.yml

# Run a custom number of evaluations
python prompt_eval.py run evals/my-skill.yml --runs 50
```

Results are saved in `results/{skill-name}/{timestamp}.json`

### 3. Mark Prompt Changes

After modifying a prompt, record the change:
```bash
python prompt_eval.py mark-change evals/my-skill.yml "Improved Given/When/Then example"
```

### 4. Generate Dashboard

Generate the interactive HTML dashboard:
```bash
python prompt_eval.py dashboard
```

Open `results/index.html` in your browser to explore:
- Dashboard overview of all skills
- Individual prompt timelines
- Detailed evaluation results
- Pass rate trends with shift+click selection

## Viewing Iteration Results

All evaluation iterations are saved in the `results/` directory:

**Location:** `results/{skill-name}/`
- Each evaluation run is saved as a timestamped JSON file (e.g., `2026-08-28T12-43-26-885853.json`)
- Files are organized by skill/prompt name with ISO timestamps

**Quick Access:**
- `results/index.html` — Start here for the dashboard overview
- `results/{skill-name}_timeline.html` — Interactive timeline for a specific skill showing all iterations
- Individual JSON files — Raw evaluation data for each run

**Reading Results:**
- Open the timeline HTML to see a chronological view of all iterations with pass/fail indicators
- Click any row to expand and see full test input, generated output, and evaluation scores
- Use shift+click to select ranges and compare pass rates before/after prompt changes
- Check the JSON files directly for programmatic access to all evaluation data

## YAML Configuration Guide

### prompt_reference
Path to the prompt/skill file. Can be absolute (starting with `/`, relative to repo root) or relative to the `evals/` directory:
```yaml
prompt_reference: /prompts/generate-ac.md      # Absolute path from repo root
# or
prompt_reference: ../prompts/generate-ac.md    # Relative to evals/ directory
```
The `_prompt_name` field in results is automatically derived from this filename (without extension).

### model_for_eval
The Claude model to use for generating outputs:
```yaml
model_for_eval: claude-haiku-4-5-20251001  # or claude-opus-5, etc.
```

### model_parameters
Generation parameters:
```yaml
model_parameters:
  temperature: 0.7      # 0-1, lower = more deterministic
  max_tokens: 2000      # Maximum output length
```

### test_input
A single test input that will be run multiple times for consistency measurement:
```yaml
test_input:
  user_story: |
    As a player, I want to trigger random outcomes
    so that the narrative feels unpredictable.
```

### deterministic_checks
String-based checks on the generated output:
```yaml
deterministic_checks:
  - name: "Check name"
    type: "contains"  # or "does_not_contain"
    values:
      - "expected string"
      - "another expected string"
```

Check Types:
- `contains`: All values must be found in output (case-insensitive)
- `does_not_contain`: None of the values should be in output (case-insensitive)

All checks must pass for deterministic_pass = true

### model_evaluation (optional)
Claude-based evaluation using a rubric:
```yaml
model_evaluation:
  enabled: true
  model: claude-sonnet-5  # Grading model (can differ from model_for_eval)
  rubric: |
    # Scoring Rubric
    
    Rate these dimensions 1-5:
    - Completeness
    - Clarity
    - Measurability
    
    Scoring: 4-5 = PASS, 1-3 = FAIL
    
    Return JSON: {"score": <integer>, "reasoning": "<string>"}
```

The model evaluation result is only included if parsing succeeds. Scores 4-5 are considered PASS.

#### Model Selection Guidance

Choose a grading model based on your evaluation complexity and cost constraints:

- **claude-haiku-4-5-20251001**: Fast and cost-effective for simple evaluations. Good for quick iteration and high-volume testing.
- **claude-sonnet-5** (recommended default): Balanced performance and cost. Handles moderately complex rubrics reliably.
- **claude-opus-5**: Most capable model. Use for complex, nuanced evaluations that require deep reasoning.

#### Model Evaluation Parameters

The grading model is called with these fixed parameters:
- `max_tokens: 1500` — Increased from 500 to allow more detailed reasoning
- The `reasoning` field in responses must be less than 400 tokens

If the model's response cannot be parsed as valid JSON (matching `{"score": <integer>, "reasoning": "<string>"}`), the evaluation defaults to `score: 3` with an error message in the reasoning field (logged to stderr for debugging).

## Results Format

Each evaluation run generates a JSON file with:
```json
{
  "timestamp": "2026-08-24T12:09:15.179149Z",
  "iteration": 1,
  "prompt_name": "generate-ac",
  "test_input": "...",
  "generated_output": "...",
  "deterministic_checks": {
    "Check name": {
      "type": "contains",
      "checks": [
        {"value": "string", "passed": true/false}
      ],
      "overall_pass": true/false
    }
  },
  "deterministic_pass": true/false,
  "model_evaluation": {
    "enabled": true,
    "model": "claude-sonnet-5",
    "score": 4,
    "reasoning": "...",
    "pass": true/false
  },
  "overall_pass": true/false,
  "timing_ms": 10370
}
```

## Error Handling & Debugging

### Model Evaluation Failures

If the grading model returns invalid JSON or the response times out, the evaluation gracefully falls back to:
- `score: 3` (neutral score)
- `reasoning: "<error message>"` 
- `pass: false`

This prevents evaluation runs from failing completely when the model has issues.

**Debug Model Evaluation Issues:**
- Check stderr output for detailed error messages from failed evaluations
- Look at the `reasoning` field in results — if it contains an error message, this indicates a parsing failure
- Verify your rubric returns JSON in the format: `{"score": <integer>, "reasoning": "<string>"}`
- Ensure reasoning stays under 400 tokens to respect the token limit

### Common Issues

**"score" not an integer**
- Rubric must return an integer score (1, 2, 3, 4, or 5)
- Don't return floats or strings

**"reasoning" is too long**
- Trim verbose reasoning to under 400 tokens
- Rubric may need to summarize key points instead of full analysis

**JSON parsing fails**
- Check for trailing commas, unescaped quotes, or other JSON syntax errors
- Add a test case: run a single evaluation and check stderr for the full response

## Dashboard Features

### Main Index
- Overview of all evaluated skills
- Total runs, pass/fail counts
- Overall pass rate per skill

### Prompt Timeline
- Chronological view of all evaluation runs (newest at top)
- Pass/fail indicator for each run
- Execution time
- Change markers (stars) showing when the prompt was modified
- Click rows to expand and see:
  - Full test input
  - Generated output
  - Deterministic check results
  - Model evaluation score and reasoning

### Selection & Pass Rate Calculation
1. Click on a timeline row to select it
2. Hold Shift and click another row to select a range (inclusive)
3. The selection result shows: `Selected: N runs | Passed: M | Pass Rate: X.X%`
4. Use this to compare pass rates before and after prompt changes

**Change Markers:** Stars (★) indicate where a prompt was modified using `mark-change`. The system associates changes with nearby evaluation runs to help visualize impact. Compare the pass rate of runs before a star with runs after it to measure the effect of that change.

## Workflow Example

```bash
# 1. Create eval config and run initial tests
python prompt_eval.py run evals/generate-ac.yml --runs 20
# Result: 15 passed (75%)

# 2. Analyze dashboard
python prompt_eval.py dashboard
# Open results/index.html and see the timeline

# 3. Improve the prompt
# (Edit /.agents/skills/generate-ac/SKILL.md)

# 4. Mark the change
python prompt_eval.py mark-change evals/generate-ac.yml "Improved Given/When/Then examples"

# 5. Run more evaluations
python prompt_eval.py run evals/generate-ac.yml --runs 20
# Result: 18 passed (90%)

# 6. Regenerate dashboard and compare
python prompt_eval.py dashboard
# Select the old 20 runs: 75%
# Select the new 20 runs: 90%
# Success! The change improved quality.
```

## Tips

- **Rubric Design**: Write rubrics that are specific and measurable. Include examples of what score means what.
- **Test Input**: Keep test inputs realistic but concise. Longer inputs may increase costs but provide more comprehensive testing.
- **Run Count**: 20 runs usually gives reliable pass rate estimates. Use more for critical decisions.
- **Iterative Improvement**: Use the dashboard to track improvements. Compare pass rates before and after changes.
- **Multiple Skills**: Run evals on all skills to get a holistic view of prompt quality across your codebase.

## Environment

Ensure `ANTHROPIC_API_KEY` is set in `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Files & Structure

```
prompt-evaluation-app/
├── prompt_eval.py              # CLI entry point
├── requirements.txt            # Dependencies
├── evals/                       # Evaluation configs (YAML)
├── results/                     # Results & dashboard (generated)
├── config/
│   └── yaml_loader.py           # YAML parsing & validation
├── evaluators/
│   ├── deterministic.py         # String matching checks
│   └── model_grader.py          # Claude-based grading
├── storage/
│   ├── results_writer.py        # Save evaluation results
│   ├── history_reader.py        # Load cumulative history
│   └── changelog_manager.py     # Track prompt changes
└── dashboard/
    ├── generator.py             # HTML generation
    ├── templates/
    │   ├── index.html           # Main dashboard
    │   └── prompt_timeline.html  # Prompt timeline view
    └── static/
        └── dashboard.js         # Interactive features
```

## Troubleshooting

**"Prompt file not found"**
- Ensure the `prompt_reference` path is correct relative to repo root
- Use absolute paths starting with `/`

**"ANTHROPIC_API_KEY environment variable not set"**
- Create `.env` file in repo root with your API key
- Or export the variable: `export ANTHROPIC_API_KEY=sk-ant-...`

**"Invalid YAML"**
- Check YAML syntax with a linter
- Ensure all required fields are present
- Check indentation (YAML is whitespace-sensitive)

**"No results displayed in dashboard"**
- Run at least one evaluation first
- Run `python prompt_eval.py dashboard` to regenerate HTML
- Check `results/` directory for JSON files
