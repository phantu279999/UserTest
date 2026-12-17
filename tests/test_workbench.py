import json
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import urlopen,Request
from urllib.error import HTTPError
import pytest
from src.core.workbench import Workbench,validate_request


@pytest.fixture
def workbench(tmp_path):
    server=Workbench(('127.0.0.1',0),tmp_path/'runs')
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    yield server
    server.shutdown();server.server_close();thread.join()


def request(server,path,payload=None,token=None,origin=None):
    headers={}
    if token:headers['X-Workbench-Token']=token
    if origin:headers['Origin']=origin
    data=json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(f'http://127.0.0.1:{server.server_port}'+path,data=data,headers=headers),timeout=5) as response:
        return json.load(response)


def test_origin_and_token_protection(workbench):
    assert request(workbench,'/api/session')['token']==workbench.token
    with pytest.raises(HTTPError) as error:request(workbench,'/api/run',{},origin='https://evil.example')
    assert error.value.code==403
    with pytest.raises(HTTPError) as error:request(workbench,'/api/run',{})
    assert error.value.code==403


def test_invalid_configuration_does_not_launch(workbench):
    with pytest.raises(HTTPError) as error:
        request(workbench,'/api/run',{'mode':'api','config':{}},token=workbench.token)
    assert error.value.code==400
    assert not workbench.jobs


@pytest.mark.parametrize("mode",["api","performance"])
def test_workbench_runs_real_api_and_restores_history(workbench,mode):
    class API(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200);self.end_headers();self.wfile.write(b'{}')
        def log_message(self,*args):pass
    target=ThreadingHTTPServer(('127.0.0.1',0),API)
    thread=threading.Thread(target=target.serve_forever,daemon=True);thread.start()
    try:
        payload={'mode':'api','config':{'run':['demo'],'demo':{'action':[{
            'type':'api_request','url':f'http://127.0.0.1:{target.server_port}',
            'assertions':[{'type':'status','value':200}]}]}}}
        if mode=='performance':
            payload={'mode':'performance','config':{
                'host':f'http://127.0.0.1:{target.server_port}','users':1,'spawn_rate':1,
                'duration_seconds':2,'monitor_resources':False,'think_time':[0.01,0.02],
                'thresholds':{'p95_ms':5000,'failure_rate':0},
                'scenarios':[{'name':'check','requests':[{'path':'/health'}]}]}}
        assert request(workbench,'/api/validate',payload,workbench.token)['valid']
        job=request(workbench,'/api/run',payload,workbench.token)
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            jobs=request(workbench,'/api/jobs')
            if jobs[0]['state']!='running':break
            time.sleep(0.05)
        assert jobs[0]['state']=='passed'
        assert jobs[0]['report']
        report=urlopen(f'http://127.0.0.1:{workbench.server_port}'+jobs[0]['report'])
        assert 'sandbox' in report.headers['Content-Security-Policy']
        report.close()
        restored=Workbench(('127.0.0.1',0),workbench.output)
        try:assert restored.jobs[job['id']]['state']=='passed'
        finally:restored.server_close()
    finally:
        target.shutdown();target.server_close();thread.join()


def test_api_tab_rejects_web_steps():
    with pytest.raises(ValueError):validate_request({'mode':'api','config':{'run':['a'],'a':{'action':[{'type':'get_domain','value':'about:blank'}]}}})
