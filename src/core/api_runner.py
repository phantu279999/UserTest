import copy
import re
import time
from src.adapters.http import HttpAdapter

VARIABLE = re.compile(r'\$\{vars\.([A-Za-z_][\w]*)\}')


def field(value, path):
    for part in path.split('.') if path else []:
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def resolve(value, variables):
    if isinstance(value, dict): return {k:resolve(v,variables) for k,v in value.items()}
    if isinstance(value, list): return [resolve(v,variables) for v in value]
    if not isinstance(value, str): return value
    def lookup(match):
        if match[1] not in variables: raise ValueError(f'Undefined variable: {match[1]}')
        return copy.deepcopy(variables[match[1]])
    match = VARIABLE.fullmatch(value)
    return lookup(match) if match else VARIABLE.sub(lambda m:str(lookup(m)),value)


class ApiRunner:
    def __init__(self, data, output_dir, timeout):
        from pathlib import Path
        self.data, self.timeout = data, timeout
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True,exist_ok=True)
        self.adapter = HttpAdapter()

    def quit_driver(self):
        if getattr(self, 'web', None) is not None:
            self.web.quit_driver()

    def execute_web(self, step):
        if getattr(self, 'web', None) is None:
            self.web = self.web_factory()
        result = self.web.process_action(step)
        if not result['status']:
            raise RuntimeError(result['msg'])
        return result

    def app_run(self):
        rows = []
        for name in self.data['run']:
            variables, blocked = {}, False
            case = self.data[name]
            for index, raw in enumerate(case['action'],1):
                started = time.monotonic()
                status, message, assertions = False, 'Skipped: a previous step failed', []
                skipped = blocked
                if not blocked:
                    try:
                        step = resolve(raw, variables)
                        if step['type'] != 'api_request':
                            outcome = self.execute_web(step)
                            status, message = outcome['status'], outcome['msg']
                            assertions = outcome.get('assertions', [])
                        else:
                            response = self.adapter.send(step, self.timeout)
                            for check in step.get('assertions', []):
                                actual = response['status'] if check['type']=='status' else field(response['body'], check['path'])
                                expected = check['value']
                                assertions.append({'status':actual==expected, 'actual':actual,'expected':expected})
                            status = all(x['status'] for x in assertions)
                            message = 'HTTP checks passed' if status else 'HTTP assertion failed'
                            if status:
                                for key,path in step.get('extract',{}).items():
                                    variables[key] = field(response['body'],path)
                    except Exception as exc:
                        status, message = False, f'{type(exc).__name__}: {exc}'
                    blocked = not status and not case.get('continue_on_failure',False)
                    if not blocked:
                        time.sleep(case.get('time_sleep_action',0) + raw.get('sleep',0))
                rows.append({'case_test':name,'name_step':raw.get('name') or f'Action {index}',
                    'status':status,'state':'SKIPPED' if skipped else ('PASSED' if status else 'FAILED'),
                    'message':message,'assertions':assertions,'duration_seconds':round(time.monotonic()-started,4)})
        from src.base_selenium.process_actions import ProcessActions
        ProcessActions.write_result_to_file(self,rows)
        return rows
