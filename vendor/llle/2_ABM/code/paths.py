"""Filesystem layout; all defaults are independent of the working directory."""
from pathlib import Path

ABM_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ABM_ROOT.parent
CODE_DIR = ABM_ROOT / 'code'
TEST_DIR = ABM_ROOT / 'tests'
CONFIG_PATH = ABM_ROOT / 'configs' / 'Task2_ABM配置示例.json'
TASK3_DIR = ABM_ROOT / 'task3_benchmark'
CACHE_DIR = ABM_ROOT / '.cache'

def artifact(out, name):
    out = Path(out)
    if name == 'runs': folder = 'data'
    elif name.endswith(('.png', '.svg', '.pdf')): folder = 'figures'
    elif name.startswith('paths_'): folder = 'tables/paths'
    elif name.startswith('case_b_terminal_'): folder = 'data/case_b'
    elif name in ('manifest.json', 'experiment_complete.json', 'analysis_complete.json'): folder = 'metadata'
    elif name in ('unit_tests.txt', 'drift_test.csv', 'drift_test.json', 'ode_validation.json', 'validation.json'): folder = 'validation'
    elif name.endswith(('.csv', '.json')): folder = 'tables'
    else: folder = ''
    return out / folder / name

def prepare(out):
    for folder in ('figures','tables/paths','data/runs','data/checkpoints','data/case_b','validation','metadata'):
        (Path(out)/folder).mkdir(parents=True, exist_ok=True)

def require_writable_run(out):
    if (Path(out)/'metadata/migration_record.json').exists():
        raise RuntimeError('Historical benchmark is preserved. Use a separate --output directory for new work.')
