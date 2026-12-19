"""Independent consistency checks; optional embedded GDS score-convention check."""
from pathlib import Path
import json, os
import numpy as np
import pandas as pd
import networkx as nx
ROOT=Path(__file__).resolve().parent
S=json.loads((ROOT/'results/summary.json').read_text(encoding='utf-8'))
N=pd.read_csv(ROOT/'results/node_metrics.csv')
E=pd.read_csv(ROOT/'data/edges_clean.csv')
assert len(N)==S['n'] and len(E)==S['m']
assert N.id.is_unique and not (E.id_1>=E.id_2).any()
assert N.degree.sum()==2*S['m']
assert N.triangles.sum()==3*S['triangles']
assert N.louvain.nunique()==S['communities']['louvain']['count']
assert N.lpa.nunique()==S['communities']['lpa']['count']
G=nx.from_pandas_edgelist(E,'id_1','id_2')
checks={'pages':len(N),'edges':len(E),'degree_sum':int(N.degree.sum()),'triangle_membership_sum':int(N.triangles.sum()),'ppr_networkx_top10_agreement':{}}
for seed in S['ppr']:
    personal={int(x):int(x==seed['seed']) for x in N.id}
    pr=nx.pagerank(G,alpha=.85,personalization=personal,max_iter=1000,tol=1e-13)
    top=sorted((x for x in pr if x!=seed['seed']),key=lambda x:(-pr[x],x))[:10]
    observed=[x['id'] for x in seed['top10']]
    assert top==observed,(top,observed)
    checks['ppr_networkx_top10_agreement'][str(seed['seed'])]=True
if os.environ.get('NEO4J_EMBEDDED_HOME'):
    import analyze
    analyze.OUT=ROOT/'results'; analyze.LOG=[]; analyze.LOG_NAME='score_convention_query_log.json'
    analyze.query("CALL gds.graph.project.cypher('bc_check','UNWIND range(0,2) AS id RETURN id','UNWIND [[0,1],[1,0],[1,2],[2,1]] AS p RETURN p[0] AS source,p[1] AS target') YIELD nodeCount RETURN nodeCount")
    rows=analyze.query("CALL gds.betweenness.stream('bc_check',{concurrency:1}) YIELD nodeId,score RETURN nodeId,score ORDER BY nodeId")
    assert sorted(x['score'] for x in rows)==[0.,0.,2.],rows
    checks['gds_three_node_path_raw_scores']=rows
    analyze.EMBEDDED.stdin.write('STOP\n');analyze.EMBEDDED.stdin.flush();analyze.EMBEDDED.wait(timeout=60)
(ROOT/'results/validation.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
print(json.dumps(checks,indent=2))
