"""Backup and restore dedicated GanthGobhi databases. No in-place restore."""
from pathlib import Path
import argparse,sqlite3,os,tempfile,subprocess
from sqlalchemy import inspect,text
from sqlalchemy.engine import make_url
from .app.config import Settings
from .app.database import connect,migrate

def pgtool(url,tool,file):
 u=make_url(url)
 env={**os.environ,'PGDATABASE':u.database,'PGHOST':u.host or 'localhost','PGPORT':str(u.port or 5432),'PGUSER':u.username or 'postgres','PGPASSWORD':u.password or ''}
 if tool=='pg_dump':args=['-Fc','--no-owner','--no-privileges','-f',str(file)]
 else:args=['--single-transaction','--exit-on-error','--no-owner','--no-privileges','-d',u.database,str(file)]
 subprocess.run([tool,*args],env=env,check=True,stderr=subprocess.DEVNULL)

def health(url):
 engine=connect(url)
 try:
  with engine.connect() as db:
   if db.dialect.name=='sqlite':
    if db.scalar(text("PRAGMA integrity_check"))!='ok':raise ValueError("Integrity check failed")
    if db.execute(text("PRAGMA foreign_key_check")).first():raise ValueError('Invalid foreign key')
   return dict(revision=db.scalar(text('select version_num from alembic_version')),videos=db.scalar(text('select count(*) from videos')))
 finally:engine.dispose()
def copy_sqlite(src,dest):
 path=Path(make_url(src).database).resolve()
 if not path.is_file():raise ValueError('Source missing')
 with dest.open('xb'):pass
 a=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
 b=sqlite3.connect(dest)
 try:a.backup(b)
 finally:a.close();b.close()
def backup(url,file):
 health(url)
 if make_url(url).get_backend_name()=='sqlite':copy_sqlite(url,file)
 else:
  with file.open('xb'):pass
  pgtool(url,'pg_dump',file)
def restore(source,file,target):
 u,v=make_url(source),make_url(target)
 if u.get_backend_name()!=v.get_backend_name() or u.database==v.database:raise ValueError('Use a separate new database of the same type')
 if not file.is_file():raise ValueError('Backup missing')
 if v.get_backend_name()=='sqlite':
  src='sqlite:///'+file.resolve().as_posix()
  health(src);copy_sqlite(src,Path(v.database))
 else:
  e=connect(target)
  try:
   if inspect(e).get_table_names():raise ValueError('Restore requires empty database')
  finally:e.dispose()
  pgtool(target,'pg_restore',file)
 return health(target)
def dry(url):
 if make_url(url).get_backend_name()=='sqlite':
  with tempfile.TemporaryDirectory() as d:
   tmp=Path(d)/'probe.sqlite'
   if Path(make_url(url).database).exists():copy_sqlite(url,tmp)
   candidate='sqlite:///'+tmp.as_posix()
   e=connect(candidate)
   try:migrate(e)
   finally:e.dispose()
   return health(candidate)
 from alembic.config import Config
 from alembic import command
 from .app.config import ROOT
 e=connect(url)
 try:
  with e.connect() as db:
   with db.begin() as tx:
    cfg=Config();cfg.set_main_option("script_location",str(ROOT/"backend/migrations"))
    cfg.attributes['connection']=db
    command.upgrade(cfg,'head')
    result=db.scalar(text('select version_num from alembic_version'))
    tx.rollback()
    return dict(would_upgrade_to=result)
 finally:e.dispose()
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['backup','restore','health','dry-run','init'])
 p.add_argument('--file',type=Path)
 args=p.parse_args()
 url=Settings().database_url.get_secret_value()
 try:
  if args.action=='backup':backup(url,args.file);print('Backup complete')
  elif args.action=='restore':print(restore(url,args.file,os.environ['RECMIND_RESTORE_URL']))
  elif args.action=='dry-run':print(dry(url))
  elif args.action=='health':print(health(url))
  else:
   e=connect(url)
   try:migrate(e)
   finally:e.dispose()
   print(health(url))
 except Exception as err:raise SystemExit('Operation failed ('+type(err).__name__+'). Check paths, target isolation, database access and client tools.')
