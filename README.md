# MUSAE Facebook - Graph Mining Project

Facebook page network analysis using Python, Neo4j, Cypher and Graph Data Science (GDS). The project studies hubs, bridges, community structure and personalized PageRank on the MUSAE Facebook dataset.

**Group members:** ZATRI Abderahmane, GUELLIDA Mehdi and FAZOUANE Oualid.

![Degree distribution of the cleaned Facebook page network](implementation/figures/degree_distribution.png)

The two assignment submission files are **Report.pdf** and **Presentation.pdf**.

The report covers Q1-Q12 and exactly one Part D option: **D2, personalized PageRank**. The presentation has 10 slides planned for 10 minutes. Report.docx is the editable report, and Presentation.pptx includes notes for every slide. The implementation folder contains the data, executed analysis, result tables and a slide-by-slide presentation guide for explaining the work during Q&A.

## Main results

- Original input: 22,470 pages and 171,002 edge rows.
- Cleaning: remove 179 self-loops. Final graph: 22,470 pages and 170,823 undirected, unweighted relationships. No duplicate pairs or isolates.
- Mean degree: 15.2045. Maximum: 709 (U.S. Army).
- Mean shortest-path estimate: 4.9764 hops from 256 uniformly sampled sources, seed 42. The sampled maximum of 13 is a diameter lower bound, not an exact diameter.
- Triangles: 794,953. Average local clustering: 0.359738. Global transitivity: 0.232321.
- Louvain: 66 groups, modularity 0.812718. Label Propagation: 509 groups, modularity 0.761145.
- D2 seeds: Today Show, European Parliament and Qantas. Their top-ten same-community counts are 10, 8 and 7.

These are measured results from the supplied archive, not source-site statistics copied into the project. All algorithms except distance estimation use the full cleaned graph.

## Contents

`implementation/analyze.py` runs the analysis. `EmbeddedRunner.java` provides the embedded Neo4j execution route used for this run. `queries.cypher` collects the loading and analysis queries. `results/` contains full page metrics, partition profiles, overlap counts, PageRank tables, summary, audit, query logs and numerical validation. `data/` retains the original dataset files and a canonical loop-free edge list. `figures/` contains the figures used in the PDFs. `schema.arrows.json` is the editable arrows.app model. `Presentation_guide.md` gives the ten-minute timing and explanation for every slide.

## Reproducing the analysis with a normal Neo4j server

The analysis commands regenerate the results. The optional build_deliverables.py command generates the original analysis PDFs. Run it in a separate working copy to keep the redesigned submission files.

Tested software: Neo4j Community 2025.10.1, GDS 2.23.0, Java 21, Python 3.11.9. Python dependencies are pinned in `implementation/requirements.txt`. No paid service or private data is needed.

1. Use a **new empty dedicated Neo4j database**, named `neo4j`. Install the compatible GDS plugin. In its configuration, permit `gds.*` procedures and file CSV loading. Keep it local.
2. Copy `implementation/data/musae_facebook_target.csv` and `implementation/data/edges_clean.csv` to that database's configured import directory.
3. Install the Python requirements, then run from a terminal:

```powershell
python -m pip install -r implementation/requirements.txt
$env:NEO4J_HTTP = 'http://127.0.0.1:7474'
$env:NEO4J_USER = 'neo4j'
$env:NEO4J_PASSWORD = '<your database password>'
python implementation/analyze.py
python implementation/validate_results.py
python implementation/build_deliverables.py
```

Do not set `NEO4J_EMBEDDED_HOME` when using the HTTP route. The script refuses a nonempty database by default. It does not delete user data. Clear any existing GDS `facebook` in-memory projection before reusing a project database, or restart that dedicated server.

## Embedded reproduction

The completed run used actual embedded Neo4j Community and GDS because this workspace restricts network sockets, including loopback server connections. It did not substitute NetworkX Louvain or LPA for the required GDS algorithms.

For an embedded rerun, use a new Neo4j Community installation directory. Put GDS 2.23.0 in its `plugins` directory and place the two import CSVs in `import`. Use the provided `neo4j-embedded.conf` as that dedicated installation's `conf/neo4j.conf`. Compile and run with:

```powershell
$env:NEO4J_EMBEDDED_HOME = '<absolute path to the dedicated installation>'
$env:JAVA_EXE = '<absolute path to Java 21 java.exe>'
javac -proc:none -cp "$env:NEO4J_EMBEDDED_HOME/lib/*" implementation/EmbeddedRunner.java
python implementation/analyze.py
python implementation/validate_results.py
python implementation/build_deliverables.py
```

The embedded helper loads Community APIs and the GDS plugin on the Java classpath. The score-convention check uses an in-memory three-node graph and leaves the page data unchanged. `query_log.json` records the successful full-network analysis pass. `score_convention_query_log.json` records the separate convention check. Source loading occurred in the earlier pass; its exact statements are retained in `queries.cypher` and `analyze.py`.

## Interpretation and reproducibility notes

Louvain and LPA use concurrency 1. GDS 2.23.0 Louvain does not support a `randomSeed` option; none is passed. Seed 42 controls Python distance sources and the G(n,m) reference. Community memberships can vary across versions or insertion orders. Community IDs have no persistent meaning.

Every centrality and community result refers to the cleaned graph. Betweenness is exact; raw GDS scores count ordered pairs. The independent three-node path check returns [0,2,0], and all three personalized PageRank top-ten lists match an independent NetworkX computation. The archive keeps full names exactly as supplied, including any original question marks or encoding loss.

The source describes a November 2017 selection of verified pages, not current activity or human friendships. The four categories are broad reference labels rather than a definitive community ground truth. Group topic/geography names are interpretations of observed members. Personalized PageRank is an unfiltered proximity experiment, not a held-out recommendation benchmark.

## Attribution

B. Rozemberczki, C. Allen and R. Sarkar, *Multi-scale Attributed Node Embedding*, 2019, arXiv:1909.13021. SNAP: https://snap.stanford.edu/data/facebook-large-page-page-network.html .

*Facebook Large Page-Page Network* (2020), UCI Machine Learning Repository, DOI https://doi.org/10.24432/C50900 , CC BY 4.0. Original README and citation text are retained in `implementation/data/`.

No team member names have been fabricated. This package supplies the work and explanations; the assignment still requires group members to present and answer individual questions.
