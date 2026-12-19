"""Build the required report and PDF slides from computed results only."""
from pathlib import Path
import json, textwrap, math, re, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, Circle
from PIL import Image, ImageOps, ImageDraw
from matplotlib.font_manager import FontProperties

ROOT=Path(__file__).resolve().parent; DEST=ROOT.parent; RES=ROOT/'results'; FIG=ROOT/'figures'
PRE=ROOT.parents[2]/'tmp'/'previews'; PRE.mkdir(parents=True,exist_ok=True)
S=json.loads((RES/'summary.json').read_text(encoding='utf-8'))
N=pd.read_csv(RES/'node_metrics.csv'); C=json.loads((RES/'community_profiles.json').read_text(encoding='utf-8'))
LC=[x for x in C if x['method']=='louvain'][:5]
TOPD=N.sort_values(['degree','id'],ascending=[False,True]).head(10)
TOPB=N.sort_values(['betweenness_raw','id'],ascending=[False,True]).head(10)
NAVY='#14243a'; TEAL='#087e8b'; GRAY='#526176'; ORANGE='#c8672b'
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'font.size':11})

def clean(x):
    return str(x).replace('\u2011','-').replace('\u2013','-').replace('\u2014',': ').replace('\u2019',"'").replace('\u00a0',' ')
def pct(x): return f'{100*x:.1f}%'
def short(x,k=36): return x if len(x)<=k else x[:k-1]+'...'
def wrapped(fig,text,maxpt,size,weight='normal',char_limit=10000):
    renderer=fig.canvas.get_renderer(); prop=FontProperties(family='DejaVu Sans',size=size,weight=weight)
    maxpx=maxpt*fig.dpi/72
    def length(s):return renderer.get_text_width_height_descent(s,prop,False)[0]
    out=[]
    for part in clean(text).split('\n'):
        current=''
        for word in part.split():
            trial=(current+' '+word).strip()
            if current and (length(trial)>maxpx or len(trial)>char_limit):out.append(current);current=''
            if length(word)>maxpx:
                for ch in word:
                    if current and length(current+ch)>maxpx:out.append(current);current=''
                    current+=ch
            else:current=(current+' '+word).strip()
        out.append(current)
    return out

def para(fig,text,x,y,width=94,size=11.3,color=NAVY,weight='normal',line=1.45):
    lines=[]
    right=.925 if fig.get_figwidth()<10 else .955
    lines=wrapped(fig,text,(right-x)*fig.get_figwidth()*72,size,weight,width)
    fig.text(x,y,'\n'.join(lines),ha='left',va='top',fontsize=size,color=color,weight=weight,linespacing=line)
    return y-len(lines)*size*line/(fig.get_figheight()*72)-.012

class Report:
 def __init__(self): self.pdf=PdfPages(DEST/'Report.pdf'); self.i=0; self.fig=None
 def page(self,title,tag):
    if self.fig is not None:self.save()
    self.title=title;self.tag=tag
    self.i+=1; self.fig=plt.figure(figsize=(8.27,11.69),facecolor='white')
    self.fig.text(.075,.953,tag.upper(),fontsize=10,color=TEAL,weight='bold')
    self.y=para(self.fig,title,.075,.918,width=48,size=23,weight='bold',line=1.16)-.022
    self.fig.text(.075,.037,'MUSAE Facebook  /  Graph Mining Project',fontsize=8,color=GRAY)
    self.fig.text(.925,.037,str(self.i),ha='right',fontsize=8,color=GRAY)
 def ensure(self,height):
    if self.y-height<.07:self.page(self.title.replace(' (continued)','')+' (continued)',self.tag)
 def p(self,text):
    count=len(wrapped(self.fig,text,.85*8.27*72,10.5))
    self.ensure(count*10.5*1.30/(11.69*72)+.012)
    self.y=para(self.fig,text,.075,self.y,width=10000,size=10.5,line=1.30)
 def h(self,text): self.ensure(.09);self.y-=.007; self.y=para(self.fig,text,.075,self.y,width=10000,size=12.5,weight='bold',color=TEAL,line=1.25)
 def code(self,text):
    lines=[]
    for l in text.split('\n'): lines.extend(textwrap.wrap(l,88,break_long_words=False,subsequent_indent='  ') or [''])
    self.ensure(len(lines)*8.1*1.4/(11.69*72)+.027)
    self.fig.text(.075,self.y,'\n'.join(lines),fontfamily='DejaVu Sans Mono',fontsize=8.1,va='top',color=NAVY,linespacing=1.4)
    self.y-=len(lines)*8.1*1.4/(11.69*72)+.027
 def table(self,headers,rows,widths=None,size=9.5):
    widths=widths or [1/len(headers)]*len(headers)
    # Native vector text tables, with row heights that account for wrapping.
    rows=[[clean(v) for v in row] for row in rows]
    fontpt=size; fh=11.69*72
    def wraprow(row):return ['\n'.join(wrapped(self.fig,c,.85*w*8.27*72-10,size)) for c,w in zip(row,widths)]
    allrows=[wraprow(headers)]+[wraprow(r) for r in rows]
    self.ensure(sum((max(v.count('\n')+1 for v in row)*fontpt*1.35+10)/fh for row in allrows)+.022)
    for idx,row in enumerate(allrows):
        height=(max(v.count('\n')+1 for v in row)*fontpt*1.35+10)/fh
        x=.075
        for w,cell in zip(widths,row):
            self.fig.text(x+.007,self.y-.005,cell,fontsize=size,color='white' if idx==0 else NAVY,weight='bold' if idx==0 else 'normal',va='top',linespacing=1.3)
            x+=w*.85
        if idx==0:
            self.fig.patches.append(plt.Rectangle((.075,self.y-height+.002),.85,height,transform=self.fig.transFigure,facecolor=TEAL,zorder=-1))
        else:
            self.fig.lines.append(plt.Line2D([.075,.925],[self.y-height+.002]*2,transform=self.fig.transFigure,color='#dce4e9',lw=.6))
        self.y-=height
    self.y-=.022
 def image(self,name,height=.28):
    self.ensure(height+.018)
    ax=self.fig.add_axes([.075,self.y-height,.85,height]); ax.imshow(Image.open(FIG/(name+'.png'))); ax.axis('off'); self.y-=height+.018
 def save(self):
    if self.y<.065:raise RuntimeError(f'Report page {self.i} overflows: {self.y}')
    self.pdf.savefig(self.fig); self.fig.savefig(PRE/f'report-{self.i:02}.png',dpi=110); plt.close(self.fig); self.fig=None
 def close(self):
    if self.fig is not None:self.save()
    self.pdf.close()

MAINQ='Do Facebook page communities follow the four page categories, and which pages connect those communities?'

def schema():
    # Preserve the actual user-supplied arrows.app PNG export without redrawing it.
    exported=FIG/'schema_arrows_export.png'
    if not exported.is_file():
        raise FileNotFoundError('Missing arrows.app export: '+str(exported))
    shutil.copyfile(exported,FIG/'schema.png')

def report():
 r=Report(); r.page('Facebook pages: structure, communities and bridges','Data Mining Labs  /  UIR')
 r.p('Graph Mining Project: Mining a Real Network\nDataset: musae-facebook (Facebook Large Page-Page Network).\nExtension selected: D2, node similarity through personalized PageRank.')
 r.h('Q1. Research question'); r.p(MAINQ)
 r.p('This matters because categories describe the purpose of a page, whereas mutual likes reveal relationships. Communities may expose more specific social or geographic groupings, and bridge pages may connect audiences that category labels alone would separate.')
 r.h('Answer in brief')
 r.p(f"The cleaned graph has {S['n']:,} pages and {S['m']:,} relationships. Louvain finds {S['communities']['louvain']['count']} communities with modularity {S['communities']['louvain']['modularity']:.3f}. The category agreement is NMI {S['communities']['louvain']['nmi_categories']:.3f}, so the four labels do not fully describe the detected structure. Degree and betweenness share {S['top10_overlap']}/10 top pages, showing that local reach and brokerage overlap only partly.")
 r.h('Scope and evidence')
 r.p('All pages and all non-self relationships are retained. Neo4j Cypher loads the graph and GDS runs degree, exact betweenness, Louvain, Label Propagation and personalized PageRank. Python computes plots, distances and partition comparisons. Every numeric claim below is derived from the supplied archive; query logs and result tables accompany the implementation.')
 r.p('The source is a November 2017 snapshot of verified pages in four selected categories [1,2]. It represents page-to-page mutual likes, not friendships between people. Conclusions concern this snapshot rather than current Facebook activity.')
 r.h('Report map')
 r.p('Part A: Q1-Q3. Part B: Q4-Q7. Part C: Q8-Q11. Part D: D2. Part E: Q12. The final appendix explains how to reproduce the queries and results.')

 r.page('Graph model and schema','Part A  /  Q2')
 r.image('schema',.235)
 r.p('Diagram exported directly from arrows.app. The editable model is schema.arrows.json. The two circles are instances of the same Page label. A single stored arrow represents a mutual-like pair; its storage direction follows the ordered IDs and has no social meaning. GDS projects it as UNDIRECTED.')
 r.table(['Element','Meaning and properties'],[['Page node','One official page. id is a unique Integer; facebookId, name and category are Strings.'],['MUTUAL_LIKE','Unweighted mutual-like relationship between two different pages. No source edge attributes or timestamps.'],['Category','One of government, company, politician or tvshow. Used for interpretation after detection, never as input to Louvain/LPA.'],['Word features','4,714 possible description-word indices in the source JSON [2]. Not loaded: D2 uses topology only. Raw features are retained with the data.']],[.22,.78])
 r.h('What a single table would lose')
 r.p('A single edge table can preserve connectivity if both endpoint IDs and all node records are retained. What becomes awkward is representing pages with no links, avoiding repeated page attributes, and querying paths or neighborhoods without repeated joins. A page-only table would lose the actual relationships. The graph model makes connectivity explicit without duplicating page properties.')
 r.p('Source caution: the bundled README says "Binary-labeled", but the target CSV contains four categories. We use the actual CSV labels and the four-category description [1,2]. Names containing question marks are preserved as supplied, rather than guessed or repaired.')

 r.page('Loading and data quality','Part A  /  Q3')
 r.table(['Check','Input / outcome','Decision'],[['Node rows',f"{S['n']:,}; unique IDs; no missing fields",'Retain all pages'],['Edge rows',f"{S['raw_edges']:,}",'Canonicalize endpoint order'],['Self-loops',str(S['self_loops_removed']),'Remove before analysis'],['Duplicate undirected pairs',str(S['duplicate_undirected_edges_removed']),'None to remove'],['Unknown endpoints','0','All relationships resolve'],['Isolated nodes after cleaning',str(S['isolates']),'None'],['Final graph',f"{S['n']:,} nodes, {S['m']:,} edges",'No node sampling']],[.30,.40,.30])
 r.p('Self-likes do not describe connections between distinct pages. Removing 179 loops avoids inflating degree and affects triangle/clustering conventions. It removes 0.105% of source rows and leaves every page in the analysis. There are no additional filters.')
 r.h('Executed loading pattern')
 r.code("CREATE CONSTRAINT page_id_unique IF NOT EXISTS\nFOR (p:Page) REQUIRE p.id IS UNIQUE;\nLOAD CSV WITH HEADERS\nFROM 'file:///musae_facebook_target.csv' AS row\nCREATE (:Page {id:toInteger(row.id), facebookId:row.facebook_id,\n name:row.page_name, category:row.page_type});\nLOAD CSV WITH HEADERS FROM 'file:///edges_clean.csv' AS row\nMATCH (a:Page {id:toInteger(row.id_1)}),\n      (b:Page {id:toInteger(row.id_2)})\nCREATE (a)-[:MUTUAL_LIKE]->(b);")
 r.p(f"Neo4j independently confirms {S['neo4j_audit']['nodes']:,} nodes and {S['neo4j_audit']['edges']:,} stored edges, zero loops, zero duplicate pairs and zero isolates. The undirected GDS projection has {2*S['m']:,} adjacency entries, which are not additional mutual-like pairs.")

 r.page('Degree and hubs','Part B  /  Q4')
 r.image('degree_distribution',.235)
 r.p(f"Mean degree = 2m/n = {S['mean_degree']:.3f}; maximum = {S['max_degree']}. The tail is uneven: the maximum is {S['max_degree']/S['mean_degree']:.1f} times the mean. The ten largest degrees account for {pct(S['top_degree_share'])} of all edge endpoints. Hubs exist, but ten pages do not hold most connections. A log-log plot alone does not establish a power law.")
 r.table(['Rank','ID','Page name','Category','Degree'],[[i+1,int(x.id),x.page_name,x.page_type,int(x.degree)] for i,x in enumerate(TOPD.itertuples())],[.07,.10,.49,.21,.13],size=9.2)
 r.p('Degree counts distinct immediate neighbors in the cleaned undirected graph. A high value means broad direct connectivity, not audience size, causal influence or current popularity.')

 d=S['distance']; rr=S['random_reference']
 r.page('Connectedness and distances','Part B  /  Q5')
 r.p(f"There are {len(S['component_sizes'])} connected components. The largest contains {max(S['component_sizes']):,} pages ({pct(max(S['component_sizes'])/S['n'])}). A path therefore exists between every pair of pages in this dataset.")
 r.image('distances',.28)
 r.table(['Quantity','Result'],[['Sample design','256 uniformly chosen source pages, without replacement, NumPy seed 42'],['Shortest paths',f"Exact BFS from each source to all {S['n']-1:,} other pages"],['Estimated mean distance',f"{d['mean']:.3f} hops"],['Source-based standard error',f"{d['source_mean_standard_error']:.3f} hops"],['90th percentile',f"{d['p90']:.0f} hops in the source-target sample"],['Maximum observed distance',f"{d['sampled_eccentricity_max']} hops; lower bound on diameter, not an exact diameter"]],[.39,.61])
 r.h('Is it a small world?')
 r.p(f"A G(n,m) random reference with the same n and m has sampled mean distance {rr['mean_path']:.3f}, compared with {d['mean']:.3f} here. Local clustering is far higher than random (Q6). This supports a qualified small-world description: short routes coexist with strong local cohesion. The real graph is still {d['mean']/rr['mean_path']:.2f} times farther apart than this random reference.")
 r.p('Only distances are sampled. All source IDs are recorded. Pairs sharing a source are dependent, so uncertainty is summarized across source means, not across millions of pairs. One random graph is a descriptive baseline, not a significance test or a degree-preserving null model.')

 r.page('Triangles and local cohesion','Part B  /  Q6')
 r.table(['Measure','Observed result','Interpretation'],[['Distinct triangles',f"{S['triangles']:,}",'Many triples of mutually connected pages'],['Average local clustering',f"{S['mean_clustering']:.6f}",'Unweighted mean of page-level neighbor closure'],['Global transitivity',f"{S['transitivity']:.6f}",'Closed triplets divided by all triplets'],['Expected triangles in G(n,m)',f"{S['expected_triangles_gnm']:.2f}",'Uniform random placement of the same edge count'],['Observed / expected triangles',f"{S['triangle_ratio']:.1f} times",'Much greater closure than uniform randomness'],['Random reference clustering',f"{rr['mean_clustering']:.6f}",'One same-n,m random realization']],[.34,.23,.43])
 r.h('Definitions and calculation')
 r.p('For a page v with degree k(v), local clustering is 2t(v) / [k(v)(k(v)-1)], where t(v) is the number of triangles containing v. Pages with degree below 2 receive zero. Summing t(v) across pages and dividing by 3 counts each distinct triangle once. Average local clustering weights every page equally; transitivity weights high-degree triplets more strongly.')
 r.p('Let M = n(n-1)/2 be the number of possible edges. In a uniform fixed-edge random graph G(n,m), the expected triangle count is C(n,3) m(m-1)(m-2) / [M(M-1)(M-2)]. This is the exact same-n,m expectation rather than a simulation estimate. The approximate G(n,p) closure baseline is p = m/M.')
 r.h('Meaning for the network')
 r.p(f"Average clustering is {S['mean_clustering']/S['density']:.0f} times the density baseline {S['density']:.6f}. Pages tend to link within overlapping circles rather than choose neighbors uniformly. This is consistent with institutional or topical neighborhoods and motivates community detection. The comparison does not isolate the effects of the degree distribution, geography or category, so it is not evidence of a causal mechanism.")

 r.page('Betweenness and brokerage','Part B  /  Q7')
 r.p('GDS exact betweenness uses all shortest paths on the full undirected projection. A page scores highly when many shortest paths between other pages pass through it. This is a structural brokerage measure, not a claim that information actually travels along shortest paths.')
 r.table(['Rank','ID','Page name','Degree','BC (raw)'],[[i+1,int(x.id),x.page_name,int(x.degree),f'{x.betweenness_raw:,.0f}'] for i,x in enumerate(TOPB.itertuples())],[.07,.10,.48,.12,.23],size=9.3)
 overlap=sorted(set(TOPD.id)&set(TOPB.id)); names=', '.join(N.set_index('id').loc[overlap].page_name)
 r.p(f"Overlap with the ten highest degrees: {S['top10_overlap']}/10. Shared pages: {names}. High-degree pages have many direct links, whereas high-betweenness pages connect regions of the network. The lists differ because many local links can be redundant inside a dense community.")
 r.h('Score conventions')
 r.p('The table preserves raw GDS scores for reproducibility. GDS counts ordered source-target pairs on this undirected projection. node_metrics.csv also includes normalized betweenness, raw / [(n-1)(n-2)]. A three-node undirected path check verifies a raw score of 2 at the middle node, corresponding to normalized value 1. Ties are ordered by page ID.')
 r.p('A brokerage role must be checked against actual community boundaries. Q11 therefore adds the external-neighbor fraction and participation across Louvain groups, instead of assuming that every high-betweenness page bridges communities.')

 r.page('Community detection with GDS','Part C  /  Q8')
 r.code("CALL gds.graph.project('facebook','Page',\n {MUTUAL_LIKE:{orientation:'UNDIRECTED'}});\nCALL gds.louvain.stream('facebook',\n {concurrency:1,maxLevels:10,maxIterations:20,tolerance:0.0001})\nYIELD nodeId,communityId;\nCALL gds.labelPropagation.stream('facebook',\n {concurrency:1,maxIterations:100})\nYIELD nodeId,communityId;")
 r.table(['Method','Communities','Modularity Q','Largest five sizes'],[[name,S['communities'][key]['count'],f"{S['communities'][key]['modularity']:.4f}",', '.join(map(str,S['communities'][key]['largest_sizes'][:5]))] for name,key in [('Louvain','louvain'),('Label Propagation','lpa')]],[.22,.17,.18,.43])
 r.image('community_sizes',.255)
 r.p('Louvain searches for a partition that improves modularity. Label Propagation repeatedly adopts common neighboring labels and does not optimize modularity directly [3,4]. We use one thread for consistent traversal order. Louvain uses its supported default initialization; this GDS version does not accept a randomSeed parameter. Labels are not supplied to either method.')
 r.p('Modularity is computed independently in Python for both returned partitions using the same cleaned unweighted graph: Q = sum over communities of [internal_edges/m - (community_degree_sum/(2m))^2]. Higher Q means stronger within-group concentration relative to this degree-based null. It is not a probability that a partition is correct.')

 r.page('Do the methods agree?','Part C  /  Q9')
 r.image('community_overlap',.32)
 r.p(f"Across all nodes, adjusted Rand index (ARI) = {S['ari_methods']:.4f} and normalized mutual information (NMI, arithmetic normalization) = {S['nmi_methods']:.4f}. ARI is adjusted for chance pair agreement; NMI measures shared partition information. A value of 1 means identical partitions up to relabeling. IDs such as C123 do not have meaning outside this run.")
 matches=[]
 tab=pd.crosstab(N.louvain,N.lpa)
 for c in LC:
    row=tab.loc[c['community_id']]; best=int(row.idxmax()); shared=int(row.max())
    matches.append([f"C{c['community_id']}",c['size'],f'C{best}',shared,pct(shared/c['size'])])
 r.table(['Louvain group','Size','Best LPA group','Shared','Louvain coverage'],matches,[.23,.13,.25,.13,.26])
 r.p('The heatmap shows exact overlap among each method\'s five largest groups. The table searches all LPA groups, so it also catches matches outside the plotted subset. Coverage is directional and is not a one-to-one matching or Jaccard score.')
 r.p('The methods do not recover the same main groups uniformly. The military group has 91.6% coverage in one LPA group, but the largest commercial-media group has only 17.4%. LPA yields many more small groups in this run. Local label updates and global modularity use different decision rules. Both depend on ordering and stopping settings, and neither supplies ground-truth communities.')

 r.page('The five largest Louvain communities','Part C  /  Q10')
 r.image('community_composition',.27)
 profiles=[]
 for c in LC:
    profiles.append([f"C{c['community_id']}",c['size'],c['dominant_category'],pct(c['purity']),'; '.join(p['page_name'] for p in c['top_pages'][:2])])
 r.table(['Group','Pages','Dominant type','Share','Example hub pages'],profiles,[.12,.12,.23,.12,.41],size=9.4)
 r.p('The examples are the highest-degree pages inside each group, not random samples. Dominant-type share is a descriptive purity measure, not a classification accuracy. These groups were found using relationships only; the categories were added afterwards to interpret them.')
 r.h('Agreement with the four labels')
 r.table(['Partition','ARI vs categories','NMI vs categories'],[[name,f"{S['communities'][key]['ari_categories']:.4f}",f"{S['communities'][key]['nmi_categories']:.4f}"] for name,key in [('Louvain','louvain'),('Label Propagation','lpa')]],[.38,.31,.31])
 r.p('The four labels are reference page types, not a definitive partition of social communities. Several separate communities can all contain government pages, for example. Accordingly, these scores quantify correspondence with the labels, not whether the communities are true or false. The next page names each largest group using its observed members.')

 r.page('Community identities and caveats','Part C  /  Q10 continued')
 for c in LC:
    label=community_name(c)
    r.h(f"C{c['community_id']}: {label}")
    counts=', '.join(f'{k}: {v:,}' for k,v in c['categories'].items())
    r.p(f"{c['size']:,} pages. Composition: {counts}. Example pages: "+'; '.join(x['page_name'] for x in c['top_pages'][:3])+'.')
    r.p(community_interpretation(c))

 r.page('Pages between communities','Part C  /  Q11')
 bridges=bridge_rows()
 r.table(['Page (ID)','Degree','External neighbors','Participation','BC rank'],[[f'{x.page_name} ({int(x.id)})',int(x.degree),pct(x.external_neighbor_fraction),f'{x.participation:.3f}',int(x.bc_rank)] for x in bridges.itertuples()],[.43,.10,.19,.17,.11],size=9.8)
 r.p('External-neighbor fraction is the share of a page\'s neighbors assigned to other Louvain groups. Participation is 1 - sum over groups of (neighbors_in_group / degree)^2. It is near zero when links are concentrated in one group and larger when links span groups. We select five high-betweenness pages with at least 20% external neighbors, ranked by betweenness.')
 for x in bridges.itertuples():
    r.p(f"{x.page_name}: {pct(x.external_neighbor_fraction)} of {int(x.degree)} neighbors lie outside its assigned community. Together with betweenness rank {int(x.bc_rank)}, this supports a boundary-spanning role rather than simply a local hub role.")
 r.h('Why these pages matter')
 r.p('They are plausible starting points for studying cross-community discovery or institutional connections. Their removal could disrupt some short routes, but resilience would require a separate removal experiment. The analysis does not establish information diffusion, strategic coordination or suspicious behavior. Community boundaries depend on the chosen partition, and shortest paths ignore link strength.')

 r.page('Personalized PageRank as node similarity','Part D  /  D2')
 r.p('We choose the highest-degree page from each of the three largest Louvain groups. This makes the seeds structurally visible and distinct while avoiding a category-based selection. Each seed receives restart probability 0.15. The walk follows undirected mutual-like edges with probability 0.85 [5].')
 r.p('The stationary score satisfies pi = 0.15 e(seed) + 0.85 P-transpose pi, where P is the row-normalized adjacency matrix. GDS runs up to 200 iterations with tolerance 1e-8 and concurrency 1. We exclude the seed itself and examine the ten highest-scoring other pages. Scores are structural proximity, not semantic similarity.')
 r.code("MATCH (s:Page {id:$seed})\nCALL gds.pageRank.stream('facebook',\n {sourceNodes:[s],dampingFactor:0.85,maxIterations:200,\n  tolerance:0.00000001,concurrency:1})\nYIELD nodeId,score\nRETURN gds.util.asNode(nodeId).id AS id,score\nORDER BY score DESC;")
 r.table(['Seed page','Community','Same group / 10','Same type / 10','Existing neighbors / 10'],[[p['seed_name'],f"C{p['seed_community']}",p['same_community_top10'],p['same_category_top10'],p['already_adjacent_top10']] for p in S['ppr']],[.41,.15,.15,.14,.15],size=9.6)
 r.p('The following three pages list all ten results for each seed, with page IDs and scores. Same-community proportions directly test whether the local walk stays within the structural group. Same-type proportions provide a different check using the reference labels.')
 r.h('Use case and limitation')
 r.p('A related-page discovery tool could use these scores to rank candidate pages, then exclude already linked pages and apply a relevance check. Our unfiltered top ten are an analysis of proximity, not a validated recommendation list. The seeds are hubs and are not representative of all pages; high-degree nodes may be favored, and shared structure does not prove shared meaning.')

 for p in S['ppr']:
    r.page(p['seed_name'],'Part D  /  D2 results')
    r.p(f"Seed ID {p['seed']}, category {p['seed_category']}, Louvain group C{p['seed_community']}. Excludes the seed itself. Restart probability 0.15.")
    r.table(['Rank','Page (ID)','Category','Score','Same group'],[[i+1,f"{x['page_name']} ({x['id']})",x['page_type'],f"{x['score']:.6f}",'Yes' if x['louvain']==p['seed_community'] else 'No'] for i,x in enumerate(p['top10'])],[.07,.48,.19,.14,.12],size=9.6)
    r.p(f"Interpretation: {p['same_community_top10']}/10 results are in the seed's Louvain community and {p['same_category_top10']}/10 share its category. {p['already_adjacent_top10']}/10 are already immediate neighbors. This distinguishes community locality from page-type similarity and shows how much the ranking repeats known links.")
    r.p('Limitation: these ten ranks are local to one chosen seed and one restart setting. They are not a held-out prediction evaluation, and ties or very small score differences should not be overinterpreted.')

 r.page('Answers and additional insights','Part E  /  Q12')
 r.h('Main question'); r.p(MAINQ)
 r.p(f"Answer: {pct(S['same_category_edge_fraction'])} of links join pages of the same type, so categories matter. Communities also capture structure beyond those types. Louvain finds {S['communities']['louvain']['count']} groups (Q={S['communities']['louvain']['modularity']:.3f}), with category NMI {S['communities']['louvain']['nmi_categories']:.3f}. The named groups in Q10 and the external links in Q11 show how page identities and bridges add context. Limitation: categories are broad reference labels, and detected partitions depend on the method.")
 for question,evidence,answer,limitation in insights():
    r.h(question); r.p('Evidence: '+evidence+' Answer: '+answer+' Limitation: '+limitation)

 r.page('Reproduction and query explanations','Appendix  /  Implementation')
 r.p(f"Executed engine: Neo4j Community {S['neo4j_version'][0]['versions'][0]} with GDS {S['gds_version']}. Java 21. Python package versions: "+', '.join(f'{k} {v}' for k,v in S['versions'].items())+'.')
 r.p('The run used embedded Neo4j Community with its actual GDS plugin, because local server sockets are restricted in this workspace. This executes Cypher inside Neo4j, not a Python substitute. The included implementation also supports a normal Neo4j HTTP endpoint. It does not change an existing user database.')
 r.table(['Files','Purpose'],[['analyze.py','Audits the source, loads via Cypher, calls GDS, writes metrics and figures.'],['queries.cypher and query_log.json','Readable executed queries and recorded timings.'],['node_metrics.csv','All 22,470 pages: degrees, exact betweenness, triangles, clustering, communities and boundary measures.'],['community_profiles.json','Every community size, composition and top page names.'],['summary.json and ppr_seed_*.csv','Computed summary, selected distance sources and complete D2 top-ten tables.'],['data/','Original CSV/JSON files, citation text and canonical loop-free edge list.'],['schema.arrows.json','Editable schema for arrows.app; diagram uses the same model.']],[.39,.61],size=9.5)
 r.h('Explain the core queries')
 r.p('The unique constraint makes page IDs unambiguous. LOAD CSV creates one node per page and matches the two endpoints before creating each stored edge. The UNDIRECTED projection creates both adjacency orientations for analysis. stream returns results without overwriting page properties. gds.util.asNode maps algorithm node IDs back to the stable page IDs used in the CSV.')
 r.p('The README gives the exact run order, dependency versions and settings. Reruns should use a new empty database. Louvain and LPA IDs may differ across software versions or database insertion orders. Compare memberships or aggregate metrics, rather than assuming a community ID is a stable label.')

 r.page('Sources and result limitations','References')
 refs=[('[1] Dataset description','Rozemberczki, B., Allen, C., and Sarkar, R. (2019). Multi-scale Attributed Node Embedding. arXiv:1909.13021. SNAP dataset description: https://snap.stanford.edu/data/facebook-large-page-page-network.html'),('[2] Data archive','Facebook Large Page-Page Network (2020). UCI Machine Learning Repository. DOI: 10.24432/C50900. https://archive.ics.uci.edu/dataset/527/facebook+large+page+page+network . CC BY 4.0. Archive supplied in the workspace; original files and attribution retained.'),('[3] Louvain','Neo4j Graph Data Science Manual. Louvain. https://neo4j.com/docs/graph-data-science/current/algorithms/louvain/'),('[4] Label Propagation','Neo4j Graph Data Science Manual. Label Propagation. https://neo4j.com/docs/graph-data-science/current/algorithms/label-propagation/'),('[5] Personalized PageRank','Neo4j Graph Data Science Manual. PageRank. https://neo4j.com/docs/graph-data-science/current/algorithms/page-rank/')]
 for title,body in refs:r.h(title);r.p(body)
 r.h('Limits of the evidence')
 r.p('This is a static, selected four-category network from 2017. Mutual likes are unweighted. Geography and language interpretations come from page names, not verified location attributes. No causal or contemporary behavioral claims are made. Distances use sampled sources; centrality and communities use the complete cleaned graph. The random reference preserves n and m, not degrees. No train/test evaluation is claimed for D2.')
 r.p('All computed results refer to the loop-free graph. Published source counts include self-loops, so comparisons must use consistent preprocessing. No group names or student identities have been invented.')
 r.close()

def community_name(c):
    # Assigned after inspecting actual example names; generated names remain descriptive.
    return COMMUNITY_NAMES.get(c['community_id'],c['dominant_category'].capitalize()+' pages')
def community_interpretation(c):
    return COMMUNITY_TEXT.get(c['community_id'],'The dominant page type and named members support this descriptive label. It is an interpretation of membership rather than an independently verified geographic or thematic attribute.')
COMMUNITY_NAMES={7969:'Consumer brands and television',16794:'European institutions and politics',18007:'Airlines and travel',10339:'U.S. military institutions',16112:'Australian public life'}
COMMUNITY_TEXT={
7969:'The mix of retailers, consumer brands and television pages suggests a commercial-media circle. The category label company alone misses its substantial television component. The thematic name is inferred from examples, not a topic annotation.',
16794:'European Parliament, Commission and EEAS support a European institutional interpretation. Its near-balanced government/politician mix shows that one structural community can cross page-type labels. Membership does not verify the location of every page.',
18007:'Airline and travel-service hubs support a travel interpretation within the broad company label. Government pages also occur here, so the group is not exclusively commercial. Page names are descriptive evidence rather than verified industry metadata.',
10339:'Army branches and support organizations suggest a specific military neighborhood inside the government category. Its high category purity does not make it identical to all government pages. The institutional label is inferred from its named hubs.',
16112:'Australian political names and NSW SES suggest a national public-life circle crossing politics, government and television. The geographic name is an inference from page names, not a location field; some members may serve international audiences.'}
def bridge_rows():
    x=N.sort_values(['betweenness_raw','id'],ascending=[False,True]).copy();x['bc_rank']=range(1,len(x)+1)
    return x[x.external_neighbor_fraction>=.2].head(5)
def insights():
    d=S['distance'];rr=S['random_reference']
    return [
    ('Do a few hubs hold most direct links?',f"Maximum degree {S['max_degree']}; top ten endpoint share {pct(S['top_degree_share'])}.",'The graph has hubs, but direct connectivity is distributed across many pages.','Degree does not measure audience size or resilience to removing hubs.'),
    ('Is local cohesion just random edge placement?',f"{S['triangles']:,} triangles versus {S['expected_triangles_gnm']:.1f} expected in G(n,m).",'Local closure is far stronger than the uniform random baseline.','The null does not preserve the observed degree sequence.'),
    ('Can short routes coexist with separate circles?',f"Mean distance {d['mean']:.2f}, clustering {S['mean_clustering']:.3f}, Louvain Q={S['communities']['louvain']['modularity']:.3f}.",'Yes. Communities and structural bridges coexist in one connected network.','Distances are estimated from 256 sources and do not demonstrate actual information flow.')]

class Slides:
 def __init__(self):self.pdf=PdfPages(DEST/'Presentation.pdf');self.i=0;self.fig=None;self.notes=[]
 def page(self,title,q,seconds=0,note=''):
    if self.fig is not None:self.save()
    self.i+=1;self.fig=plt.figure(figsize=(13.333,7.5),facecolor='white')
    self.fig.text(.045,.94,q,fontsize=11,color=TEAL,weight='bold')
    para(self.fig,title,.045,.875,width=10000,size=29,weight='bold',line=1.1)
    self.fig.text(.955,.035,str(self.i),ha='right',fontsize=10,color=GRAY)
    self.notes.append((self.i,title,seconds,note))
 def text(self,text,x=.045,y=.73,w=77,size=19,color=NAVY,weight='normal'):
    return para(self.fig,text,x,y,width=w,size=size,color=color,weight=weight,line=1.4)
 def image(self,name,box):
    ax=self.fig.add_axes(box);ax.imshow(Image.open(FIG/(name+'.png')));ax.axis('off')
 def table(self,headers,rows,box,widths,size=17):
    x,y,w,h=box;ax=self.fig.add_axes(box);ax.axis('off')
    maxwidths=[w*ww*13.333*72*.85-4 for ww in widths]
    allrows=[headers]+rows
    values=[['\n'.join(wrapped(self.fig,c,mw,size,'bold' if ri==0 else 'normal')) for c,mw in zip(row,maxwidths)] for ri,row in enumerate(allrows)]
    heights=[max(v.count('\n')+1 for v in row)+.2 for row in values]
    required=sum(heights)*size*1.12
    available=h*7.5*72
    if required>available+1: print(f'CHECK slide {self.i}: table needs {required:.0f}pt in {available:.0f}pt')
    table=ax.table(cellText=values[1:],colLabels=values[0],cellLoc='left',colLoc='left',loc='upper left',bbox=[0,0,1,1],colWidths=widths)
    table.auto_set_font_size(False);table.set_fontsize(size)
    for (row,col),cell in table.get_celld().items():
        cell.set_edgecolor('#dce4e9');cell.set_linewidth(.45);cell.PAD=.06
        cell.set_height(heights[row]/sum(heights));cell.get_text().set_linespacing(1.1)
        cell.get_text().set_color('white' if row==0 else NAVY)
        if row==0:cell.set_facecolor(TEAL);cell.get_text().set_weight('bold')
        else:cell.set_facecolor('white')
 def source(self,text): self.fig.text(.045,.035,clean(text),fontsize=9,color=GRAY)
 def save(self):
    self.pdf.savefig(self.fig);self.fig.savefig(PRE/f'slide-{self.i:02}.png',dpi=110);plt.close(self.fig);self.fig=None
 def close(self):
    if self.fig is not None:self.save()
    self.pdf.close()
    assert sum(x[2] for x in self.notes)==600
    notes=['# Presentation guide\n\nSlides 1-15 total 10 minutes. Slides 16-19 are backup evidence for Q&A. Every member should present a part; divide the sections among your actual group members.\n']
    for i,title,sec,note in self.notes:notes.append(f'## Slide {i}: {title}\n\n'+(f'{sec} seconds. ' if sec else 'Backup. ')+note+'\n')
    (ROOT/'Presentation_guide.md').write_text('\n'.join(notes),encoding='utf-8')

def slides():
 t=Slides();d=S['distance'];l=S['communities']['louvain'];p=S['communities']['lpa']
 t.page('Facebook pages: communities and bridges','Q1  /  RESEARCH QUESTION',35,'Introduce mutual likes between pages. State the research question and why category labels may hide more specific circles. The answer comes at the end, using named communities and bridge measurements.')
 t.text('Do communities follow the four page categories,\nand which pages connect those communities?',y=.68,w=56,size=27,weight='bold')
 t.text('MUSAE Facebook\n22,470 verified pages from a November 2017 snapshot',y=.40,w=75,size=20,color=GRAY)
 t.text('Why it matters: page types describe purpose. Links reveal structure.',y=.20,size=21)
 t.source('Source: SNAP dataset description; UCI dataset 527, DOI 10.24432/C50900')

 t.page('One page label, one mutual-like relationship','Q2  /  GRAPH MODEL',35,'Explain that Page is the only node label, with id, facebookId, name and category. The relationship has no properties. Its stored arrow follows IDs only; GDS treats it as undirected. The schema JSON is editable in arrows.app. An edge table can preserve topology, but single-table storage repeats attributes and makes paths awkward.')
 t.image('schema',[.035,.34,.93,.38])
 t.text('Unweighted and undirected in meaning. No timestamps or edge properties.',y=.28,w=92,size=19)
 t.text('A single edge table repeats page attributes and requires joins for paths.\nA page-only table would lose the relationships.',y=.17,w=95,size=18)
 t.source('Schema: implementation/schema.arrows.json. Word features retained in source data, unused in D2.')

 t.page('179 self-loops removed; every page retained','Q3  /  CYPHER LOADING AND AUDIT',35,'State source versus cleaned counts clearly. There are no duplicate pairs, missing endpoints, missing page fields or isolated pages. Self-loops are removed because this project models ties between distinct pages. Describe the unique constraint and LOAD CSV endpoint matching. No node filtering changes the network.')
 t.table(['Check','Result'],[['Source rows','22,470 pages; 171,002 edges'],['Cleaning','179 self-loops removed'],['Final graph','22,470 pages; 170,823 edges'],['Duplicate pairs / isolates','0 / 0'],['Node sampling','None']],[.045,.30,.52,.43],[.46,.54],size=19)
 t.text('Cypher creates Page nodes,\nthen matches both IDs to load links.',x=.62,y=.69,w=28,size=20)
 t.text('GDS projection:\norientation: UNDIRECTED\n341,646 adjacency entries',x=.62,y=.46,w=28,size=20)
 t.source('Evidence: audit.json; Neo4j count checks; queries.cypher')

 t.page('Hubs exist, but the top ten hold 1.56% of endpoints','Q4  /  DEGREE',50,'Read the mean and maximum. Explain the log scales: many small pages and a long tail, without claiming a fitted power law. The table contains all ten requested hubs. Names abbreviated on this slide are complete in the report and CSV. The 1.56% statistic is degree sum divided by twice the edge count, not a unique-edge fraction.')
 t.image('degree_distribution',[.015,.27,.52,.45])
 t.table(['Top ten pages','k'],[[short(x.page_name,32),int(x.degree)] for x in TOPD.itertuples()],[.55,.18,.41,.57],[.81,.19],size=17)
 t.text(f"Mean {S['mean_degree']:.2f}   Maximum {S['max_degree']}\nA few hubs do not dominate most links.",x=.045,y=.20,w=39,size=18)
 t.source('Full names and IDs: Report Q4 and top10_degree.csv. Degrees use the cleaned graph.')

 t.page('Brokerage and degree share only four top pages','Q7  /  EXACT BETWEENNESS',45,'Explain exact betweenness as shortest-path brokerage. Facebook and Barack Obama lead this ranking, although neither is in the top ten degrees. The shared four are The Obama White House, The White House, European Parliament and U.S. Department of State. Emphasize structural potential rather than actual information flow.')
 t.table(['Top ten by betweenness','Raw score, millions'],[[x.page_name,f'{x.betweenness_raw/1e6:.2f}'] for x in TOPB.itertuples()],[.045,.17,.57,.58],[.70,.30],size=17)
 t.text('Facebook leads brokerage.\nU.S. Army leads degree.',x=.66,y=.68,w=25,size=22,weight='bold')
 t.text('Many local links can be redundant.\nA bridge can connect otherwise\nseparate regions.',x=.66,y=.45,w=28,size=20)
 t.text('Overlap: 4 of 10',x=.66,y=.21,w=25,size=23,color=TEAL,weight='bold')
 t.source('GDS exact betweenness on all nodes. Raw ordered-pair scores; full IDs and degrees in Report Q7.')

 t.page('One connected graph, about five hops apart','Q5  /  DISTANCES',35,'There is one component containing every page. Each sampled distance is exact, but the average uses 256 uniform source pages. Report 4.976 hops, source-level standard error 0.048 and maximum observed distance 13. The latter is a lower bound, not an exact diameter. Short routes plus high clustering suggest qualified small-world structure.')
 t.image('distances',[.025,.19,.60,.53])
 t.text(f"1 component\n{d['mean']:.2f} mean hops\nSE {d['source_mean_standard_error']:.3f}",x=.67,y=.68,w=23,size=24,weight='bold')
 t.text('256 uniform sources, seed 42\nMaximum observed: 13\nDiameter lower bound',x=.67,y=.40,w=25,size=18)
 t.text('Random reference: 3.95 hops. Real paths are 1.26 times longer.',y=.14,w=95,size=18)
 t.source('All source IDs are in summary.json. G(n,m) random reference preserves n and m, not degrees.')

 t.page('Neighbor closure is far above uniform randomness','Q6  /  TRIANGLES',40,'Define triangle and local clustering. Distinguish the mean clustering 0.360 from global transitivity 0.232. Explain the exact G(n,m) triangle expectation, about 586, compared with 794,953 observed. The baseline is intentionally simple and does not preserve the degree sequence.')
 t.table(['Measure','Facebook graph','Same-n,m baseline'],[['Distinct triangles','794,953','585.82 expected'],['Average local clustering','0.35974','0.00063, one random graph'],['Transitivity','0.23232','Different weighting from the mean']],[.045,.35,.91,.36],[.34,.28,.38],size=21)
 t.text('Observed triangles are 1,357 times the random expectation.',y=.27,w=80,size=24,weight='bold',color=TEAL)
 t.text('Interpretation: overlapping local circles.\nLimitation: this comparison does not control for degrees.',y=.17,w=94,size=19)
 t.source('Exact G(n,m) expectation: C(n,3) times (m)3 / (n(n-1)/2)3, using falling factorials.')

 t.page('Louvain and Label Propagation find different scales','Q8  /  GDS COMMUNITIES',40,'Both algorithms use links only. Louvain optimizes modularity; LPA uses neighboring labels. Read the counts and modularities, computed independently on identical cleaned edges. In this run LPA fragments the graph into many more groups. Single-thread execution reduces order variation. Explain size distributions on log scale.')
 t.image('community_sizes',[.025,.14,.57,.56])
 t.table(['Method','N','Q'],[['Louvain',66,'0.8127'],['LPA',509,'0.7611']],[.63,.48,.33,.21],[.40,.20,.40],size=19)
 t.text('LPA: more small groups.\nQ is not ground truth.',x=.63,y=.40,w=29,size=19)
 t.text('Both: concurrency 1\nLouvain: up to 10 levels\nLPA: up to 100 iterations',x=.63,y=.23,w=29,size=17)
 t.source('GDS 2.23.0. Full settings, size distributions and method definitions: Report Q8; queries.cypher.')

 t.page('Shared structure, different partitions','Q9  /  METHOD COMPARISON',40,'ARI is 0.279 and NMI is 0.680 across all pages. Neither value means percentage correct. The heatmap shows only the five largest groups per method; full overlaps are in the CSV. Explain that local label updates and global modularity lead to different boundaries. This run has finer fragmentation under LPA.')
 t.image('community_overlap',[.025,.14,.59,.58])
 t.text(f"ARI {S['ari_methods']:.3f}\nNMI {S['nmi_methods']:.3f}",x=.67,y=.68,w=20,size=29,weight='bold',color=TEAL)
 t.text('Some blocks overlap strongly.\nThe complete partitions differ.',x=.66,y=.45,w=27,size=20)
 t.text('Local label updates and modularity\nuse different decision rules.\nCommunity IDs are arbitrary.',x=.66,y=.25,w=29,size=18)
 t.source('Exact overlap counts. ARI adjusted for chance; NMI uses arithmetic entropy normalization.')

 t.page('Communities cross and subdivide page categories','Q10  /  FIVE LARGEST LOUVAIN GROUPS',55,'Use named members to explain each descriptive group. Consumer brands and TV combine two categories. EU institutions cross government and politician. Travel and military refine broad company and government categories. Australian public life crosses several page types. These topic/geographic names are inferences from members, not verified metadata.')
 rows=[]
 for c in LC:
    examples='; '.join(x['page_name'] for x in c['top_pages'][:2])
    if c['community_id']==10339:examples='U.S. Army; Army Chaplain Corps'
    rows.append([community_name(c)+'\nC'+str(c['community_id']),str(c['size']),c['dominant_category']+' '+pct(c['purity']),'\n'.join(textwrap.wrap(examples,33))])
 t.table(['Interpretation','Pages','Dominant category','Example hubs'],rows,[.035,.18,.93,.56],[.29,.10,.24,.37],size=17)
 t.text('Category correspondence: Louvain NMI 0.251, ARI 0.104. Broad types are not full social ground truth.',y=.13,w=110,size=17)
 t.source('Full composition and category agreement for both methods: Report Q10; community_profiles.json.')

 t.page('Bridges have links across community boundaries','Q11  /  BOUNDARY PAGES',35,'Define external-neighbor fraction and participation. The five highest-betweenness pages meeting the 20% external criterion are shown. A high external share plus high betweenness supports a bridge interpretation. We have not simulated removal or measured actual diffusion. Boundaries depend on Louvain.')
 b=bridge_rows()
 t.table(['Page','Degree','External share','Participation'],[[x.page_name,int(x.degree),pct(x.external_neighbor_fraction),f'{x.participation:.3f}'] for x in b.itertuples()],[.045,.33,.91,.39],[.43,.14,.23,.20],size=20)
 t.text('These pages connect several structural circles.\nTheir actual influence and removal effects remain untested.',y=.24,w=95,size=21)
 t.source('Selection: highest exact betweenness with at least 20% external neighbors. Full definitions: Report Q11.')

 t.page('Personalized walks mostly stay within the seed group','D2  /  NODE SIMILARITY',45,'Select the highest-degree member of each of the three largest Louvain groups. Explain restart probability 0.15 and walking probability 0.85. Exclude each seed from the top ten. Today Show has 10 of 10 same-community results, European Parliament 8, Qantas 7. All ranks and scores are in backup slides and report.')
 t.table(['Seed','Same community / 10','Same category / 10','Already adjacent / 10'],[[x['seed_name'],x['same_community_top10'],x['same_category_top10'],x['already_adjacent_top10']] for x in S['ppr']],[.045,.39,.91,.31],[.34,.23,.22,.21],size=21)
 t.text('Restart 0.15   Walk 0.85\n200 iterations maximum, tolerance 1e-8',y=.31,w=80,size=21)
 t.text('Structural proximity can cross category or community boundaries.',y=.17,w=82,size=23,color=TEAL,weight='bold')
 t.source('GDS personalized PageRank. Seed IDs 909, 21120, 17523. Three full top-ten lists follow as backup.')

 t.page('A related-page tool needs a candidate filter','D2  /  USE CASE AND LIMITATION',35,'Show the Today Show example: Whole Foods ranks first despite a different category. This is structural proximity, not proof of semantic similarity. A recommendation tool should exclude existing neighbors before evaluating candidates. Our reported top ten remain unfiltered so the requested similarity experiment is transparent. No held-out recommendation accuracy is claimed.')
 t.text('Today Show\nTop result: Whole Foods Market\nSame community, different category',y=.67,w=70,size=27,weight='bold')
 t.text('Use case: related-page discovery after removing existing links.\nThe raw top ten mostly repeat known neighbors.',y=.39,w=88,size=22)
 t.text('Limitation: three selected hub seeds and one restart setting.\nNo held-out evaluation of recommendation quality.',y=.20,w=92,size=20,color=GRAY)
 t.source('Evidence: ppr_seed_909.csv; PageRank is a topology measure, not a semantic relevance label.')

 t.page('Categories matter, but do not fully define communities','Q12  /  ANSWER TO Q1',35,'Return to the original question. Most edges join pages of the same type, so categories matter. Yet 66 Louvain groups and NMI 0.251 show finer and mixed structure. Give consumer/TV, travel and military as evidence. Facebook, Barack Obama and the White Houses connect boundaries. The snapshot and broad labels limit generalization.')
 t.text(f"{pct(S['same_category_edge_fraction'])} of links join the same category.\nLouvain still finds 66 communities.\nCategory NMI is 0.251.",y=.69,w=68,size=27,weight='bold')
 t.text('Named groups reveal institutional and thematic circles.\nFacebook and Barack Obama are prominent structural bridges.',y=.38,w=88,size=22)
 t.text('Limit: four broad page types and a selected 2017 snapshot.',y=.19,w=95,size=20,color=GRAY)
 t.source('Evidence: cleaned edge labels; Louvain partition; exact betweenness and external-neighbor fractions.')

 t.page('Three further insights','Q12  /  QUESTIONS, EVIDENCE, ANSWERS AND LIMITS',40,'Cover each row as question, numeric evidence, answer and limitation. Hubs do not own most endpoints. Closure is much higher than the uniform random baseline. Short paths coexist with separate circles. These conclusions describe structure and do not establish current influence, causality or actual information flow. End at ten minutes; use backup slides only during questions.')
 t.table(['Question','Evidence and answer','Limitation'],[['Do hubs hold most links?','Top ten: 1.56% of endpoints.\nConnectivity remains distributed.','Degree is not audience size\nor removal resilience.'],['Is closure random?','794,953 vs 585.82 triangles.\nStrong local cohesion.','The null does not\npreserve degrees.'],['Can circles remain connected?','4.98 mean hops, Q 0.813.\nShort paths coexist with groups.','Sampled source distances\ndo not measure diffusion.']],[.045,.24,.91,.49],[.27,.43,.30],size=19)
 t.source('All evidence and limitations: Report Q12. Source definitions and full queries appear in the report appendix.')

 for x in S['ppr']:
    t.page('Personalized PageRank: '+x['seed_name'],'BACKUP  /  D2 FULL RANKS',0,'Use only for questions. Scores are raw GDS personalized PageRank outputs. Each seed is excluded. The same-community column uses the Louvain partition from this run. Full unabridged names and IDs are in the report and result CSV.')
    rows=[[i+1,short(z['page_name'],55),z['page_type'],f"{z['score']:.6f}",'Yes' if z['louvain']==x['seed_community'] else 'No'] for i,z in enumerate(x['top10'])]
    t.table(['#','Page','Category','Score','Same group'],rows,[.035,.15,.93,.60],[.06,.53,.17,.13,.11],size=17)
    t.source(f"Seed ID {x['seed']}; restart 0.15; raw output in ppr_seed_{x['seed']}.csv. Long names shortened here.")
 t.page('Sources and query evidence','BACKUP  /  REFERENCES',0,'Sources define the dataset and algorithms. All numerical outcomes come from the supplied archive and executed queries. The report contains the full URLs, formulas and limits. The implementation folder includes the source data, code, raw tables and query log.')
 t.text('[1] SNAP: Facebook Large Page-Page Network\n[2] UCI dataset 527, DOI 10.24432/C50900 (CC BY 4.0)\n[3] Neo4j GDS Manual: Louvain\n[4] Neo4j GDS Manual: Label Propagation\n[5] Neo4j GDS Manual: PageRank',y=.72,w=95,size=21)
 t.text('Run: Neo4j Community 2025.10.1, GDS 2.23.0, Java 21\nFull Cypher and numerical evidence: implementation/',y=.31,w=95,size=19)
 t.source('Dataset authors: B. Rozemberczki, C. Allen and R. Sarkar. Multi-scale Attributed Node Embedding, 2019.')
 t.close()

if __name__=='__main__':
    schema(); report(); slides()
