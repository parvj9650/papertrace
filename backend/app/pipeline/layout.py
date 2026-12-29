"""Draw: tidy the links between ideas, then find a clear place for each idea on the map. No AI is needed here."""
import itertools

import networkx as nx

COLUMN, ROW = 180, 130  # from the middle of one box to the next
BOX = 140  # the width of a box, the same as .idea in index.css


def clean_links(concepts: dict) -> None:
    """Remove loops, then links that the map already implies."""
    graph = make_graph(concepts)

    def looks_wrong(link):
        """High for the link in a loop that is most likely the AI's mistake."""
        need, cid = concepts[link[0]], concepts[link[1]]
        basic_needs_advanced = need["page"] is not None and cid["page"] is None
        pages_backwards = (need["used_on"] or 0) - (cid["used_on"] or 0)
        return basic_needs_advanced, pages_backwards

    while not nx.is_directed_acyclic_graph(graph):
        graph.remove_edge(*max(nx.find_cycle(graph), key=looks_wrong))
    kept = nx.transitive_reduction(graph)
    for cid, c in concepts.items():
        c["needs"] = [n for n in c["needs"] if kept.has_edge(n, cid)]


def make_graph(concepts: dict) -> nx.DiGraph:
    graph = nx.DiGraph()
    graph.add_nodes_from(concepts)
    graph.add_edges_from((need, cid) for cid, c in concepts.items() for need in c["needs"])
    return graph


def place(concepts: dict) -> None:
    """Give each concept a spot on the map: basic ideas on the left, advanced ones on the right."""
    graph = make_graph(concepts)
    order = list(nx.topological_sort(graph))
    depth = {}
    for cid in order:
        depth[cid] = max((depth[n] + 1 for n in graph.predecessors(cid)), default=0)
    column = {}
    for cid in reversed(order):  # sit just before the first idea that needs this one, so lines stay short
        column[cid] = min((column[d] - 1 for d in graph.successors(cid)), default=depth[cid])

    columns = [[c for c in order if column[c] == k] for k in range(max(column.values()) + 1)]
    height = {c: 2 * row - (len(ids) - 1) for ids in columns for row, c in enumerate(ids)}  # counted in half rows
    reach = max(len(ids) for ids in columns) + 2

    def score():
        return untidiness(graph, {c: (column[c] * COLUMN, height[c] * ROW / 2) for c in order})

    # Move one idea at a time up or down, and keep each move that makes the map easier to read.
    best, improved = score(), True
    while improved:
        improved = False
        for cid, new in itertools.product(order, range(-reach, reach + 1)):
            old = height[cid]
            near = [c for c in columns[column[cid]] if c != cid and abs(height[c] - new) < 2]
            if new == old or len(near) > 1 or (near and height[near[0]] != new):
                continue  # it would overlap another idea
            for other in near:
                height[other] = old  # swap places
            height[cid] = new
            now = score()
            if now < best:
                best, improved = now, True
            else:
                height[cid] = old
                for other in near:
                    height[other] = new
    for cid, c in concepts.items():
        c["x"], c["y"] = 90 + column[cid] * COLUMN, height[cid] * ROW // 2


def untidiness(graph: nx.DiGraph, spots: dict) -> float:
    """How hard the map is to read: lines through ideas are worst, then crossing lines, then steep lines."""
    links = [(a, b, spots[a], spots[b]) for a, b in graph.edges]
    steep = sum(abs(p[1] - q[1]) for _, _, p, q in links)
    crossing = sum((p[1] - r[1]) * (q[1] - s[1]) < 0 for (_, _, p, q), (_, _, r, s) in itertools.combinations(links, 2) if p[0] == r[0] and q[0] == s[0])
    tall = sum(abs(y) for _, y in spots.values()) / 4  # a tall map has to be drawn smaller
    return 2000 * lines_through_ideas(graph, spots) + 300 * crossing + steep + tall


def lines_through_ideas(graph: nx.DiGraph, spots: dict) -> int:
    """Count the ideas that a line runs through on its way to another idea."""
    count = 0
    for a, b in graph.edges:
        (x1, y1), (x2, y2) = spots[a], spots[b]
        for x, y in spots.values():
            if x1 < x < x2:
                spaces = []  # between the line and the middle of the box, at its left side, middle and right side
                for side in (x - BOX / 2, x, x + BOX / 2):
                    t = (side - x1 - BOX / 2) / (x2 - x1 - BOX)
                    spaces.append(y1 + (y2 - y1) * t * t * (3 - 2 * t) - y)
                count += min(spaces) < 62 and max(spaces) > -45  # a box has a word under it, so it needs more space below
    return count
