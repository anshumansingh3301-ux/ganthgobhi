"""Pinned encoders and row-level content-addressed cache."""
from time import perf_counter
from importlib.metadata import version
import json,hashlib,gc,os
import numpy as np
import psutil
from src.recommendation.model_files import CACHE,ROOT,MODELS,download

OUT=ROOT/"reports"


def texts(v,fields):
    if fields=="full":
        return (v.title+" | "+v.description+" | "+v.category+" | "+v.tags).tolist()
    return (v.title+" | "+v.tags).tolist()


def fingerprint(key,lines):
    name,rev,_=MODELS[key]
    info=dict(model="sentence-transformers/"+name,revision=rev,
              packages={k:version(k) for k in ["torch","sentence-transformers","transformers","numpy"]})
    hashes=[hashlib.sha256(line.encode()).hexdigest() for line in lines]
    return info,hashes


def device(cuda):
    return "cuda" if cuda else "cpu"


class Encoder:
    def __init__(self,key):
        self.lite=os.getenv("RECMIND_LITE")=="1"
        if getattr(self,"lite",False):
            from sklearn.feature_extraction.text import HashingVectorizer
            self.projection=HashingVectorizer(n_features=1024,analyzer="char_wb",ngram_range=(3,5),dtype=np.float32)
            self.default="cpu"
            return
        import torch
        from sentence_transformers import SentenceTransformer
        self.key=key
        self.model=SentenceTransformer(str(download(key)),device="cpu",local_files_only=True,
                                       trust_remote_code=False,model_kwargs={"use_safetensors":True})
        self.batch=16
        self.default=device(torch.cuda.is_available())

    def encode(self,lines,target=None):
        if getattr(self,"lite",False):
            x=self.projection.transform(lines).toarray()
            x[np.linalg.norm(x,axis=1)==0,0]=1
            return x
        import torch
        target=target or self.default
        while True:
            try:
                with torch.inference_mode():
                    return self.model.encode(lines,device=target,batch_size=self.batch,
                        normalize_embeddings=True,show_progress_bar=False,convert_to_numpy=True)
            except torch.cuda.OutOfMemoryError:
                if target=="cpu":
                    raise
                if self.batch>1:
                    self.batch//=2
                else:
                    target=self.default="cpu"
                print("CUDA memory pressure, retry",target,self.batch)
            gc.collect()
            torch.cuda.empty_cache()


def vectors(v,key,fields,encoder=None):
    lines=texts(v,fields)
    if os.getenv("RECMIND_LITE")=="1":
        return (encoder or Encoder(key)).encode(lines),len(lines)
    info,hashes=fingerprint(key,lines)
    CACHE.mkdir(exist_ok=True)
    path=CACHE/f"{key}_{fields}.npz"
    saved={}
    if path.exists():
        with np.load(path,allow_pickle=False) as z:
            if json.loads(str(z["info"]))==info:
                saved=dict(zip(z["hashes"].tolist(),z["vectors"]))
    missing={h:line for h,line in zip(hashes,lines) if h not in saved}
    if missing:
        encoder=encoder or Encoder(key)
        saved.update(zip(missing,encoder.encode(list(missing.values()))))
    x=np.stack([saved[h] for h in hashes]).astype("f")
    if not np.allclose(np.linalg.norm(x,axis=1),1,atol=1e-4):
        raise ValueError("Invalid embeddings")
    if missing:
        temp=path.with_suffix(".tmp.npz")
        np.savez(temp,hashes=hashes,info=json.dumps(info),vectors=x)
        temp.replace(path)
    return x,len(missing)


def build(key):
    import torch
    from src.preprocessing.data import load
    torch.set_num_threads(4)
    v,_=load()
    enc=Encoder(key)
    cuda=torch.cuda.is_available()
    stats=dict(key=key,cuda=cuda,device=enc.default,metadata=fingerprint(key,[])[0],rows=len(v))
    if cuda:
        stats.update(gpu=torch.cuda.get_device_name(),free_total_MiB=[round(i/2**20) for i in torch.cuda.mem_get_info()])
        torch.cuda.reset_peak_memory_stats()
    sample=texts(v,"full")[:128]
    for target in (["cpu","cuda"] if cuda else ["cpu"]):
        t=torch.tensor([[1.,2.]],device=target)
        assert (t@t.T).item()==5
        enc.encode(sample[:16],target)
        if target=="cuda": torch.cuda.synchronize()
        start=perf_counter()
        vec=enc.encode(sample,target)
        if target=="cuda": torch.cuda.synchronize()
        stats[target+"_128_s"]=perf_counter()-start
        stats[target+"_tensor"]=True
        if target=="cpu":
            cpu=vec
        else:
            stats["min_cpu_gpu_cos"]=float(np.min((cpu*vec).sum(axis=1)))
    for fields in ("full","short"):
        if cuda: torch.cuda.synchronize()
        start=perf_counter()
        x,count=vectors(v,key,fields,enc)
        if cuda: torch.cuda.synchronize()
        stats[fields]=dict(seconds=perf_counter()-start,encoded=count,dimensions=x.shape[1],MiB=x.nbytes/2**20)
    stats.update(peak_cuda_MiB=torch.cuda.max_memory_allocated()/2**20 if cuda else 0,
                 batch=enc.batch,actual_device=str(enc.model.device),peak_process_MiB=psutil.Process().memory_info().peak_wset/2**20)
    path=OUT/f"phase_4_device_{key}.json"
    if not path.exists() or stats["full"]["encoded"]==len(v):
        path.write_text(json.dumps(stats,indent=2))
    print(stats)


if __name__=="__main__":
    import sys
    build(sys.argv[1])

