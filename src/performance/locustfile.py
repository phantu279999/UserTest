"""Locust-native request client: timings and failures enter Locust statistics."""
import json
import os
from pathlib import Path
from locust import HttpUser, between, task

CONFIG=json.loads(Path(os.environ['USERTEST_PERFORMANCE_CONFIG']).read_text(encoding='utf-8'))
# Optional for restricted containers lacking process resource metrics.
if CONFIG.get('monitor_resources', True) is False:
    from locust.runners import Runner
    def idle_monitor(self):
        import gevent
        while True:
            gevent.sleep(60)
    Runner.monitor_cpu_and_memory = idle_monitor


def scenario_task(scenario):
    def execute(self):
        for step in scenario['requests']:
            with self.client.request(step.get('method','GET'),step['path'],
                name=step.get('name',step['path']), headers=step.get('headers',{}),
                json=step.get('json'),timeout=step.get('timeout',10),
                allow_redirects=False,catch_response=True) as response:
                if response.status_code!=step.get('expected_status',200):
                    response.failure(f'Unexpected status {response.status_code}')
                    return
                for key,expected in step.get('expected_json',{}).items():
                    try:
                        value=response.json()
                        for part in key.split('.'):
                            value=value[int(part)] if isinstance(value,list) else value[part]
                        if value!=expected:
                            response.failure(f'JSON mismatch at {key}');return
                    except (ValueError,KeyError,IndexError,TypeError):
                        response.failure(f'Invalid JSON field {key}');return
                response.success()
    execute.__name__=scenario['name']
    return task(scenario.get('weight',1))(execute)


class ApiUser(HttpUser):
    wait_time=between(*CONFIG.get('think_time',[1,3]))
    tasks={scenario_task(scenario):scenario.get('weight',1) for scenario in CONFIG['scenarios']}
