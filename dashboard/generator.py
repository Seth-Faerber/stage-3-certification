import json
import shutil
from pathlib import Path
from jinja2 import Template
from storage.history_reader import read_all_results, get_all_prompts

RESULTS_DIR = Path(__file__).parent.parent / 'results'
TEMPLATES_DIR = Path(__file__).parent / 'templates'
STATIC_DIR = Path(__file__).parent / 'static'

def generate_dashboard():
    prompts = get_all_prompts()

    _copy_static_files()

    index_html = generate_index_html(prompts)
    index_file = RESULTS_DIR / 'index.html'
    with open(index_file, 'w') as f:
        f.write(index_html)

    for prompt_name in prompts:
        timeline_html = generate_prompt_timeline_html(prompt_name)
        timeline_file = RESULTS_DIR / f"{prompt_name}_timeline.html"
        with open(timeline_file, 'w') as f:
            f.write(timeline_html)

def _copy_static_files():
    static_dest = RESULTS_DIR / 'static'
    static_dest.mkdir(exist_ok=True)

    if STATIC_DIR.exists():
        for file in STATIC_DIR.glob('*'):
            if file.is_file():
                shutil.copy(file, static_dest / file.name)

def generate_index_html(prompts: list) -> str:
    prompt_summaries = []
    for prompt_name in prompts:
        history = read_all_results(prompt_name)
        prompt_summaries.append({
            'name': prompt_name,
            'total_runs': history['total_runs'],
            'pass_rate': f"{history['pass_rate']:.1f}%",
            'passed': history['passed'],
            'failed': history['failed']
        })

    template_path = TEMPLATES_DIR / 'index.html'
    with open(template_path, 'r') as f:
        template_str = f.read()

    template = Template(template_str)
    return template.render(prompt_summaries=prompt_summaries)

def generate_prompt_timeline_html(prompt_name: str) -> str:
    history = read_all_results(prompt_name)

    reversed_results = list(reversed(history['results']))

    eval_data = {
        'prompt_name': prompt_name,
        'results': reversed_results,
        'changelog': history['changelog'],
        'pass_rate': f"{history['pass_rate']:.1f}%",
        'total_runs': history['total_runs'],
        'passed': history['passed'],
        'failed': history['failed']
    }

    template_path = TEMPLATES_DIR / 'prompt_timeline.html'
    with open(template_path, 'r') as f:
        template_str = f.read()

    template = Template(template_str)
    return template.render(
        prompt_name=prompt_name,
        eval_data_json=json.dumps(eval_data)
    )
