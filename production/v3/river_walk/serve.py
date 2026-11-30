"""Serve the local walk and only its dedicated runtime files on loopback."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen
import webbrowser

SRC = Path(__file__).resolve().parent
PACKAGED = (SRC/'assets/city.json').is_file()
ROOT = SRC if PACKAGED else SRC.parents[2]
CACHE = ROOT/'cache/v3/river_walk'
ASSETS = SRC/'assets' if PACKAGED else CACHE/'assets'
VENDOR = SRC/'vendor' if PACKAGED else CACHE/'tools/node_modules/three/build'


class WalkFiles(SimpleHTTPRequestHandler):
    def log_message(self, template, *args):
        if sys.stderr is not None:
            super().log_message(template,*args)

    def translate_path(self, path):
        name = unquote(urlsplit(path).path)
        direct = {'/':SRC/'index.html', '/walk.js':SRC/'walk.js', '/shading.js':SRC/'shading.js',
            '/stone.jpg':SRC/'stone.jpg' if PACKAGED else ROOT/'media/surfaces/granite_tile_diff_2k.jpg'}
        if name in direct:
            return str(direct[name])
        for prefix, folder in [('/assets/',ASSETS),('/vendor/',VENDOR)]:
            if name.startswith(prefix):
                leaf = name[len(prefix):]
                if leaf and leaf==Path(leaf).name and ':' not in leaf and leaf not in {'.','..'}:
                    return str(folder/leaf)
        return str(SRC/'__missing__')

    def list_directory(self, path):
        self.send_error(404)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=13792)
    parser.add_argument('--open',action='store_true')
    opt=parser.parse_args()
    url=f'http://127.0.0.1:{opt.port}/'
    try:
        server=ThreadingHTTPServer(('127.0.0.1',opt.port),WalkFiles)
    except OSError:
        if not opt.open:
            raise
        with urlopen(url,timeout=2) as response:
            if '绿荫两岸 · 自由漫步'.encode() not in response.read(2048):
                raise RuntimeError('The port is occupied by another application.')
        webbrowser.open(url)
        raise SystemExit(0)
    if opt.open:
        webbrowser.open(url)
    server.serve_forever()
