"""Actual installed SDK transport against original loopback responses."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from capture import capture,FORMAT
from common import observations
try:
    from nstdata_ai_crawl import NstDataClient
except ImportError:
    NstDataClient=None

@unittest.skipUnless(NstDataClient,'Install requirements.txt for actual SDK HTTP checks')
class SDKTests(unittest.TestCase):
    def run_capture(self,truncated=False):
        received=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                received.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length']))),self.headers.get('x-api-key')))
                field='rawDataRef' if FORMAT=='rawData' else 'htmlRef'
                payload={'code':200,'err':False,'data':{'id':'fictional-task','status':'completed','success':True,'data':{field:'original-fixture-ref','truncated':truncated,'metadata':{'statusCode':200}}}}
                self.send_response(200);self.end_headers();self.wfile.write(json.dumps(payload).encode())
            def do_GET(self):
                received.append((self.path,None,self.headers.get('x-api-key')))
                self.send_response(200);self.end_headers();self.wfile.write(b'<!doctype html><html><head><title>Original HTTP fixture</title></head><body><h1>Fixture only</h1></body></html>')
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with tempfile.TemporaryDirectory() as directory:
                    folder=Path(directory)
                    with NstDataClient('fictional-test-token',base_url=f'http://127.0.0.1:{server.server_port}') as client:
                        rows=capture(['https://example.test/'],folder/'capture',client)
                    _,loaded=observations(folder/'capture/manifest.json')
                    return received,rows,loaded
            finally:server.shutdown();thread.join()
    def test_real_http_request_and_reference_read(self):
        received,rows,loaded=self.run_capture()
        self.assertEqual(received[0][0],'/api/v1/crawl/scrape')
        self.assertEqual(received[0][1]['formats'],[FORMAT])
        self.assertFalse(received[0][1]['onlyMainContent'])
        self.assertTrue(all(item[2]=='fictional-test-token' for item in received))
        self.assertIn('st=original-fixture-ref',received[1][0])
        self.assertEqual(rows[0]['task_id'],'fictional-task')
        self.assertIn('Original HTTP fixture',loaded[0][1])
    def test_real_http_unknown_truncation_is_not_checked(self):
        _,_,loaded=self.run_capture(None)
        self.assertEqual(loaded[0][0]['observation_status'],'not_checked')
        self.assertIsNone(loaded[0][1])
