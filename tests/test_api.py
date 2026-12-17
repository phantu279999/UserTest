import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from src.core.api_runner import ApiRunner
from src.base_selenium.process_actions import ProcessActions
from main import main


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404 if self.path=='/missing' else 200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'id':42,'path':self.path}).encode())
    def log_message(self,*args): pass


def test_real_http_chaining_and_error_status(tmp_path):
    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url = f'http://127.0.0.1:{server.server_port}'
        data = {'run':['api'],'api':{'action':[
            {'type':'api_request','url':url,'assertions':[{'type':'status','value':200}], 'extract':{'id':'id'}},
            {'type':'api_request','url':url+'/${vars.id}','assertions':[{'type':'json','path':'path','value':'/42'}]},
            {'type':'api_request','url':url+'/missing','assertions':[{'type':'status','value':404}]}]}}
        ProcessActions.validate(data)
        file=tmp_path/'case.json';file.write_text(json.dumps(data))
        assert main(['--config',str(file),'--output-dir',str(tmp_path/'out')]) == 0
        assert (tmp_path/'out'/'report.html').exists()
        for _ in range(2):
            assert main(['--config',str(file),'--output-dir',str(tmp_path/'history'),'--history']) == 0
        runs=list((tmp_path/'history').glob('*/run.json'))
        assert len(runs)==2
        assert all(json.loads(f.read_text())['exit_code']==0 for f in runs)
    finally:
        server.shutdown();server.server_close();thread.join()


def test_api_failure_blocks_following_step(tmp_path):
    data={'run':['a'],'a':{'action':[{'type':'api_request','url':'http://example.test','assertions':[{'type':'status','value':200}]}]*2}}
    runner=ApiRunner(data,tmp_path,1)
    class Transport:
        def send(self,*args):return {'status':500,'body':{},'text':''}
    runner.adapter=Transport()
    assert [r['state'] for r in runner.app_run()] == ['FAILED','SKIPPED']
