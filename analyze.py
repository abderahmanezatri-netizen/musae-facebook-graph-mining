"""Full MUSAE Facebook analysis. Run against a NEW, EMPTY Neo4j database.
Set NEO4J_HTTP, NEO4J_USER and NEO4J_PASSWORD. See README.md.
No graph is sampled for loading, centrality, communities or personalized PageRank.
"""
from pathlib import Path
import os, json, time, base64, urllib.request, hashlib, math, subprocess
from collections import Counter
import numpy as np
import pandas as pd
import networkx as nx
from scipy.sparse.csgraph import shortest_path
from scipy.special import comb
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; OUT=ROOT/'results'; FIG=ROOT/'figures'
OUT.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
URL=os.environ.get('NEO4J_HTTP','http://127.0.0.1:17474')+'/db/neo4j/tx/commit'
AUTH=base64.b64encode((os.environ.get('NEO4J_USER','neo4j')+':'+os.environ.get('NEO4J_PASSWORD','')).encode()).decode()
LOG=[]
LOG_NAME='query_log.json'
EMBEDDED=None
if os.environ.get('NEO4J_EMBEDDED_HOME'):
    home=Path(os.environ['NEO4J_EMBEDDED_HOME']).resolve()
    java=os.environ.get('JAVA_EXE','java')
    EMBEDDED=subprocess.Popen([java,'-Xms512m','-Xmx2g','--add-opens=java.base/java.nio=ALL-UNNAMED','--add-opens=java.base/java.io=ALL-UNNAMED','--add-opens=java.base/sun.nio.ch=ALL-UNNAMED','-cp',str(home/'lib'/'*')+os.pathsep+str(home/'plugins'/'*')+os.pathsep+str(ROOT),'EmbeddedRunner',str(home)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open(OUT/'embedded_stderr.log','w'),text=True,encoding='utf-8')
def query(q, **params):
    start=time.time()
    if EMBEDDED:
        EMBEDDED.stdin.write(json.dumps({'query':q,'parameters':params})+'\n'); EMBEDDED.stdin.flush()
        while True:
            line=EMBEDDED.stdout.readline()
            if not line: raise RuntimeError('Embedded Neo4j exited; see embedded_stderr.log')
            if line.startswith('RESULT:'):
                data=json.loads(line[7:]); break
        if 'error' in data: raise RuntimeError(data['error'])
        rows=data['rows']
    else:
        body=json.dumps({'statements':[{'statement':q,'parameters':params}]}).encode()
        req=urllib.request.Request(URL,body,{'Authorization':'Basic '+AUTH,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=1800) as r: data=json.load(r)
        if data['errors']: raise RuntimeError(data['errors'])
        result=data['results'][0]
        rows=[dict(zip(result['columns'],x['row'])) for x in result['data']]
    LOG.append({'query':q,'parameters':params,'seconds':round(time.time()-start,3),'rows':len(rows)})
    (OUT/LOG_NAME).write_text(json.dumps(LOG,indent=2),encoding='utf-8')
    print(q[:90],f'({len(rows)} rows, {time.time()-start:.1f}s)',flush=True)
    return rows

def ari(a,b):
    tab=pd.crosstab(pd.Series(a),pd.Series(b)).to_numpy()
    choose=lambda x: (x*(x-1)/2).sum()
    total=choose(np.array([len(a)])); x=choose(tab); y=choose(tab.sum(0)); z=choose(tab.sum(1))
    expected=y*z/total; upper=(y+z)/2
    return float((x-expected)/(upper-expected)) if upper!=expected else 1.
def nmi(a,b):
    tab=pd.crosstab(pd.Series(a),pd.Series(b)).to_numpy(); p=tab/tab.sum()
    pa=p.sum(1); pb=p.sum(0); denom=pa[:,None]*pb[None,:]; mask=p>0
    mi=np.sum(p[mask]*np.log(p[mask]/denom[mask])); ha=-np.sum(pa[pa>0]*np.log(pa[pa>0])); hb=-np.sum(pb[pb>0]*np.log(pb[pb>0]))
    return float(2*mi/(ha+hb)) if ha+hb else 1.
def saveplot(name):
    plt.tight_layout(); plt.savefig(FIG/(name+'.png'),dpi=180,bbox_inches='tight'); plt.savefig(FIG/(name+'.pdf'),bbox_inches='tight'); plt.close()

def main():
    nodes=pd.read_csv(DATA/'musae_facebook_target.csv',dtype={'facebook_id':str}).sort_values('id').reset_index(drop=True)
    raw=pd.read_csv(DATA/'musae_facebook_edges.csv'); n=len(nodes)
    assert nodes.id.is_unique and np.array_equal(nodes.id.to_numpy(),np.arange(n))
    known=set(nodes.id); ends=set(raw.to_numpy().ravel()); missing=ends-known
    assert not missing
    arr=np.sort(raw[['id_1','id_2']].to_numpy(dtype=int),axis=1)
    loops=int((arr[:,0]==arr[:,1]).sum()); nonloop=arr[arr[:,0]!=arr[:,1]]
    clean=np.unique(nonloop,axis=0); dup=len(nonloop)-len(clean)
    pd.DataFrame(clean,columns=['id_1','id_2']).to_csv(DATA/'edges_clean.csv',index=False)
    G=nx.Graph(); G.add_nodes_from(nodes.id); G.add_edges_from(clean)
    m=G.number_of_edges(); deg=dict(G.degree()); nodes['degree']=nodes.id.map(deg)
    summary={'seed':42,'n':n,'m':m,'raw_edges':len(raw),'self_loops_removed':loops,'duplicate_undirected_edges_removed':dup,'missing_endpoint_ids':len(missing),'duplicate_node_ids':int(nodes.id.duplicated().sum()),'missing_node_values':{c:int(nodes[c].isna().sum()) for c in ['id','facebook_id','page_name','page_type']},'isolates':nx.number_of_isolates(G),'density':nx.density(G),'mean_degree':2*m/n,'max_degree':max(deg.values()),'category_counts':nodes.page_type.value_counts().to_dict(),'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA.glob('musae*')}}
    (OUT/'audit.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    existing=query('MATCH (n) RETURN count(n) AS count')[0]['count']
    if existing and not os.environ.get('RESUME_PROJECT_DB'): raise RuntimeError('Use an EMPTY dedicated database; this script never deletes existing data.')
    if not existing:
        query('CREATE CONSTRAINT page_id_unique IF NOT EXISTS FOR (p:Page) REQUIRE p.id IS UNIQUE')
    # LOAD CSV executes inside Neo4j; only import files must be copied to its import directory.
        query("LOAD CSV WITH HEADERS FROM 'file:///musae_facebook_target.csv' AS row CREATE (:Page {id:toInteger(row.id), facebookId:row.facebook_id, name:row.page_name, category:row.page_type})")
        query("LOAD CSV WITH HEADERS FROM 'file:///edges_clean.csv' AS row MATCH (a:Page {id:toInteger(row.id_1)}), (b:Page {id:toInteger(row.id_2)}) CREATE (a)-[:MUTUAL_LIKE]->(b)")
    summary['neo4j_version']=query('CALL dbms.components() YIELD name,versions RETURN name,versions')
    summary['gds_version']=query('RETURN gds.version() AS version')[0]['version']
    summary['neo4j_audit']=query('MATCH (p:Page) WITH count(p) AS nodes MATCH ()-[r:MUTUAL_LIKE]->() RETURN nodes, count(r) AS edges')[0]
    summary['neo4j_self_loops']=query('MATCH (p:Page)-[r:MUTUAL_LIKE]->(p) RETURN count(r) AS count')[0]['count']
    summary['neo4j_duplicate_pairs']=query('MATCH (a:Page)-[r:MUTUAL_LIKE]->(b:Page) WITH a,b,count(r) AS c WHERE c>1 RETURN count(*) AS count')[0]['count']
    summary['neo4j_isolates']=query('MATCH (p:Page) WHERE NOT (p)-[:MUTUAL_LIKE]-() RETURN count(p) AS count')[0]['count']
    summary['neo4j_version']=query('CALL dbms.components() YIELD name, versions RETURN name, versions')
    summary['gds_version']=query('RETURN gds.version() AS version')[0]['version']
    query("CALL gds.graph.project('facebook','Page',{MUTUAL_LIKE:{orientation:'UNDIRECTED'}}) YIELD nodeCount, relationshipCount RETURN nodeCount, relationshipCount")
    degree=query("CALL gds.degree.stream('facebook') YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score")
    assert all(deg[r['id']]==r['score'] for r in degree)
    print('Computing exact betweenness on every node...',flush=True)
    bc=query("CALL gds.betweenness.stream('facebook',{concurrency:4}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id, score")
    nodes['betweenness_raw']=nodes.id.map({r['id']:r['score'] for r in bc})
    # GDS sums directed source-target pairs even on an undirected projection.
    nodes['betweenness_normalized']=nodes.betweenness_raw/((n-1)*(n-2))
    for method,config in [('louvain',"{concurrency:1,maxLevels:10,maxIterations:20,tolerance:0.0001}"),('labelPropagation',"{concurrency:1,maxIterations:100}")]:
        r=query(f"CALL gds.{method}.stream('facebook',{config}) YIELD nodeId,communityId RETURN gds.util.asNode(nodeId).id AS id,communityId")
        col='louvain' if method=='louvain' else 'lpa'; nodes[col]=nodes.id.map({x['id']:x['communityId'] for x in r})
    triangles=nx.triangles(G); nodes['triangles']=nodes.id.map(triangles); nodes['clustering']=nodes.id.map(nx.clustering(G))
    summary['triangles']=int(sum(triangles.values())//3); summary['mean_clustering']=float(nodes.clustering.mean()); summary['transitivity']=nx.transitivity(G)
    possible=n*(n-1)//2; p=m/possible
    summary['expected_triangles_gnm']=float(comb(n,3)*m*(m-1)*(m-2)/(possible*(possible-1)*(possible-2)))
    summary['expected_clustering_gnp']=p
    summary['triangle_ratio']=summary['triangles']/summary['expected_triangles_gnm']
    comps=sorted(nx.connected_components(G),key=len,reverse=True); summary['component_sizes']=[len(c) for c in comps]
    # Uniform sources in largest component; each distance to every other node is exact BFS.
    rng=np.random.default_rng(42); giant=sorted(comps[0]); sources=np.sort(rng.choice(giant,min(256,len(giant)),replace=False))
    A=nx.to_scipy_sparse_array(G,nodelist=range(n),format='csr',dtype=float)
    A.indices=A.indices.astype(np.int32); A.indptr=A.indptr.astype(np.int32)
    D=shortest_path(A,directed=False,unweighted=True,indices=sources)
    positive=D[np.isfinite(D)&(D>0)]; per_source=np.array([d[np.isfinite(d)&(d>0)].mean() for d in D])
    summary['distance']={'sources':sources.tolist(),'sample_size':len(sources),'mean':float(positive.mean()),'source_mean_standard_error':float(per_source.std(ddof=1)/np.sqrt(len(sources))),'sampled_eccentricity_max':int(positive.max()),'p90':float(np.quantile(positive,.9)),'method':'256 uniform sources, seed 42, exact unweighted BFS to all other reachable nodes; sampled maximum is a diameter lower bound'}
    # Same-n,m Erdos-Renyi reference, used only for path length comparison.
    R=nx.gnm_random_graph(n,m,seed=42); rgiant=max(nx.connected_components(R),key=len); ridx=sorted(rgiant); rsources=np.sort(rng.choice(ridx,256,replace=False))
    RA=nx.to_scipy_sparse_array(R,nodelist=range(n),format='csr',dtype=float); RA.indices=RA.indices.astype(np.int32); RA.indptr=RA.indptr.astype(np.int32)
    RD=shortest_path(RA,directed=False,unweighted=True,indices=rsources); vals=RD[np.isfinite(RD)&(RD>0)]
    summary['random_reference']={'seed':42,'mean_path':float(vals.mean()),'mean_clustering':nx.average_clustering(R),'largest_component':len(rgiant),'sources':rsources.tolist(),'note':'One G(n,m) realization, not a significance test; degree sequence is not preserved.'}
    summary['top_degree_share']=float(nodes.nlargest(10,'degree').degree.sum()/(2*m))
    cats=nodes.page_type.to_numpy(); catmap=nodes.set_index('id').page_type.to_dict()
    summary['same_category_edge_fraction']=float(sum(catmap[a]==catmap[b] for a,b in G.edges())/m)
    nx.set_node_attributes(G,catmap,'category'); summary['category_assortativity']=nx.attribute_assortativity_coefficient(G,'category')
    community_rows=[]; methods={}
    for col in ['louvain','lpa']:
        groups=[set(g.id) for _,g in nodes.groupby(col)]
        modularity=nx.community.modularity(G,groups)
        counts=nodes.groupby(col).size().sort_values(ascending=False)
        methods[col]={'count':len(groups),'modularity':modularity,'largest_sizes':counts.tolist(),'ari_categories':ari(nodes[col].to_numpy(),cats),'nmi_categories':nmi(nodes[col].to_numpy(),cats)}
        for rank,(cid,size) in enumerate(counts.items(),1):
            g=nodes[nodes[col]==cid]; vc=g.page_type.value_counts(); top=g.sort_values(['degree','id'],ascending=[False,True]).head(5)
            community_rows.append({'method':col,'rank':rank,'community_id':int(cid),'size':int(size),'dominant_category':vc.index[0],'purity':float(vc.iloc[0]/size),'categories':vc.to_dict(),'top_pages':top[['id','page_name','page_type','degree']].to_dict('records')})
    summary['communities']=methods; summary['ari_methods']=ari(nodes.louvain,nodes.lpa); summary['nmi_methods']=nmi(nodes.louvain,nodes.lpa)
    cmap=nodes.set_index('id').louvain.to_dict(); cross=[]; participation=[]
    for v in G:
        cc=Counter(cmap[u] for u in G[v]); k=deg[v]
        cross.append(sum(c for c_id,c in cc.items() if c_id!=cmap[v])/k if k else 0)
        participation.append(1-sum((c/k)**2 for c in cc.values()) if k else 0)
    nodes['external_neighbor_fraction']=cross; nodes['participation']=participation
    nodes.to_csv(OUT/'node_metrics.csv',index=False)
    for metric in ['degree','betweenness_raw']:
        nodes.sort_values([metric,'id'],ascending=[False,True]).head(10).to_csv(OUT/('top10_'+metric+'.csv'),index=False)
    topd=set(nodes.nlargest(10,'degree').id); topb=set(nodes.nlargest(10,'betweenness_raw').id)
    summary['top10_overlap']=len(topd&topb)
    overlap=pd.crosstab(nodes.louvain,nodes.lpa); overlap.to_csv(OUT/'community_overlap.csv')
    (OUT/'community_profiles.json').write_text(json.dumps(community_rows,indent=2,ensure_ascii=False),encoding='utf-8')
    # D2: three high-degree seeds from distinct largest Louvain groups, no category input.
    ppr=[]
    for profile in [c for c in community_rows if c['method']=='louvain'][:3]:
        seed=profile['top_pages'][0]['id']; cid=profile['community_id']
        rows=query("MATCH (s:Page {id:$seed}) CALL gds.pageRank.stream('facebook',{sourceNodes:[s],dampingFactor:0.85,maxIterations:200,tolerance:0.00000001,concurrency:1}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score ORDER BY score DESC",seed=seed)
        ranks=pd.DataFrame(rows); ranks=ranks[ranks.id!=seed].head(10).merge(nodes,on='id')
        ranks.to_csv(OUT/f'ppr_seed_{seed}.csv',index=False)
        ppr.append({'seed':seed,'seed_name':nodes.loc[nodes.id==seed,'page_name'].iloc[0],'seed_category':catmap[seed],'seed_community':cid,'same_community_top10':int((ranks.louvain==cid).sum()),'same_category_top10':int((ranks.page_type==catmap[seed]).sum()),'already_adjacent_top10':int(sum(G.has_edge(seed,int(x)) for x in ranks.id)),'top10':ranks[['id','page_name','page_type','degree','score','louvain']].to_dict('records')})
    summary['ppr']=ppr
    summary['versions']={x.__name__:x.__version__ for x in [np,pd,nx,matplotlib]}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.labelcolor':'#26354b','text.color':'#14243a','figure.facecolor':'white'})
    freq=nodes.degree.value_counts().sort_index(); plt.figure(figsize=(8,4.5)); plt.loglog(freq.index,freq.values,'o',ms=4,color='#087e8b',alpha=.7); plt.xlabel('Degree k (log scale)'); plt.ylabel('Number of pages (log scale)'); plt.title('Degree distribution: many small pages, a long tail'); saveplot('degree_distribution')
    plt.figure(figsize=(8,4.5)); plt.hist(positive,bins=np.arange(.5,positive.max()+1.5),color='#087e8b',rwidth=.85); plt.xlabel('Shortest path length'); plt.ylabel('Sampled source-target pairs'); plt.title('Distances from 256 uniformly sampled sources'); saveplot('distances')
    plt.figure(figsize=(8,4.5))
    for col,c in [('louvain','#087e8b'),('lpa','#d97638')]:
        sizes=methods[col]['largest_sizes']; plt.plot(range(1,len(sizes)+1),sizes,'o-',ms=3,label=col.upper(),color=c)
    plt.yscale('log'); plt.xlabel('Community rank by size'); plt.ylabel('Number of pages (log scale)'); plt.legend(); plt.title('Community size distributions'); saveplot('community_sizes')
    topc=nodes.louvain.value_counts().head(5).index; comp=pd.crosstab(nodes.louvain,nodes.page_type).reindex(topc); comp.index=[f'C{int(x)}' for x in topc]
    comp.plot.bar(stacked=True,figsize=(9,5),color=['#087e8b','#d97638','#5678ba','#8c699f']); plt.ylabel('Pages'); plt.xlabel('Five largest Louvain communities'); plt.xticks(rotation=0); plt.legend(title='Page category',bbox_to_anchor=(1.02,1),loc='upper left'); saveplot('community_composition')
    # Top-five overlap is exact counts; labels are arbitrary identifiers.
    rows=nodes.louvain.value_counts().head(5).index; cols=nodes.lpa.value_counts().head(5).index
    heat=overlap.reindex(index=rows,columns=cols,fill_value=0)
    fig,ax=plt.subplots(figsize=(7,5)); im=ax.imshow(heat,cmap='Blues'); ax.set_xticks(range(5),[str(x) for x in cols]); ax.set_yticks(range(5),[str(x) for x in rows]); ax.set_xlabel('LPA community ID'); ax.set_ylabel('Louvain community ID')
    for i in range(5):
        for j in range(5): ax.text(j,i,str(heat.iloc[i,j]),ha='center',va='center',color='white' if heat.iloc[i,j]>heat.to_numpy().max()/2 else '#14243a')
    fig.colorbar(im,ax=ax,label='Shared pages'); ax.set_title('Overlap of the five largest communities'); saveplot('community_overlap')
    print(json.dumps({k:summary[k] for k in ['n','m','self_loops_removed','duplicate_undirected_edges_removed','triangles','mean_clustering','communities','top10_overlap']},indent=2),flush=True)
    if EMBEDDED:
        EMBEDDED.stdin.write('STOP\n'); EMBEDDED.stdin.flush(); EMBEDDED.wait(timeout=60)

if __name__=='__main__': main()
