# Dataset inputs

Download the **Facebook Large Page-Page Network** archive from:

https://archive.ics.uci.edu/dataset/527/facebook+large+page+page+network

Put these original files directly in this folder:

- `musae_facebook_edges.csv`
- `musae_facebook_target.csv`

The larger original project folder already contains these files and `edges_clean.csv` under `implementation/data/`. You can copy those three files here to reproduce the completed run.

`edges_clean.csv` is the canonical undirected edge list with self-loops removed. To prepare it from the downloaded edge CSV, run this from the project root after installing the requirements:

```bash
python -c "import pandas as pd, numpy as np; a=np.sort(pd.read_csv('data/musae_facebook_edges.csv').to_numpy(dtype=int),axis=1); a=np.unique(a[a[:,0]!=a[:,1]],axis=0); pd.DataFrame(a,columns=['id_1','id_2']).to_csv('data/edges_clean.csv',index=False)"
```

Before running the analysis, copy `edges_clean.csv` and `musae_facebook_target.csv` to Neo4j's configured import directory. Python reads local inputs from `data/`, while Neo4j `LOAD CSV` reads its own import directory.

The description-word features JSON is not required by this project's topology-based analysis. Dataset files are ignored by Git to keep this repository focused on the code and report.

Attribution: Rozemberczki, Allen and Sarkar (2019), *Multi-scale Attributed Node Embedding*. UCI DOI: https://doi.org/10.24432/C50900 . Dataset license: CC BY 4.0.
