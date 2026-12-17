"""Process-isolated case execution; one browser/session and variable scope per case."""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run_parallel(data, output_dir, workers, engine, driver, timeout):
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    entry = Path(__file__).resolve().parents[2] / 'main.py'
    def execute(item):
        index, identity = item
        case_dir = output / 'cases' / f'{index:04d}'
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir/'results.json').unlink(missing_ok=True)
        config = {'run':[identity], identity:data[identity]}
        with tempfile.TemporaryDirectory(prefix='usertest-case-') as directory:
            file=Path(directory)/'case.json'
            file.write_text(json.dumps(config),encoding='utf-8')
            command=[sys.executable,str(entry),'--config',str(file),'--output-dir',str(case_dir),
                     '--engine',engine,'--driver',driver,'--timeout',str(timeout)]
            # Stream child logs to disk rather than accumulating unlimited output in memory.
            with (case_dir/'worker.log').open('w',encoding='utf-8') as log:
                completed=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=False)
        result_file=case_dir/'results.json'
        if result_file.exists():
            try:
                rows=json.loads(result_file.read_text(encoding='utf-8'))
                if isinstance(rows,list) and rows:
                    if completed.returncode and all(row['status'] for row in rows):
                        rows.append(failure(identity,'Worker cleanup failed; see worker.log'))
                    return rows
            except (ValueError,KeyError,TypeError):
                pass
        return [failure(identity,f'Worker failed (exit {completed.returncode}); see cases/{index:04d}/worker.log')]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        groups=list(executor.map(execute,enumerate(data['run'],1)))
    rows=[row for group in groups for row in group]
    from src.base_selenium.process_actions import ProcessActions
    class Report:
        output_dir=output
    ProcessActions.write_result_to_file(Report(),rows)
    return rows


def failure(identity,message):
    return {'case_test':identity,'name_step':'Worker','status':False,'state':'FAILED',
            'message':message,'assertions':[],'duration_seconds':0}
