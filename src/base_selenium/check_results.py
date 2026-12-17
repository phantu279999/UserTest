from selenium.common.exceptions import NoAlertPresentException
from selenium.webdriver.support.ui import WebDriverWait


class ProcessResultAction:
    """Read-only checks: inspecting an alert must never accept it."""

    def __init__(self, driver, self_base):
        self.driver = driver
        self.base = self_base

    def process_result(self, obj):
        checks = obj.get('result')
        if checks is None:
            return {'status': True, 'msg': 'Action completed (no assertion)'}
        checks = checks if isinstance(checks, list) else [checks]
        if not checks:
            raise ValueError('result must contain at least one assertion')
        details = []
        for check in checks:
            details.append(self._check(check))
            if not details[-1]['status']:
                break
        return {'status': all(x['status'] for x in details),
                'msg': '; '.join(x['msg'] for x in details), 'assertions': details}

    def _check(self, check):
        kind = check['type']
        expected = check.get('value')
        actual = None
        def compare(_):
            nonlocal actual, expected
            if kind == 'title':
                actual = self.base.get_title()
            elif kind == 'url':
                actual = self.base.get_current_url()
            elif kind in ('xpath', 'display', 'xpath_text'):
                element = self.driver.find_element(
                    self.base.normalize_locator_type(check.get('locator_type', 'xpath')),
                    check.get('locator') or check['xpath'])
                if kind == 'xpath_text':
                    actual = element.text
                else:
                    expected = True
                    actual = True if kind == 'xpath' else element.is_displayed()
            elif kind == 'alert':
                expected = check.get('status', check.get('value', True))
                if not isinstance(expected, bool):
                    raise ValueError('Alert expected status must be boolean')
                try:
                    self.driver.switch_to.alert
                    actual = True
                except NoAlertPresentException:
                    actual = False
            elif kind == 'status':
                self.base.get_status_code()  # Explicit unsupported capability.
            else:
                raise ValueError(f'Unsupported assertion: {kind}')
            if isinstance(expected, str) and isinstance(actual, str):
                return actual.strip() == expected.strip()
            return actual == expected
        from selenium.common.exceptions import TimeoutException
        try:
            WebDriverWait(self.driver, self.base.timeout).until(compare)
            status = True
        except TimeoutException:
            status = False
        return {'status': status, 'expected': expected, 'actual': actual,
                'msg': f'{kind}: expected={expected!r}, actual={actual!r}'}
