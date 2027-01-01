"""Research-only MovieLens 100K adapter. Keep raw data outside archives."""
import io,json,zipfile
import requests
import pandas as pd
import numpy as np
from src.preprocessing.data import ROOT

URL="https://files.grouplens.org/datasets/movielens/ml-100k.zip"


def ratings():
    path=ROOT/".local"/"research"/"u.data"
    if not path.exists():
        r=requests.get(URL,timeout=90)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            body=z.read("ml-100k/u.data")
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(body)
    data=pd.read_csv(path,sep="\t",names=["user","movie","rating","timestamp"])
    if len(data)!=100000 or not data.rating.between(1,5).all():
        raise ValueError("Unexpected ratings file")
    return data.sort_values("timestamp")


def run():
    data=ratings()
    cut=data.timestamp.iloc[80000]
    train=data[data.timestamp<cut]
    test=data[data.timestamp>=cut]
    mu=train.rating.mean()
    def bias(ids,residual):
        g=residual.groupby(ids)
        return g.sum()/(g.count()+10)
    user=bias(train.user,train.rating-mu)
    movie=bias(train.movie,train.rating-mu-train.user.map(user))
    pred=mu+test.user.map(user).fillna(0)+test.movie.map(movie).fillna(0)
    out=dict(source=URL,cutoff=str(pd.to_datetime(cut,unit="s",utc=True)),training=len(train),
             testing=len(test),users=data.user.nunique(),movies=data.movie.nunique(),
             cold_user_rows=int((~test.user.isin(user.index)).sum()))
    for label,y in [("global_mean",mu),("regularized_bias",pred.clip(1,5))]:
        err=test.rating-y
        out[label]=dict(MAE=float(err.abs().mean()),RMSE=float(np.sqrt((err**2).mean())))
    (ROOT/"reports/phase_5_movielens.json").write_text(json.dumps(out,indent=2))
    print(out)


if __name__=="__main__":
    run()
