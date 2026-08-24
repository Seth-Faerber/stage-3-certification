import yaml
import os
from pathlib import Path
from typing import Dict, Any

def _find_repo_root(start_path: Path) -> Path:
    current = start_path if start_path.is_dir() else start_path.parent
    while current != current.parent:
        if (current / '.git').exists():
            return current
        current = current.parent
    return start_path.parent

REQUIRED_FIELDS = {
    'prompt_reference': str,
    'model_for_eval': str,
    'model_parameters': dict,
    'test_input': dict,
    'deterministic_checks': list,
}

def load_eval_config(yaml_path: str) -> Dict[str, Any]:
    yaml_path = Path(yaml_path).resolve()

    if not yaml_path.exists():
        raise FileNotFoundError(f"Eval file not found: {yaml_path}")

    with open(yaml_path, 'r') as f:
        config = yaml.safe_load(f)

    if not config:
        raise ValueError(f"Empty or invalid YAML in {yaml_path}")

    prompt_ref = config['prompt_reference']
    if prompt_ref.startswith('/'):
        repo_root = _find_repo_root(yaml_path)
        prompt_ref = str(repo_root) + prompt_ref

    config['prompt_reference'] = prompt_ref
    validate_config(config)

    config['prompt_reference'] = Path(config['prompt_reference']).resolve()
    config['_eval_file_path'] = yaml_path
    config['_prompt_name'] = yaml_path.stem

    return config

def validate_config(config: Dict[str, Any]) -> None:
    for field, field_type in REQUIRED_FIELDS.items():
        if field not in config:
            raise ValueError(f"Missing required field: {field}")
        if not isinstance(config[field], field_type):
            raise ValueError(f"Invalid type for {field}: expected {field_type.__name__}, got {type(config[field]).__name__}")

    prompt_ref = config['prompt_reference']
    if not os.path.exists(prompt_ref):
        raise FileNotFoundError(f"Prompt file not found: {prompt_ref}")

    for check in config['deterministic_checks']:
        if 'name' not in check or 'type' not in check or 'values' not in check:
            raise ValueError("Each deterministic check must have 'name', 'type', and 'values'")
        if check['type'] not in ('contains', 'does_not_contain'):
            raise ValueError(f"Invalid check type: {check['type']}")

    if 'model_evaluation' in config:
        model_eval = config['model_evaluation']
        if not isinstance(model_eval, dict):
            raise ValueError("model_evaluation must be a dict")
        if model_eval.get('enabled') and 'rubric' not in model_eval:
            raise ValueError("model_evaluation must include 'rubric' when enabled")

def read_prompt_file(prompt_path: Path) -> str:
    with open(prompt_path, 'r') as f:
        return f.read()
