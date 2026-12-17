import pytest
from src.core.schema import compile_config
from src.core.report import write_html


def document():
    return {'run':['demo'], 'flows':{'open':[{'type':'get_domain','value':'${args.url}'}]},
            'demo':{'action':[{'type':'call','flow':'open','args':{'url':'about:blank'}}]}}


def test_flow_compiles_without_mutating_input():
    data = document()
    assert compile_config(data)['demo']['action'][0]['value'] == 'about:blank'
    assert data['demo']['action'][0]['type'] == 'call'


def test_missing_argument():
    data = document();data['demo']['action'][0]['args'] = {}
    with pytest.raises(ValueError):compile_config(data)


def test_recursion():
    data = document();data['flows']['open'] = [{'type':'call','flow':'open'}]
    with pytest.raises(ValueError):compile_config(data)


def test_html_escapes_messages(tmp_path):
    file = tmp_path/'report.html'
    write_html([{'case_test':'demo','name_step':'x','state':'FAILED','message':'<script>alert(1)</script>', 'duration_seconds':1}],file)
    text = file.read_text()
    assert '<script>' not in text
    assert '&lt;script&gt;' in text
    assert 'FAILED: 1' in text
