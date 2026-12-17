import csv
import json
import logging
from unittest.mock import Mock, PropertyMock, patch

import pytest
from selenium.common.exceptions import NoAlertPresentException

from main import main
from src.base_selenium.base_selenium import BaseSelenium
from src.base_selenium.process_actions import ProcessActions
from src.common.base_log import BaseLogger


@pytest.fixture
def runner(tmp_path):
    driver = Mock()
    driver.window_handles = ['one', 'two']
    driver.current_window_handle = 'one'
    return ProcessActions(driver_instance=driver, timeout=0.001,
                          config_path=tmp_path / 'cases.json', output_dir=tmp_path / 'log')


def configure(runner, actions, **kwargs):
    runner.config_path.write_text(json.dumps({
        'run': ['sample'], 'sample': {'action': actions, **kwargs}}))


@pytest.mark.parametrize('supplied,expected', [
    ('css_selector', 'css selector'), ('CSS SELECTOR', 'css selector'),
    ('tag_name', 'tag name'), ('class_name', 'class name'),
    ('link_text', 'link text'), ('partial_link_text', 'partial link text'),
    ('id', 'id'), ('name', 'name'), ('xpath', 'xpath')])
def test_locator_aliases(runner, supplied, expected):
    runner.get_element('#sample', supplied)
    runner._driver.find_element.assert_called_with(expected, '#sample')


def test_unknown_locator_fails_before_lookup(runner):
    with pytest.raises(ValueError):
        runner.get_element('x', 'unknown')
    runner._driver.find_element.assert_not_called()


def test_false_action_cannot_pass_without_assertion(runner):
    runner.get_element = Mock(return_value=Mock())
    runner.input_to_element = Mock(return_value=False)
    result = runner.process_action({'type': 'input', 'locator': 'x', 'value': 'hello'})
    assert result['status'] is False
    assert 'returned False' in result['msg']


def test_exception_is_recorded(runner):
    runner.get_domain = Mock(side_effect=RuntimeError('navigation failed'))
    result = runner.process_action({'type': 'get_domain', 'value': 'about:blank'})
    assert result['status'] is False
    assert 'RuntimeError' in result['msg']


def test_failure_skips_dependent_steps_and_reports_csv(runner):
    configure(runner, [{'name': 'step, "one"', 'type': 'get_domain', 'value': 'a'},
                       {'type': 'get_domain', 'value': 'b'}])
    runner.get_domain = Mock(side_effect=RuntimeError('error, with\nnewline'))
    rows = runner.app_run()
    assert [r['state'] for r in rows] == ['FAILED', 'SKIPPED']
    assert runner.get_domain.call_count == 1
    with (runner.output_dir / 'result_case_test.csv').open(newline='') as f:
        saved = list(csv.reader(f))
    assert saved[1][1] == 'step, "one"'
    assert saved[1][3] == 'RuntimeError: error, with\nnewline'
    assert json.loads((runner.output_dir / 'results.json').read_text()) == rows


def test_next_case_still_runs_after_previous_failure(runner):
    runner.config_path.write_text(json.dumps({'run': ['a', 'b'],
        'a': {'action': [{'type': 'get_domain', 'value': 'first'}]},
        'b': {'action': [{'type': 'get_domain', 'value': 'second'}]}}))
    runner.get_domain = Mock(side_effect=[RuntimeError('failed'), None])
    assert [r['state'] for r in runner.app_run()] == ['FAILED', 'PASSED']


def test_continue_on_failure_is_opt_in(runner):
    configure(runner, [{'type': 'get_domain', 'value': 'a'},
                       {'type': 'get_domain', 'value': 'b'}], continue_on_failure=True)
    runner.get_domain = Mock(side_effect=[RuntimeError('failed'), None])
    assert [r['state'] for r in runner.app_run()] == ['FAILED', 'PASSED']


def test_next_tab_switches_handle_not_history(runner):
    result = runner.process_action({'type': 'switch_to_next_tab'})
    assert result['status'] is True
    runner._driver.switch_to.window.assert_called_once_with('two')
    runner._driver.forward.assert_not_called()


def test_no_next_tab_fails(runner):
    runner._driver.current_window_handle = 'two'
    assert runner.process_action({'type': 'switch_to_next_tab'})['status'] is False


def test_assertion_does_not_accept_alert(runner):
    runner._driver.title = 'Home'
    assert runner.process_action({'type': 'verify', 'result': {'type': 'title', 'value': 'Home'}})['status']
    runner._driver.switch_to.alert.accept.assert_not_called()


def test_absent_alert_can_be_expected(runner):
    type(runner._driver.switch_to).alert = PropertyMock(side_effect=NoAlertPresentException())
    try:
        assert runner.process_action({'type': 'verify', 'result': {'type': 'alert', 'status': False}})['status']
    finally:
        del type(runner._driver.switch_to).alert


def test_failed_assertion_preserves_expected_actual(runner):
    runner._driver.title = 'Unexpected'
    result = runner.process_action({'type': 'verify', 'result': {'type': 'title', 'value': 'Home'}})
    assert result['status'] is False
    assert result['assertions'][0]['expected'] == 'Home'
    assert result['assertions'][0]['actual'] == 'Unexpected'


def test_multiple_assertions(runner):
    runner._driver.title = 'Home'
    runner._driver.current_url = 'https://example.test/home'
    result = runner.process_action({'type': 'verify', 'result': [
        {'type': 'title', 'value': 'Home'}, {'type': 'url', 'value': 'https://example.test/home'}]})
    assert result['status'] and len(result['assertions']) == 2


def test_enter_is_sent_as_second_call(runner):
    element = Mock()
    runner.input_enter_to_element(element, 'text')
    assert len(element.send_keys.call_args_list) == 2
    assert element.send_keys.call_args_list[0].args == ('text',)


def test_unavailable_click_is_not_replaced_by_javascript(runner):
    element = Mock()
    element.is_enabled.return_value = False
    runner.get_element = Mock(return_value=element)
    assert not runner.process_action({'type': 'click', 'locator': 'x'})['status']
    element.click.assert_not_called()
    runner._driver.execute_script.assert_not_called()


@pytest.mark.parametrize('data', [
    {}, {'run': []}, {'run': ['missing']},
    {'run': ['x'], 'x': {'action': []}},
    {'run': ['x'], 'x': {'action': [{'type': 'input', 'locator': 'x'}]}},
    {'run': ['x'], 'x': {'action': [{'type': 'verify', 'result': {'type': 'status', 'value': 200}}]}},
    {'run': ['x'], 'x': {'action': [{'type': 'verify', 'result': {'type': 'display'}}]}},
    {'run': ['x'], 'x': {'action': [{'type': 'get_domain', 'value': 'a', 'sleep': -1}]}},
])
def test_invalid_configuration_fails_validation(data):
    with pytest.raises(ValueError):
        ProcessActions.validate(data)


def test_legacy_examples_remain_valid():
    from pathlib import Path
    ProcessActions.validate(json.loads(Path('config_actions.json').read_text()))


def test_validate_only_never_creates_browser(tmp_path):
    f = tmp_path / 'cases.json'
    f.write_text(json.dumps({'run': ['x'], 'x': {'action': [{'type': 'get_domain', 'value': 'a'}]}}))
    with patch.object(BaseSelenium, '__init__', side_effect=AssertionError('must not start')):
        assert main(['--validate-only', '--config', str(f)]) == 0


def test_cli_closes_driver_after_run_exception(tmp_path):
    f = tmp_path / 'cases.json'
    f.write_text(json.dumps({'run': ['x'], 'x': {'action': [{'type': 'get_domain', 'value': 'a'}]}}))
    with patch.object(ProcessActions, '__init__', return_value=None), \
         patch.object(ProcessActions, 'app_run', side_effect=RuntimeError('crash')), \
         patch.object(ProcessActions, 'quit_driver') as quit_driver:
        assert main(['--config', str(f)]) == 1
        quit_driver.assert_called_once()


def test_cleanup_failure_makes_cli_fail(tmp_path):
    f = tmp_path / 'cases.json'
    f.write_text(json.dumps({'run': ['x'], 'x': {'action': [{'type': 'get_domain', 'value': 'a'}]}}))
    with patch.object(ProcessActions, '__init__', return_value=None), \
         patch.object(ProcessActions, 'app_run', return_value=[{'status': True}]), \
         patch.object(ProcessActions, 'quit_driver', side_effect=RuntimeError('cleanup')):
        assert main(['--config', str(f)]) == 1


def test_logger_does_not_duplicate_handlers(tmp_path):
    first = BaseLogger('dedup-test', str(tmp_path / 'a.log'))
    second = BaseLogger('dedup-test', str(tmp_path / 'a.log'))
    assert len(logging.getLogger('dedup-test').handlers) == 2
