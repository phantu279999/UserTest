"""API load-test configuration and Locust headless orchestration."""
import argparse
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit


def number(value, name, minimum=0):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<minimum:
        raise ValueError(f'{name} must be finite and >= {minimum}')
    return value


def validate(config):
    if not isinstance(config,dict): raise ValueError('Configuration must be an object')
    if urlsplit(config.get('host','')).scheme not in {'http','https'} or not urlsplit(config.get('host','')).netloc:
        raise ValueError('host must be HTTP/HTTPS')
    for key in ('users','spawn_rate','duration_seconds'):
        number(config.get(key),key,1)
    if not isinstance(config['users'],int): raise ValueError('users must be an integer')
    if not isinstance(config['duration_seconds'],int):raise ValueError('duration_seconds must be an integer')
    wait=config.get('think_time',[1,3])
    if not isinstance(wait,list) or len(wait)!=2:raise ValueError('think_time requires [min,max]')
    number(wait[0],'think_time minimum');number(wait[1],'think_time maximum')
    if wait[0]>wait[1]:raise ValueError('think_time minimum exceeds maximum')
    if not isinstance(config.get('monitor_resources',True),bool):raise ValueError('monitor_resources must be boolean')
    scenarios=config.get('scenarios')
    if not isinstance(scenarios,list) or not scenarios:raise ValueError('scenarios must not be empty')
    names=set()
    for scenario in scenarios:
        name=scenario.get('name')
        if not isinstance(name,str) or not name or name in names:raise ValueError('Unique scenario names are required')
        names.add(name)
        weight=scenario.get('weight',1)
        if isinstance(weight,bool) or not isinstance(weight,int) or weight<1:raise ValueError('weight must be a positive integer')
        steps=scenario.get('requests')
        if not isinstance(steps,list) or not steps:raise ValueError('Scenario requires requests')
        for step in steps:
            path=step.get('path','')
            if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or urlsplit(path).netloc:
                raise ValueError('Request path must be relative to host, beginning with /')
            if step.get('method','GET').upper() not in {'GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'}:
                raise ValueError('Unsupported method')
            if not isinstance(step.get('headers',{}),dict) or not isinstance(step.get('expected_json',{}),dict):raise ValueError('headers and expected_json must be objects')
            expected=step.get('expected_status',200)
            if isinstance(expected,bool) or not isinstance(expected,int) or not 100<=expected<=599:raise ValueError('Invalid expected_status')
            number(step.get('timeout',10),'request timeout',0.001)
    limits=config.get('thresholds',{})
    number(limits.get('p95_ms',1000),'p95_ms',0.001)
    rate=number(limits.get('failure_rate',0.01),'failure_rate')
    if rate>1:raise ValueError('failure_rate must be between 0 and 1')
    return config


def evaluate(stats_file, thresholds):
    with Path(stats_file).open(newline='',encoding='utf-8-sig') as handle:
        rows=list(csv.DictReader(handle))
    aggregate=next((row for row in rows if row.get('Name')=='Aggregated'),None)
    if aggregate is None:raise ValueError('Missing aggregated Locust statistics')
    total=int(aggregate['Request Count']);failures=int(aggregate['Failure Count'])
    p95=float(aggregate['95%']) if total else None
    failure_rate=failures/total if total else 1
    passed=total>0 and p95<=thresholds.get('p95_ms',1000) and failure_rate<=thresholds.get('failure_rate',0.01)
    return {'passed':passed,'requests':total,'failures':failures,'failure_rate':failure_rate,'p95_ms':p95,
            'thresholds':thresholds,'scope':'aggregate across all requests, including ramp-up'}


def main(argv=None):
    parser=argparse.ArgumentParser(description='API load testing with Locust')
    parser.add_argument('--config',required=True)
    parser.add_argument('--output-dir',default='log/performance')
    parser.add_argument('--validate-only',action='store_true')
    args=parser.parse_args(argv)
    try:
        config=validate(json.loads(Path(args.config).read_text(encoding='utf-8-sig')))
        if args.validate_only:
            print('Performance configuration valid');return 0
        output=Path(args.output_dir).resolve();output.mkdir(parents=True,exist_ok=True)
        from datetime import datetime,timezone
        from uuid import uuid4
        output=output/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8])
        output.mkdir()
        print(f'Results directory: {output}',flush=True)
        with tempfile.TemporaryDirectory(prefix='usertest-load-') as directory:
            source=Path(directory)/'config.json';source.write_text(json.dumps(config),encoding='utf-8')
            import os
            env=os.environ.copy();env['USERTEST_PERFORMANCE_CONFIG']=str(source)
            locustfile=Path(__file__).resolve().parents[1]/'performance'/'locustfile.py'
            command=[sys.executable,'-m','locust','-f',str(locustfile),'--headless','--host',config['host'],
                '--users',str(config['users']),'--spawn-rate',str(config['spawn_rate']),
                '--run-time',str(config['duration_seconds'])+'s','--csv',str(output/'stats'),
                '--html',str(output/'report.html'),'--exit-code-on-error','0']
            with (output/'locust.log').open('w',encoding='utf-8') as log:
                process=subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,
                    timeout=config['duration_seconds']+60,check=False)
        if process.returncode!=0:raise RuntimeError(f'Locust exited {process.returncode}; see {output}/locust.log')
        summary=evaluate(output/'stats_stats.csv',config.get('thresholds',{}))
        (output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        print(json.dumps(summary));return 0 if summary['passed'] else 1
    except Exception as exc:
        print(f'{type(exc).__name__}: {exc}',file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
