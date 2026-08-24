#!/usr/bin/env python3
import sys
import argparse
from pathlib import Path
import os
from datetime import datetime
from anthropic import Anthropic
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))

load_dotenv(Path(__file__).parent / '.env')

from config.yaml_loader import load_eval_config
from evaluators.deterministic import run_deterministic_checks
from evaluators.model_grader import run_model_evaluation
from storage.results_writer import write_result
from storage.changelog_manager import add_change_log_entry
from storage.history_reader import read_all_results
from dashboard.generator import generate_dashboard

def run_eval(eval_file: str, num_runs: int = 20):
    config = load_eval_config(eval_file)
    prompt_name = config['_prompt_name']

    prompt_ref = config['prompt_reference']
    with open(prompt_ref, 'r') as f:
        prompt = f.read()

    test_input = config['test_input']
    model = config['model_for_eval']
    model_params = config['model_parameters']

    client = Anthropic()
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable not set")

    passed_count = 0
    failed_count = 0

    print(f"Running {num_runs} evals for '{prompt_name}'...")

    for i in range(1, num_runs + 1):
        start_time = datetime.now()
        test_input_str = _format_test_input(test_input)

        messages = [
            {
                "role": "user",
                "content": test_input_str
            }
        ]

        response = client.messages.create(
            model=model,
            max_tokens=model_params.get('max_tokens', 2000),
            temperature=model_params.get('temperature', 0.7),
            system=prompt,
            messages=messages
        )

        generated_output = _extract_text_from_response(response)

        det_results = run_deterministic_checks(
            generated_output,
            config['deterministic_checks']
        )
        det_pass = all(check['overall_pass'] for check in det_results.values())

        model_eval = None
        model_pass = None
        if config.get('model_evaluation', {}).get('enabled'):
            model_eval = run_model_evaluation(
                generated_output,
                config['model_evaluation'],
                client
            )
            model_pass = model_eval['pass']

        overall_pass = det_pass and (model_pass if model_pass is not None else True)

        if overall_pass:
            passed_count += 1
        else:
            failed_count += 1

        end_time = datetime.now()
        timing_ms = int((end_time - start_time).total_seconds() * 1000)

        result = {
            'timestamp': start_time.isoformat() + 'Z',
            'iteration': i,
            'prompt_name': prompt_name,
            'test_input': test_input_str,
            'generated_output': generated_output,
            'deterministic_checks': det_results,
            'deterministic_pass': det_pass,
            'model_evaluation': model_eval,
            'overall_pass': overall_pass,
            'timing_ms': timing_ms
        }

        write_result(prompt_name, result)

        status = 'PASS' if overall_pass else 'FAIL'
        print(f"  Run {i}/{num_runs}: {status}")

    pass_rate = (passed_count / num_runs) * 100 if num_runs > 0 else 0
    print(f"\nCompleted {num_runs} runs: {passed_count} passed, {failed_count} failed ({pass_rate:.1f}%)")

def mark_change(eval_file: str, description: str):
    config = load_eval_config(eval_file)
    prompt_name = config['_prompt_name']

    add_change_log_entry(prompt_name, description)
    print(f"Marked change for '{prompt_name}': {description}")

def generate_all_dashboards():
    generate_dashboard()
    print("Dashboard generated at prompt-evaluation-app/results/index.html")

def _extract_text_from_response(response) -> str:
    for block in response.content:
        if hasattr(block, 'text'):
            return block.text
    return ''

def _format_test_input(test_input: dict) -> str:
    if isinstance(test_input, dict):
        lines = []
        for key, value in test_input.items():
            if isinstance(value, str) and '\n' in value:
                lines.append(value.strip())
            else:
                lines.append(f"{key}: {value}")
        return '\n'.join(lines)
    return str(test_input)

def main():
    parser = argparse.ArgumentParser(
        description='Prompt Evaluation Pipeline',
        prog='python prompt_eval.py'
    )
    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    run_parser = subparsers.add_parser('run', help='Run evaluation for a prompt')
    run_parser.add_argument('eval_file', help='Path to eval YAML file')
    run_parser.add_argument('--runs', type=int, default=20, help='Number of evaluation runs (default: 20)')

    mark_parser = subparsers.add_parser('mark-change', help='Mark a prompt change')
    mark_parser.add_argument('eval_file', help='Path to eval YAML file')
    mark_parser.add_argument('description', help='Description of the change')

    subparsers.add_parser('dashboard', help='Generate dashboard HTML')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        if args.command == 'run':
            run_eval(args.eval_file, args.runs)
        elif args.command == 'mark-change':
            mark_change(args.eval_file, args.description)
        elif args.command == 'dashboard':
            generate_all_dashboards()
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
