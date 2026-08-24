import json
from pathlib import Path
from typing import List, Dict, Any
from storage.changelog_manager import load_changelog

RESULTS_DIR = Path(__file__).parent.parent / 'results'

def read_all_results(prompt_name: str) -> Dict[str, Any]:
    prompt_dir = RESULTS_DIR / prompt_name

    if not prompt_dir.exists():
        return {
            'prompt_name': prompt_name,
            'results': [],
            'changelog': [],
            'pass_rate': 0
        }

    results = []
    for json_file in sorted(prompt_dir.glob('*.json')):
        if json_file.name == 'changelog.json':
            continue
        with open(json_file, 'r') as f:
            result = json.load(f)
            results.append(result)

    results.sort(key=lambda x: x['timestamp'])

    changelog = load_changelog(prompt_name)

    passed_count = sum(1 for r in results if r.get('overall_pass', False))
    pass_rate = (passed_count / len(results) * 100) if results else 0

    annotated_results = _annotate_with_changes(results, changelog)

    return {
        'prompt_name': prompt_name,
        'results': annotated_results,
        'changelog': changelog,
        'pass_rate': pass_rate,
        'total_runs': len(results),
        'passed': passed_count,
        'failed': len(results) - passed_count
    }

def _annotate_with_changes(results: List[Dict], changelog: List[Dict]) -> List[Dict]:
    changelog_by_timestamp = {c['timestamp']: c for c in changelog}

    annotated = []
    for result in results:
        result_copy = result.copy()
        result_copy['change_marker'] = None

        for change_ts, change in changelog_by_timestamp.items():
            if change_ts <= result['timestamp']:
                if result_copy['change_marker'] is None or change_ts > result_copy['change_marker']['timestamp']:
                    result_copy['change_marker'] = change

        annotated.append(result_copy)

    return annotated

def get_all_prompts() -> List[str]:
    if not RESULTS_DIR.exists():
        return []

    prompts = []
    for item in RESULTS_DIR.iterdir():
        if item.is_dir():
            prompts.append(item.name)

    return sorted(prompts)
