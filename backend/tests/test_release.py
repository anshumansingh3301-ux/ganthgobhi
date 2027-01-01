import os,shutil
import pytest
from fastapi.testclient import TestClient
from backend.app.main import factory,Settings,V1
from backend.app.database import connect,migrate
from backend.dbops import health,backup,restore,dry

def test_sqlite_recovery(tmp_path):
 src='sqlite:///'+(tmp_path/'src.sqlite').as_posix()
 target='sqlite:///'+(tmp_path/'target.sqlite').as_posix()
 e=connect(src);migrate(e);e.dispose()
 assert dry(src)==health(src)
 f=tmp_path/'backup.sqlite';backup(src,f)
 assert restore(src,f,target)==health(src)
 with pytest.raises(FileExistsError):restore(src,f,target)
 with pytest.raises(ValueError):restore(src,f,src)
def test_pg_restore(tmp_path):
 src=os.getenv('RECMIND_TEST_PG');target=os.getenv('RECMIND_RESTORE_TEST_PG')
 if not (src and target and shutil.which('pg_dump') and shutil.which('pg_restore')):pytest.skip('Two disposable databases and PostgreSQL tools needed')
 e=connect(src);migrate(e);e.dispose()
 assert dry(src)['would_upgrade_to']=='0003'
 f=tmp_path/'backup.dump';backup(src,f)
 assert restore(src,f,target)==health(src)
 with pytest.raises(ValueError):restore(src,f,target)
def test_isolated_demo(tmp_path):
 cfg=Settings(showcase=True,showcase_root=tmp_path,login_rate=100)
 assert cfg.database_url.get_secret_value().endswith('showcase.sqlite')
 with TestClient(factory(cfg),headers={'X-RecMind':'web'}) as c:
  h={'Authorization':'Bearer '+c.post(V1+'/browser/demo').raise_for_status().json()['access_token']}
  assert len(c.get(V1+'/studio',headers=h).json()['profiles'])==4
  for path in ['/auth/register','/browser/login','/media/import','/studio','/studio/x/oauth','/admin/models/activate']:
   assert c.post(V1+path,headers=h,json={}).status_code==403
  assert c.get(V1+'/admin/statistics',headers=h).status_code==403
  c.post(V1+'/browser/logout').raise_for_status()
  assert c.get(V1+'/studio',headers=h).status_code==401
def test_origin_and_size(tmp_path):
 cfg=Settings(database_url='sqlite:///'+(tmp_path/'one.sqlite').as_posix())
 with TestClient(factory(cfg)) as c:
  assert c.post(V1+'/browser/demo',headers={'X-RecMind':'web','Origin':'https://example.invalid'}).status_code==403
  assert c.post(V1+'/auth/login',content=b'x'*(cfg.max_bytes+1)).status_code==413
  assert c.get(V1+'/studio').status_code==401

