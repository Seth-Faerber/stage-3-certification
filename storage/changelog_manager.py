import json
from pathlib import Path
from datetime import datetime

RESULTS_DIR = Path(__file__).parent.parent / 'results'

def add_change_log_entry(prompt_name: str, description: str) -> None:
    prompt_dir = RESULTS_DIR / prompt_name
    prompt_dir.mkdir(parents=True, exist_ok=True)

    changelog_file = prompt_dir / 'changelog.json'

    if changelog_file.exists():
        with open(changelog_file, 'r') as f:
            changelog = json.load(f)
    else:
        changelog = []

    entry = {
        'timestamp': datetime.now().isoformat() + 'Z',
        'description': description
    }

    changelog.append(entry)

    with open(changelog_file, 'w') as f:
        json.dump(changelog, f, indent=2)

def load_changelog(prompt_name: str) -> list:
    changelog_file = RESULTS_DIR / prompt_name / 'changelog.json'

    if not changelog_file.exists():
        return []

    with open(changelog_file, 'r') as f:
        return json.load(f)
