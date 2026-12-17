import csv
import json
import time
from pathlib import Path

from src.base_selenium.base_selenium import BaseSelenium
from src.common.base_log import BaseLogger


class ProcessActions(BaseSelenium):
    """Legacy JSON runner with explicit failure propagation."""

    def __init__(self, driver='chrome', driver_instance=None, timeout=10,
                 config_path='config_actions.json', output_dir='log'):
        self.config_path = Path(config_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = BaseLogger('test_case', log_file=str(self.output_dir / 'test_case.log'))
        super().__init__(driver, driver_instance=driver_instance, timeout=timeout)

    ACTIONS = {
        'api_request', 'get_domain', 'open_new_tab', 'click', 'input', 'input_enter', 'enter',
        'switch_to_frame', 'switch_to_next_tab', 'switch_to_last_tab',
        'switch_to_first_tab', 'move', 'move_click', 'drag_and_drop', 'clear',
        'clear_and_input', 'verify', 'accept_alert', 'dismiss_alert',
    }
    TARGET_ACTIONS = {'click', 'input', 'input_enter', 'enter', 'switch_to_frame',
                      'move', 'move_click', 'drag_and_drop', 'clear', 'clear_and_input'}

    @classmethod
    def validate(cls, data):
        if not isinstance(data, dict) or not isinstance(data.get('run'), list) or not data['run']:
            raise ValueError('run must be a non-empty list of case names')
        for name in data['run']:
            if not isinstance(name, str) or not isinstance(data.get(name), dict):
                raise ValueError(f'Unknown case: {name!r}')
            case = data[name]
            actions = case.get('action')
            if not isinstance(actions, list) or not actions:
                raise ValueError(f'{name}: action must be a non-empty list')
            if not isinstance(case.get('continue_on_failure', False), bool):
                raise ValueError(f'{name}: continue_on_failure must be boolean')
            cls._delay(case.get('time_sleep_action', 0))
            for index, step in enumerate(actions, 1):
                from src.core.advanced import CONTROL,EXTRA,validate_step
                if isinstance(step,dict) and step.get('type') in CONTROL|EXTRA:
                    validate_step(step)
                    continue
                if not isinstance(step, dict) or step.get('type') not in cls.ACTIONS:
                    raise ValueError(f'{name}, step {index}: unsupported action')
                kind = step['type']
                if kind == 'api_request':
                    from urllib.parse import urlsplit
                    if urlsplit(step.get('url','')).scheme not in {'http','https'} and '${' not in step.get('url',''):
                        raise ValueError('API URL must use HTTP or HTTPS')
                    if step.get('method','GET').upper() not in {'GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'}:
                        raise ValueError('Unsupported HTTP method')
                    if not isinstance(step.get('assertions'), list) or not step['assertions']:
                        raise ValueError('API request requires assertions')
                    for check in step['assertions']:
                        if check.get('type') not in {'status','json'} or 'value' not in check:
                            raise ValueError('Invalid API assertion')
                        if check['type']=='json' and not isinstance(check.get('path'),str):
                            raise ValueError('JSON assertion requires path')
                required = []
                if kind in cls.TARGET_ACTIONS:
                    required.append('locator')
                if kind in {'get_domain', 'open_new_tab', 'input', 'input_enter', 'clear_and_input'}:
                    required.append('value')
                if kind == 'drag_and_drop':
                    required.append('locator_2')
                if kind == 'verify':
                    required.append('result')
                for key in required:
                    if key not in step or step[key] is None:
                        raise ValueError(f'{name}, step {index}: missing {key}')
                for key in ('locator_type', 'locator_type_2'):
                    if key in step:
                        cls.normalize_locator_type(step[key])
                cls._delay(step.get('sleep', 0))
                if 'result' in step:
                    checks = step['result']
                    checks = checks if isinstance(checks, list) else [checks]
                    if not checks:
                        raise ValueError('At least one assertion is required')
                    for check in checks:
                        if not isinstance(check, dict):
                            raise ValueError('Assertion must be an object')
                        t = check.get('type')
                        if t == 'status':
                            raise ValueError('Browser status assertion is unsupported; use an API test')
                        if t not in {'title', 'url', 'xpath', 'display', 'xpath_text', 'alert'}:
                            raise ValueError(f'Unsupported assertion: {t}')
                        if t in {'title', 'url', 'xpath_text'} and 'value' not in check:
                            raise ValueError(f'{t}: missing expected value')
                        if t in {'xpath', 'display', 'xpath_text'}:
                            if not (check.get('locator') or check.get('xpath')):
                                raise ValueError(f'{t}: missing locator')
                            cls.normalize_locator_type(check.get('locator_type', 'xpath'))
                        if t == 'alert' and not isinstance(check.get('status', check.get('value', True)), bool):
                            raise ValueError('Alert expected status must be boolean')
        return data

    @staticmethod
    def _delay(value):
        import math
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError('Delay must be a finite non-negative number of seconds')
        return value

    def open_file_test_cases(self):
        from src.core.schema import compile_config
        return self.validate(compile_config(json.loads(self.config_path.read_text(encoding='utf-8-sig')), getattr(self, 'environment', None)))

    def process_action(self, obj):
        try:
            kind = obj['type']
            if kind not in self.ACTIONS:
                raise ValueError(f'Unsupported action: {kind}')
            element = None
            if kind in self.TARGET_ACTIONS:
                element = self.get_element(obj['locator'], obj.get('locator_type', 'xpath'))
            if kind == 'get_domain':
                outcome = self.get_domain(obj['value'])
            elif kind == 'open_new_tab':
                outcome = self.open_news_window(obj['value'])
            elif kind in {'click', 'move_click'}:
                if kind == 'move_click':
                    self.move_mouse_to_element(element)
                outcome = self.click_to_element(element)
            elif kind in {'input', 'input_enter', 'clear_and_input'}:
                if kind == 'clear_and_input':
                    self.clear_text_in_element(element)
                method = self.input_enter_to_element if kind == 'input_enter' else self.input_to_element
                outcome = method(element, obj['value'])
            elif kind == 'drag_and_drop':
                second = self.get_element(obj['locator_2'], obj.get('locator_type_2', 'xpath'))
                outcome = self.drag_and_drop_from_element1_to_element2(element, second)
            elif kind == 'switch_to_next_tab':
                handles = self._driver.window_handles
                index = handles.index(self._driver.current_window_handle) + 1
                if index >= len(handles):
                    raise ValueError('No next tab is available')
                outcome = self._driver.switch_to.window(handles[index])
            elif kind == 'verify':
                outcome = None
            else:
                methods = {
                    'enter': self.enter_to_element, 'switch_to_frame': self.switch_to_iframe,
                    'move': self.move_mouse_to_element, 'clear': self.clear_text_in_element,
                    'switch_to_last_tab': self.switch_to_new_window,
                    'switch_to_first_tab': self.switch_to_first_window,
                    'accept_alert': self.accept_alert, 'dismiss_alert': self.dismiss_alert,
                }
                outcome = methods[kind](element) if kind in self.TARGET_ACTIONS else methods[kind]()
            if outcome is False:
                raise RuntimeError(f'Action {kind} returned False')
            return self.check_result.process_result(obj)
        except Exception as exc:
            return {'status': False, 'msg': f'{type(exc).__name__}: {exc}'}

    def app_run(self):
        data = getattr(self, 'execution_data', None) or self.open_file_test_cases()
        results = []
        for name in data['run']:
            blocked = False
            case = data[name]
            for number, action in enumerate(case['action'], 1):
                started = time.monotonic()
                result = ({'status': False, 'msg': 'Skipped: a previous step failed'}
                          if blocked else self.process_action(action))
                state = 'SKIPPED' if blocked else ('PASSED' if result['status'] else 'FAILED')
                row = {'case_test': name, 'name_step': action.get('name') or f'Action {number}',
                       'status': result['status'], 'state': state, 'message': result['msg'],
                       'duration_seconds': round(time.monotonic() - started, 4),
                       'assertions': result.get('assertions', [])}
                results.append(row)
                self.logger.info(f'{name} | {row["name_step"]} | {state}')
                if not result['status'] and not case.get('continue_on_failure', False):
                    blocked = True
                if not blocked:
                    self.sleep(case.get('time_sleep_action', 0) + action.get('sleep', 0))
        self.write_result_to_file(results)
        return results

    def write_result_to_file(self, result):
        from src.core.report import write_html
        write_html(result, self.output_dir / "report.html")
        with (self.output_dir / 'result_case_test.csv').open('w', newline='', encoding='utf-8') as handle:
            writer = csv.writer(handle)
            writer.writerow(['Case Test', 'Name Step', 'Status', 'Message'])
            for row in result:
                writer.writerow([row['case_test'], row['name_step'], row['state'], row['message']])
        (self.output_dir / 'results.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
