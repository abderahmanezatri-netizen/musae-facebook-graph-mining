// Use a NEW EMPTY database. edges_clean.csv has no loops or duplicate pairs.
CREATE CONSTRAINT page_id_unique IF NOT EXISTS FOR (p:Page) REQUIRE p.id IS UNIQUE;
LOAD CSV WITH HEADERS FROM 'file:///musae_facebook_target.csv' AS row
CREATE (:Page {id:toInteger(row.id), facebookId:row.facebook_id, name:row.page_name, category:row.page_type});
LOAD CSV WITH HEADERS FROM 'file:///edges_clean.csv' AS row
MATCH (a:Page {id:toInteger(row.id_1)}), (b:Page {id:toInteger(row.id_2)}) CREATE (a)-[:MUTUAL_LIKE]->(b);
// Parameters: {}
MATCH (n) RETURN count(n) AS count;

// Parameters: {}
CALL dbms.components() YIELD name,versions RETURN name,versions;

// Parameters: {}
RETURN gds.version() AS version;

// Parameters: {}
MATCH (p:Page) WITH count(p) AS nodes MATCH ()-[r:MUTUAL_LIKE]->() RETURN nodes, count(r) AS edges;

// Parameters: {}
MATCH (p:Page)-[r:MUTUAL_LIKE]->(p) RETURN count(r) AS count;

// Parameters: {}
MATCH (a:Page)-[r:MUTUAL_LIKE]->(b:Page) WITH a,b,count(r) AS c WHERE c>1 RETURN count(*) AS count;

// Parameters: {}
MATCH (p:Page) WHERE NOT (p)-[:MUTUAL_LIKE]-() RETURN count(p) AS count;

// Parameters: {}
CALL dbms.components() YIELD name, versions RETURN name, versions;

// Parameters: {}
RETURN gds.version() AS version;

// Parameters: {}
CALL gds.graph.project('facebook','Page',{MUTUAL_LIKE:{orientation:'UNDIRECTED'}}) YIELD nodeCount, relationshipCount RETURN nodeCount, relationshipCount;

// Parameters: {}
CALL gds.degree.stream('facebook') YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score;

// Parameters: {}
CALL gds.betweenness.stream('facebook',{concurrency:4}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id, score;

// Parameters: {}
CALL gds.louvain.stream('facebook',{concurrency:1,maxLevels:10,maxIterations:20,tolerance:0.0001}) YIELD nodeId,communityId RETURN gds.util.asNode(nodeId).id AS id,communityId;

// Parameters: {}
CALL gds.labelPropagation.stream('facebook',{concurrency:1,maxIterations:100}) YIELD nodeId,communityId RETURN gds.util.asNode(nodeId).id AS id,communityId;

// Parameters: {"seed": 909}
MATCH (s:Page {id:$seed}) CALL gds.pageRank.stream('facebook',{sourceNodes:[s],dampingFactor:0.85,maxIterations:200,tolerance:0.00000001,concurrency:1}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score ORDER BY score DESC;

// Parameters: {"seed": 21120}
MATCH (s:Page {id:$seed}) CALL gds.pageRank.stream('facebook',{sourceNodes:[s],dampingFactor:0.85,maxIterations:200,tolerance:0.00000001,concurrency:1}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score ORDER BY score DESC;

// Parameters: {"seed": 17523}
MATCH (s:Page {id:$seed}) CALL gds.pageRank.stream('facebook',{sourceNodes:[s],dampingFactor:0.85,maxIterations:200,tolerance:0.00000001,concurrency:1}) YIELD nodeId,score RETURN gds.util.asNode(nodeId).id AS id,score ORDER BY score DESC;
