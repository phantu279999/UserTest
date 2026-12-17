import pytest
from src.core.api_runner import ApiRunner
from src.adapters.playwright_web import PlaywrightWeb


def test_api_to_web_context_and_cleanup(tmp_path):
    data={'run':['mixed'],'mixed':{'action':[
        {'type':'api_request','url':'http://example.test','assertions':[{'type':'status','value':200}], 'extract':{'name':'name'}},
        {'type':'input','locator':'username','locator_type':'id','value':'${vars.name}'}]}}
    runner=ApiRunner(data,tmp_path,1)
    class Http:
        def send(self,*args):return {'status':200,'body':{'name':'QA'},'text':''}
    class Web:
        steps=[]
        closed=False
        def process_action(self,step):self.steps.append(step);return {'status':True,'msg':'ok'}
        def quit_driver(self):self.closed=True
    web=Web();runner.adapter=Http();runner.web_factory=lambda:web
    assert all(row['status'] for row in runner.app_run())
    assert web.steps[0]['value']=='QA'
    runner.quit_driver();assert web.closed


def test_playwright_capability_validation():
    with pytest.raises(ValueError):
        PlaywrightWeb.validate({'run':['a'],'a':{'action':[{'type':'switch_to_frame'}]}})


def test_playwright_adapter_browser_lifecycle(monkeypatch):
    from unittest.mock import Mock
    import playwright.sync_api
    runtime=Mock()
    monkeypatch.setattr(playwright.sync_api,'sync_playwright',lambda:Mock(start=lambda:runtime))
    web=PlaywrightWeb(2)
    web.process_action({'type':'get_domain','value':'about:blank'})
    web.page.goto.assert_called_once_with('about:blank')
    web.process_action({'type':'clear_and_input','locator_type':'id','locator':'username','value':'QA'})
    web.page.locator.return_value.fill.assert_called_once_with('QA')
    web.quit_driver()
    runtime.chromium.launch.return_value.close.assert_called_once()
    runtime.stop.assert_called_once()
