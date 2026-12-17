import json
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from main import main
from src.core.parallel import run_parallel


def test_parallel_real_processes_and_concurrent_http(tmp_path):
    barrier=threading.Barrier(2)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            barrier.wait(timeout=15)
            self.send_response(200);self.end_headers()
            self.wfile.write(json.dumps({'path':self.path}).encode())
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        data={'run':['first','second']}
        for name in data['run']:
            data[name]={'action':[{'type':'api_request','url':f'http://127.0.0.1:{server.server_port}/{name}',
                'assertions':[{'type':'json','path':'path','value':'/'+name}]}]}
        source=tmp_path/'cases.json';source.write_text(json.dumps(data))
        output=tmp_path/'results'
        assert main(['--config',str(source),'--workers','2','--timeout','20','--output-dir',str(output)])==0
        rows=json.loads((output/'results.json').read_text())
        assert [r['case_test'] for r in rows]==['first','second']
        assert all(r['status'] for r in rows)
        assert len(list((output/'cases').glob('*/worker.log')))==2
        assert (output/'report.html').exists()
    finally:
        server.shutdown();server.server_close();thread.join()


def test_failed_worker_cannot_reuse_old_pass_report(tmp_path):
    folder=tmp_path/'cases'/'0001';folder.mkdir(parents=True)
    (folder/'results.json').write_text(json.dumps([{'status':True}]))
    rows=run_parallel({'run':['bad'],'bad':{'action':[{'type':'unknown'}]}},tmp_path,2,'selenium','chrome',1)
    assert rows[0]['state']=='FAILED'


def test_invalid_worker_count():
    assert main(['--workers','0'])==1
