"""Run from backend with python tests/persistence_check.py and a local mongod.
Starts two app processes against an isolated scratch database and removes it on exit.
"""
import base64
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time

import httpx
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
DB = 'flora_test_' + secrets.token_hex(8)
URI = 'mongodb://127.0.0.1:27017/' + DB
ENV = {**os.environ, 'MONGO_URL': '', 'MONGODB_URI': URI, 'DB_NAME': '',
       'JWT_SECRET': '', 'VERCEL': '1', 'COOKIE_SECURE': 'false',
       'ADMIN_PASSWORD': '', 'ADMIN_EMAIL': '', 'MONGO_URI': '', 'MONGODB_URL': ''}


@contextmanager
def worker(uri=URI):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'server:app', '--port', str(port),
                             '--log-level', 'warning'], cwd=ROOT, env={**ENV, 'MONGODB_URI': uri, 'VERCEL': '' if uri else '1', 'VERCEL_ENV': ''})
    url = f'http://127.0.0.1:{port}/api'
    try:
        for _ in range(100):
            try:
                httpx.get(url + '/status', trust_env=False).raise_for_status()
                break
            except httpx.ConnectError:
                time.sleep(.15)
        else:
            raise RuntimeError("Worker did not start")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def run():
    pw = secrets.token_hex(14)+'Aa1!'
    creds = dict(email='test@example.com', password=pw, remember=True)
    registration = dict(**creds, name='Test', confirm_password=pw)
    a, b = httpx.Client(trust_env=False), httpx.Client(trust_env=False)
    with worker('') as off:
        assert a.get(off+'/status').json()['storage']=='unconfigured'
        assert a.post(off+'/auth/register', json=registration).status_code == 503
    with worker() as first:
        assert a.get(first+'/status').json()['storage']=='ready'
        a.post(first+'/auth/register',json=registration).raise_for_status()
        assert b.post(first+'/auth/register',json=registration).status_code==409
        photo=base64.b64encode((ROOT/'static_build/plants/banana.jpg').read_bytes()).decode()
        scan=a.post(first+'/scans',json={'image_base64':photo}).raise_for_status().json()['scan']
    route='/scans/'+scan['id']
    with worker() as second:
        a.get(second+'/auth/me').raise_for_status()
        a.cookies.delete('access_token')
        a.post(second+'/auth/refresh').raise_for_status()
        old=a.cookies.get('access_token')
        a.post(second+'/auth/logout').raise_for_status()
        assert a.get(second+'/auth/me',headers={'Authorization':'Bearer '+old}).status_code==401
        a.post(second+'/auth/login',json=creds).raise_for_status()
        assert a.get(second+'/scans').json()['scans'][0]['id']==scan['id']
        assert a.get(second+route).json()['scan']['image_base64']==scan['image_base64']
        b.post(second+'/auth/register',json={**registration,'email':'other@example.com'}).raise_for_status()
        assert not b.get(second+'/scans').json()['scans']
        assert b.get(second+route).status_code==b.delete(second+route).status_code==404
        a.delete(second+route).raise_for_status()
        assert not a.get(second+'/users/me/history').json()['scans']
        a.delete(second+'/users/me').raise_for_status()
        assert a.post(second+'/auth/login',json=creds).status_code==401
    print('PASS: missing storage, restart, duplicate email, session renewal, logout, login, saved photo, isolation and deletion')


if __name__ == '__main__':
    with MongoClient(URI,serverSelectionTimeoutMS=3000) as client:
        client.admin.command('ping')
        try:
            run()
        finally:
            client.drop_database(DB)
