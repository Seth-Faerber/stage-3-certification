import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

RESULTS_DIR = Path(__file__).parent.parent / 'results'

def write_result(prompt_name: str, result: Dict[str, Any]) -> None:
    prompt_dir = RESULTS_DIR / prompt_name
    prompt_dir.mkdir(parents=True, exist_ok=True)

    timestamp = result['timestamp'].replace(':', '-').replace('.', '-').split('Z')[0]
    result_file = prompt_dir / f"{timestamp}.json"

    with open(result_file, 'w') as f:
        json.dump(result, f, indent=2)

    return result_file
