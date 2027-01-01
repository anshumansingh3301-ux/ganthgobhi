"""Record local in-process latency against a disposable database."""
from time import perf_counter as clock
start=clock()
from pathlib import Path
import json,tempfile,statistics,base64
import psutil
from fastapi.testclient import TestClient
from .app.main import factory,Settings,V1
from .tests.test_phase8 import session
def run():
 p=psutil.Process()
 result={}
 def timed(name,fn,n=1):
  obs=[]
  for _ in range(n):
   begin=clock()
   value=fn()
   obs.append(round((clock()-begin)*1000,3))
  result[name]=statistics.median(obs)
  return value
 with tempfile.TemporaryDirectory() as tmp,TestClient(factory(Settings(database_url='sqlite:///'+Path(tmp).as_posix()+'/test.sqlite',login_rate=200)),headers={'X-RecMind':'web'}) as c:
  result['startup_ms']=round(1000*(clock()-start),2)
  h=session(c)
  def get(url):return c.get(V1+url,headers=h).raise_for_status().json()
  def post(url,b):return c.post(V1+'/studio'+url,json=b,headers=h).raise_for_status().json()
  p.cpu_percent()
  timed('ready_ms',lambda:get('/health/ready'),15)
  feed=lambda:get('/recommendations/feed?limit=10')
  timed('first_feed_ms',feed)
  timed('warm_feed_ms',feed,9)
  semantic=lambda:get('/search/semantic?q=gaming&limit=10')
  timed('first_search_ms',semantic)
  timed('warm_search_ms',semantic,9)
  pid='/'+post('',dict(name='QA',platform='YouTube'))['ids'][0]
  raw=base64.b64encode(Path('frontend/public/YouTube.csv').read_bytes()).decode()
  timed('csv_two_rows_ms',lambda:post(pid+'/import',dict(encoded=raw,ext='csv',commit=True)))
  pid='/'+post('',dict(demo=True))['ids'][0]
  d=timed('dashboard_ms',lambda:post(pid+'/dashboard',{'view':'overview'}),7)
  result['response_bytes']=len(json.dumps(d).encode())
  timed('pdf_ms',lambda:post(pid+'/report',dict(name='Video comparison',ext='pdf')),5)
  result['cpu_percent_one_core']=p.cpu_percent()
  result['rss_MiB']=round(p.memory_info().rss/2**20,2)
  import torch
  result['cuda_peak_allocated_MiB']=round(torch.cuda.max_memory_allocated()/2**20,2) if torch.cuda.is_available() else 0
  print(json.dumps(result),flush=True)
if __name__=='__main__':run()
