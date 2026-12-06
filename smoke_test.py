"""轻量冒烟测试：需要先安装 requirements.txt。"""
from app import app, init_db

init_db()
client = app.test_client()
assert client.post('/login', data={'username':'admin','password':'admin123'}).status_code in (302,303)
for path in ['/dashboard','/jobs','/admin/jobs','/admin/applications','/admin/analytics']:
    r = client.get(path)
    assert r.status_code == 200, (path, r.status_code)
print('InternLink smoke test passed.')
