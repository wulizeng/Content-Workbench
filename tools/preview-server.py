#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地预览服务器：所有响应带禁缓存头，避免浏览器命中旧版 HTML / JS。

用法：
    python3 tools/preview-server.py          # 默认端口 8765
    python3 tools/preview-server.py 8080     # 指定端口
然后访问 http://127.0.0.1:8765/index.html

说明：python3 -m http.server 不下发 Cache-Control，浏览器按启发式缓存复用旧页面，
改动后即使刷新也可能看到旧版；本脚本仅用于本机预览，不用于生产部署。
"""
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


class NoCacheHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()


if __name__ == '__main__':
    print('serving %s at http://127.0.0.1:%d/index.html (no-store)' % (ROOT, PORT))
    ThreadingHTTPServer(('127.0.0.1', PORT), NoCacheHandler).serve_forever()
