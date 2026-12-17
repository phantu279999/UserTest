import csv
import json
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import pytest
from src.core.performance import validate,evaluate,main


def config():
    return {'host':'http://127.0.0.1:8000','users':2,'spawn_rate':2,'duration_seconds':2,
        'think_time':[0.01,0.02],'thresholds':{'p95_ms':5000,'failure_rate':0},
        'scenarios':[{'name':'health','requests':[{'path':'/health','expected_json':{'status':'ok'}}]}]}


@pytest.mark.parametrize('key,value',[('users',0),('spawn_rate',-1),('duration_seconds',float('nan')),('host','file:///tmp')])
def test_invalid_load_configuration(key,value):
    data=config();data[key]=value
    with pytest.raises(ValueError):validate(data)


def test_threshold_and_zero_requests(tmp_path):
    f=tmp_path/'stats.csv'
    def write(count,failures,p95):
        with f.open('w',newline='') as handle:
            writer=csv.writer(handle);writer.writerow(['Name','Request Count','Failure Count','95%'])
            writer.writerow(['Aggregated',count,failures,p95])
    write(100,2,200)
    assert not evaluate(f,{'failure_rate':0.01})['passed']
    write(100,0,1500)
    assert not evaluate(f,{'p95_ms':1000})['passed']
    write(0,0,0)
    assert not evaluate(f,{})['passed']


@pytest.mark.skipif(__import__('importlib.util',fromlist=['find_spec']).find_spec('locust') is None,reason='Optional Locust dependency not installed')
def test_real_locust_load(tmp_path):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        data=config();data['monitor_resources']=False;data['host']=f'http://127.0.0.1:{server.server_port}'
        source=tmp_path/'config.json';source.write_text(json.dumps(data))
        assert main(['--config',str(source),'--output-dir',str(tmp_path/'out')])==0
        summary=json.loads(next((tmp_path/'out').glob('*/summary.json')).read_text())
        assert summary['passed'] and summary['requests']>0
        assert next((tmp_path/'out').glob('*/report.html')).exists()
    finally:
        server.shutdown();server.server_close();thread.join()
