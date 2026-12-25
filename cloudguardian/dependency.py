"""Directed dependency graph construction and bounded neighborhood traversal."""

from __future__ import annotations

import networkx as nx

from cloudguardian.models import Resource, Scenario


def build_dependency_graph(
    resources: dict[str, Resource], dependencies: list[tuple[str, str, str]]
) -> nx.DiGraph:
    graph = nx.DiGraph()
    for resource_id, resource in resources.items():
        graph.add_node(resource_id, **resource.to_dict())
    for source, target, relation in dependencies:
        if source not in resources or target not in resources:
            raise ValueError(f"dependency refers to unknown resource: {source} -> {target}")
        graph.add_edge(source, target, relationship=relation)
    return graph


def bounded_neighborhood(graph: nx.DiGraph, target: str, depth: int) -> list[str]:
    if target not in graph:
        raise ValueError(f"target resource not found: {target}")
    if depth < 0:
        raise ValueError("dependency depth cannot be negative")
    distances = nx.single_source_shortest_path_length(graph, target, cutoff=depth)
    return sorted(distances, key=lambda resource_id: (distances[resource_id], resource_id))


def graph_for_scenario(scenario: Scenario) -> nx.DiGraph:
    return build_dependency_graph(scenario.resources, scenario.dependencies)
