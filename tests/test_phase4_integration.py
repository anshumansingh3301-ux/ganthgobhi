import os
import pytest
import numpy as np
from src.recommendation.embeddings import Encoder,vectors
from src.recommendation.semantic import Semantic
from src.preprocessing.data import load
from src.evaluation.future4 import START

pytestmark=pytest.mark.skipif(os.getenv("RECMIND_INTEGRATION")!="1",reason="explicit model integration run")


@pytest.mark.parametrize("key",["en","multi"])
def test_pretrained_search(key):
    import torch
    v,e=load()
    enc=Encoder(key)
    x,_=vectors(v,key,"full",enc)
    assert x.shape==(5000,384)
    assert np.allclose(np.linalg.norm(x,axis=1),1,atol=.0001)
    s=Semantic(v,e,x,key,START)
    s.encoder=enc
    q="Learn artificial intelligence" if key=="en" else "कॉलेज की ज़िंदगी"
    rec=s.semantic_search(q)
    assert rec.score.is_monotonic_decreasing and len(rec)==10
    cpu=enc.encode([q],"cpu")
    if torch.cuda.is_available():
        gpu=enc.encode([q],"cuda")
        assert str(enc.model.device).startswith("cuda")
        assert float((cpu*gpu).sum())>.99
    again=Encoder(key).encode([q],"cpu")
    assert np.allclose(cpu,again,atol=.0001)


def test_oom_backoff(monkeypatch):
    import torch
    class Stub:
        def encode(self,lines,device,batch_size,**kwargs):
            if device=="cuda":
                raise torch.cuda.OutOfMemoryError("simulated pressure")
            return np.ones((len(lines),2))
    enc=Encoder.__new__(Encoder)
    enc.model=Stub()
    enc.batch=4
    enc.default="cuda"
    monkeypatch.setattr(torch.cuda,"empty_cache",lambda:None)
    assert enc.encode(["test"]).shape==(1,2)
    assert enc.batch==1 and enc.default=="cpu"
