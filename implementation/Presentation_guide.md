# Presentation guide

Ten slides with a total target time of ten minutes. Divide the slides among group members. The same speaking notes are in Presentation.pptx.

## Slide 1

Target time 0:45

We studied mutual likes among verified Facebook pages from November 2017. A category, such as company or government, tells us what a page is. We wanted to know whether it also tells us which pages it connects to. We looked for communities using links alone, then compared those communities with the categories. We also looked for pages that link different parts of the network.

## Slide 2

Target time 1:00

A page has an ID, a Facebook ID, a name and a category. We store each mutual like once and project it as undirected in GDS. Using one edge table would repeat page information and make multi-step paths more awkward to query. We removed 179 self-loops because we wanted ties between different pages. There were no duplicate pairs or isolated pages, and we kept every page.

## Slide 3

Target time 0:55

Degree counts direct neighbors. The log-scale chart shows that many pages have a low degree and only a few have hundreds of neighbors. U.S. Army has the most, with 709. Even together, the ten highest-degree pages account for just 1.56 percent of link endpoints. The full top ten is listed here so we can distinguish the largest hubs from those with high betweenness on slide five.

## Slide 4

Target time 1:10

We sampled 256 source pages uniformly and calculated exact shortest paths from each source. The mean distance was just under five hops, and the longest path we saw was thirteen. Thirteen is a lower bound on the diameter. The random graph with the same number of nodes and edges gave about 3.95 hops. But the real network had about 1,357 times as many triangles as expected under uniform edge placement. Short routes with high clustering suggest a small world. The random baseline does not preserve the degree sequence.

## Slide 5

Target time 1:05

Betweenness counts how often a page sits along shortest routes. A page can be a bridge even if it has fewer neighbors than a hub. Facebook ranks first and has 86.6 percent of its neighbors outside its own Louvain group. Barack Obama is second with a 63.3 percent external share. The Obama White House, The White House and European Parliament also have substantial external links. These links make them plausible bridges. We did not measure real information flow.

## Slide 6

Target time 1:10

Both methods ran in Neo4j GDS on the same links. Louvain tries to increase modularity, which compares within-group links to a degree-based baseline. Label Propagation spreads labels through neighboring pages. Here it produced many more small groups. The military community mostly stays together in both methods, but the largest Louvain group is spread across several LPA groups. The adjusted Rand index of 0.279 and NMI of 0.680 indicate partial agreement.

## Slide 7

Target time 1:00

The five largest Louvain groups show what categories leave out. One group connects consumer brands and television, and another connects European government and politician pages. The airline group, with Qantas and KLM, is more specific than the label company. The military group is mostly government. Australian public life cuts across several categories. We named groups from representative members and used categories as a reference, since there is no definitive set of social communities to compare against.

## Slide 8

Target time 1:10

We chose the highest-degree page in each of the three largest Louvain communities. At each step the walk can restart at the seed or follow a link. The most visited pages rank highest. Ten of ten results for Today Show, eight for European Parliament and seven for Qantas stay within the seed’s group. Whole Foods ranks first for Today Show even though it has a different category. Most results were already directly linked to the seed. A recommendation tool could filter those pages, but we did not test actual recommendation accuracy.

## Slide 9

Target time 0:55

We can now answer the original question. Categories matter, since 88.5 percent of links join pages with the same label. But the groups tell us more: airlines form a narrower circle within company pages, and European institutions mix government and politician pages. The bridges show that these circles are connected. This is a snapshot of selected verified pages, so we should keep the conclusions tied to that network.

## Slide 10

Target time 0:50

First, the top ten own a small share of endpoints. Degree alone cannot tell us how big their audiences were. Second, triangles are far more common than uniform placement predicts, though this baseline does not control for degree. Third, short paths coexist with strong communities. This is based on sampled distances and tells us about possible routes, not actual diffusion. The work used the MUSAE Facebook data from SNAP and UCI.
