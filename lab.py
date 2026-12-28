"""Local simulation lab. Serves two pages and runs virtual trials on this PC only."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
import argparse,json,sys,webbrowser
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base/'sim'))
from mission import run,SCENARIOS,Detector
class Handler(BaseHTTPRequestHandler):
    def send(self,body,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host')!=address:return self.send_error(403)
        page={'/':'Mission.html','/Mission.html':'Mission.html','/Explore.html':'Explore.html'}.get(self.path)
        if not page:return self.send_error(404)
        self.send((base/page).read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        if self.headers.get('Host')!=address or self.headers.get('Origin')!='http://'+address:return self.send_error(403)
        if self.path!='/trial' or self.headers.get('Content-Type')!='application/json':return self.send_error(400)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=128:raise ValueError()
            spec=json.loads(self.rfile.read(n));case=spec['case'];seed=spec['seed']
            if case not in SCENARIOS or type(seed)!=int or not 0<=seed<=999999:raise ValueError()
        except (ValueError,TypeError,KeyError):return self.send_error(400)
        result=run(case,seed,det,True)
        print(result['metric'],flush=True)
        self.send(json.dumps(result,separators=(',',':')).encode(),'application/json')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8741);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
    det=Detector()
    with HTTPServer(('127.0.0.1',args.port),Handler) as lab:
        address='127.0.0.1:'+str(lab.server_port)
        print('Ready at http://'+address+'/  |  Ctrl+C stops the lab.',flush=True)
        if not args.no_browser:webbrowser.open('http://'+address+'/')
        try:lab.serve_forever()
        except KeyboardInterrupt:pass
