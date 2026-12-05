import http.server, ssl, os
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if os.path.exists('/data/down'):
            self.send_response(503); self.end_headers(); return
        if self.path in ('/join/_community.json', '/snapshot/community.json'):
            b = open('/data/community.json','rb').read()
            self.send_response(200); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.send_header('Connection','close'); self.end_headers(); self.wfile.write(b)
        else:
            self.send_response(404); self.end_headers()
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain('/certs/p.crt','/certs/p.key')
s = http.server.ThreadingHTTPServer(('0.0.0.0',443),H); s.socket = ctx.wrap_socket(s.socket, server_side=True); s.serve_forever()
