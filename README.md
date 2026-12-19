# Facebook Page Network Analysis

Graph mining of the MUSAE Facebook page network using **Python, Neo4j, Cypher and Graph Data Science (GDS)**.

**Authors:** ZATRI Abderahmane, GUELLIDA Mehdi and FAZOUANE Oualid.

The project investigates whether communities follow Facebook page categories and which pages connect those communities.

## Analysis

- Data cleaning and import through Cypher.
- Degree and hubs, shortest paths, triangles and clustering.
- Exact betweenness and pages connecting communities.
- Louvain and Label Propagation using Neo4j GDS.
- Modularity and comparison of community memberships in Python.
- Personalized PageRank from three selected pages.

## Results

The cleaned network contains **22,470 pages and 170,823 links**, after removing 179 self-loops. Louvain identified **66 communities** with modularity **0.813**; Label Propagation identified **509 communities** with modularity **0.761**. The estimated mean shortest-path length is **4.98 hops**, using 256 starting pages. **88.5%** of links connect pages of the same category, while the detected communities reveal more specific or mixed circles.

See **[Report.pdf](Report.pdf)** for the full methods, results and limitations.

## Files

| File | Purpose |
| --- | --- |
| `analyze.py` | Coordinates the analysis, sends Cypher to Neo4j, collects results and creates plots. |
| `queries.cypher` | Readable copy of the Neo4j loading and algorithm commands. |
| `requirements.txt` | Python dependency versions used for the project. |
| `EmbeddedRunner.java` | Optional embedded Neo4j Community helper used for the completed analysis. |
| `neo4j-embedded.conf` | Configuration for a dedicated embedded database. |
| `data/README.md` | Dataset source and input instructions. |

## Run using a local Neo4j server

The completed analysis used **Neo4j Community 2025.10.1**, **GDS 2.23.0**, **Java 21** and **Python 3.11.9**.

1. Prepare the input files described in `data/README.md`.
2. Create a new, empty Neo4j database named `neo4j` with the compatible GDS plugin. Allow `gds.*` procedures and CSV file imports.
3. Copy `musae_facebook_target.csv` and `edges_clean.csv` into Neo4j's configured import directory.
4. From this project folder, run in **Git Bash**:

```bash
python -m pip install -r requirements.txt
export NEO4J_HTTP='http://127.0.0.1:7474'
export NEO4J_USER='neo4j'
read -rsp 'Neo4j password: ' NEO4J_PASSWORD; echo
export NEO4J_PASSWORD
python analyze.py
unset NEO4J_PASSWORD
```

The program writes its calculated tables into `results/` and plots into `figures/`. These generated folders and local dataset files are ignored by Git. Use a new empty database for a fresh run; the program does not delete existing data. `analyze.py` contains the Cypher commands directly and does not read `queries.cypher`.

## Optional embedded execution

For a dedicated Neo4j Community installation, copy `neo4j-embedded.conf` to its `conf/neo4j.conf`, place the compatible GDS JAR in `plugins/`, and place the import CSVs in `import/`. Do not run the server at the same time. With Java 21 on the PATH, run from this project folder in Git Bash:

```bash
export NEO4J_EMBEDDED_HOME='C:/path/to/dedicated/neo4j'
javac -proc:none -cp "$NEO4J_EMBEDDED_HOME/lib/*" EmbeddedRunner.java
python analyze.py
```

The helper runs real Neo4j Community queries and the GDS plugin inside a Java process. It uses the same analysis code and writes the same output formats.

## Dataset and limitations

Source: **Facebook Large Page-Page Network**, a November 2017 snapshot of official pages in four categories: government, politician, company and TV show. Links represent mutual likes between pages. This is a static page network, not a record of human friendships or observed information diffusion. Distances are sampled; centrality and community detection use the full cleaned graph. Topic names assigned to communities are interpretations of their member pages.

Dataset attribution: B. Rozemberczki, C. Allen and R. Sarkar, *Multi-scale Attributed Node Embedding* (2019), arXiv:1909.13021. UCI dataset DOI: [10.24432/C50900](https://doi.org/10.24432/C50900), CC BY 4.0.
