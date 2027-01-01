"""Download only pinned tokenizer, pooling, config and safe tensor assets."""
from pathlib import Path
import hashlib
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT=Path(__file__).resolve().parents[2]
CACHE=ROOT/".semantic_cache"
MODELS={
 "en":("all-MiniLM-L6-v2","1110a243fdf4706b3f48f1d95db1a4f5529b4d41","53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"),
 "multi":("paraphrase-multilingual-MiniLM-L12-v2","e8f8c211226b894fcb81acc59f3b34ba3efd5f42","eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b")}
FILES="1_Pooling/config.json config.json config_sentence_transformers.json modules.json sentence_bert_config.json special_tokens_map.json tokenizer.json tokenizer_config.json model.safetensors".split()


def download(key):
    name,rev,digest=MODELS[key]
    folder=CACHE/key/rev
    client=requests.Session()
    client.mount("https://",HTTPAdapter(max_retries=Retry(total=4,backoff_factor=1,status_forcelist=[429,500,502,503,504])))
    for f in FILES+(["vocab.txt"] if key=="en" else []):
        path=folder/f
        if path.exists():
            if f=="model.safetensors":
                with path.open("rb") as handle:
                    if hashlib.file_digest(handle,"sha256").hexdigest()!=digest:
                        raise ValueError("Corrupt weights. Move the failing cache file aside and retry")
            continue
        path.parent.mkdir(parents=True,exist_ok=True)
        print(key,f,flush=True)
        tmp=path.with_suffix(".part")
        url=f"https://huggingface.co/sentence-transformers/{name}/resolve/{rev}/{f}"
        with client.get(url,stream=True,timeout=120) as r:
            if not r.ok:
                raise RuntimeError(f"{name}/{f}: HTTP {r.status_code}")
            checksum=hashlib.sha256()
            with tmp.open("wb") as out:
                for chunk in r.iter_content(1024**2):
                    out.write(chunk)
                    checksum.update(chunk)
            if f=="model.safetensors" and checksum.hexdigest()!=digest:
                raise ValueError("Weight checksum mismatch")
        tmp.replace(path)
    return folder


if __name__=="__main__":
    for k in MODELS:
        download(k)
