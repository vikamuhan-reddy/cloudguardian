"""Visual SVG, HTML, and Altair chart builders for CloudGuardian."""

from __future__ import annotations

import html
from typing import Any

import altair as alt
import networkx as nx
import pandas as pd

from cloudguardian.decision import ACTIONS
from cloudguardian.dependency import graph_for_scenario
from cloudguardian.models import Scenario
from config import READINESS_WEIGHTS, SITUATION_THRESHOLDS
from dashboard.data import (
    ACTION_META,
    REJECTION_PLAIN,
    RESOURCE_SHORT,
    STAGE_INFO,
    STATUS_COLORS,
)


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def build_pipeline_flow_html(result: dict | None = None) -> str:
    """Render the 7-stage horizontal pipeline ribbon, optionally with live values."""
    live_vals: dict[str, str] = {}
    if result:
        obs_count = len(result["evidence"]["observations"])
        abn_count = len(result["evidence"]["abnormal_dependencies"])
        top_cand = result["root_cause"]["top_candidate"] or "None"
        decision = result["decision"]["decision"]
        blocked_n = len(result["decision"]["rejected_actions"])
        live_vals = {
            "g1": f"{obs_count} node(s), {abn_count} abnormal dep",
            "g2": result["situation"]["state"],
            "g3": f"Top: {top_cand}",
            "g4": f"Score: {result['readiness']['readiness_score']:.2f}",
            "g5": f"{result['business_impact']['impact_level']} ({result['business_impact']['impact_score']:.2f})",
            "g6": f"{decision} ({blocked_n} blocked)",
            "g7": "Plain summary ready",
        }
    cards = []
    for stage in STAGE_INFO:
        sid = stage["id"]
        val_html = ""
        if sid in live_vals:
            val_html = f'<div class="cg-stage-val">{_esc(live_vals[sid])}</div>'
        cards.append(
            f'<div class="cg-stage" style="--sc:{stage["color"]};">'
            f'<div class="cg-stage-head">'
            f'<span class="cg-stage-id">{_esc(sid)}</span>'
            f'<span class="cg-stage-num">{_esc(stage["icon"])}</span>'
            f"</div>"
            f'<div class="cg-stage-title">{_esc(stage["title"])}</div>'
            f'<div class="cg-stage-sub">{_esc(stage["short"])}</div>'
            f"{val_html}"
            f"</div>"
        )
    return '<div class="cg-pipeline">' + "".join(cards) + "</div>"


def build_dependency_graph_svg(
    scenario: Scenario,
    result: dict,
    depth: int,
    show_truth: bool = False,
) -> tuple[str, int]:
    """Build a crisp layered directed SVG graph showing the bounded k-hop zone.

    Returns (svg_markup, natural_height_px).
    """
    graph = graph_for_scenario(scenario)
    target = scenario.target_resource
    distances = nx.single_source_shortest_path_length(graph, target)
    max_dist_seen = max(distances.values(), default=0)

    # Group nodes by hop distance and wrap tall columns (>4 nodes) into sub-columns
    # so fan-out graphs stay wide and readable instead of tall and skinny.
    MAX_PER_SUBCOL = 4
    nodes_by_hop: dict[int, list[str]] = {}
    for node_id in graph.nodes:
        hop = distances.get(node_id, max_dist_seen + 1)
        nodes_by_hop.setdefault(hop, []).append(node_id)
    for hop in nodes_by_hop:
        nodes_by_hop[hop].sort()

    subcol_items: list[tuple[int, list[str]]] = []
    hop_col_span: dict[int, tuple[int, int]] = {}
    for hop in sorted(nodes_by_hop.keys()):
        items = nodes_by_hop[hop]
        start_c = len(subcol_items)
        for i in range(0, len(items), MAX_PER_SUBCOL):
            subcol_items.append((hop, items[i : i + MAX_PER_SUBCOL]))
        hop_col_span[hop] = (start_c, len(subcol_items) - 1)

    max_rows = max((len(items) for _, items in subcol_items), default=1)

    node_w = 158
    node_h = 76
    col_gap = 64
    subcol_gap = 20
    row_gap = 22
    pad_x = 34
    pad_top = 60
    pad_bottom = 58

    col_x: list[float] = []
    cur_x = float(pad_x)
    for idx, (hop, _) in enumerate(subcol_items):
        if idx > 0:
            prev_hop = subcol_items[idx - 1][0]
            cur_x += node_w + (subcol_gap if hop == prev_hop else col_gap)
        col_x.append(cur_x)

    natural_w = (col_x[-1] + node_w + pad_x) if col_x else 760.0
    svg_w = max(760.0, natural_w)
    offset_x = (svg_w - natural_w) / 2.0
    col_x = [x + offset_x for x in col_x]

    content_h = max_rows * node_h + max(0, max_rows - 1) * row_gap
    svg_h = max(290.0, pad_top + content_h + pad_bottom)

    positions: dict[str, tuple[float, float]] = {}
    for col_idx, (_, nodes_in_col) in enumerate(subcol_items):
        col_total_h = len(nodes_in_col) * node_h + max(0, len(nodes_in_col) - 1) * row_gap
        start_y = pad_top + (content_h - col_total_h) / 2.0
        x = col_x[col_idx]
        for row_idx, node_id in enumerate(nodes_in_col):
            y = start_y + row_idx * (node_h + row_gap)
            positions[node_id] = (x, y)

    obs_map = {obs["resource_id"]: obs for obs in result["evidence"]["observations"]}
    candidate_scores = {c["resource_id"]: c["score"] for c in result["root_cause"]["candidates"]}
    top_candidate = result["root_cause"]["top_candidate"]
    truth_id = scenario.ground_truth_root_cause
    in_scope_ids = set(result["root_cause"]["context_resources"])

    parts: list[str] = [
        f'<svg viewBox="0 0 {svg_w:.0f} {svg_h:.0f}" preserveAspectRatio="xMidYMid meet" '
        f'width="100%" style="display:block; width:100%; height:100%; background:#FFFFFF; '
        f'border:1px solid #E2E8F0; border-radius:14px; box-sizing:border-box; '
        f'font-family: system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif;">',
        "<defs>",
        '<marker id="cg-arrow-in" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>',
        '<marker id="cg-arrow-out" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#CBD5E1"/></marker>',
        '<filter id="cg-shadow" x="-15%" y="-15%" width="130%" height="140%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0F172A" flood-opacity="0.08"/>'
        "</filter>",
        "</defs>",
    ]

    # Search zone rectangle enclosing all physical columns with hop <= depth
    in_zone_hops = [h for h in hop_col_span if h <= depth]
    last_zone_col = max((hop_col_span[h][1] for h in in_zone_hops), default=0)
    zone_x = col_x[0] - 18
    zone_w = (col_x[last_zone_col] + node_w) - col_x[0] + 36
    zone_y = pad_top - 36
    zone_h = content_h + 50
    parts.append(
        f'<rect x="{zone_x:.1f}" y="{zone_y:.1f}" width="{zone_w:.1f}" height="{zone_h:.1f}" '
        f'rx="16" fill="#EFF6FF" fill-opacity="0.58" stroke="#2563EB" '
        f'stroke-width="2" stroke-dasharray="7 5"/>'
    )
    parts.append(
        f'<text x="{zone_x + 12:.1f}" y="{zone_y + 19:.1f}" font-size="11.5" '
        f'font-weight="700" fill="#1D4ED8">'
        f'Visible search zone (k = {depth} {"hop" if depth == 1 else "hops"})</text>'
    )

    # Hop distance headers cleanly below the dashed search-zone rectangle
    footer_y = zone_y + zone_h + 24
    for hop, (start_c, end_c) in hop_col_span.items():
        cx = (col_x[start_c] + col_x[end_c] + node_w) / 2.0
        if hop == max_dist_seen + 1 and any(n not in distances for n in graph.nodes):
            label = "Unreachable"
        elif hop == 0:
            label = "0 hops (Target)"
        elif hop == 1:
            label = "1 hop away"
        else:
            label = f"{hop} hops away"
        lbl_color = "#1D4ED8" if hop <= depth else "#94A3B8"
        parts.append(
            f'<text x="{cx:.1f}" y="{footer_y:.1f}" text-anchor="middle" '
            f'font-size="11.5" font-weight="600" fill="{lbl_color}">{_esc(label)}</text>'
        )

    # Draw edges underneath nodes
    for src, dst, attrs in graph.edges(data=True):
        x1, y1 = positions[src]
        x2, y2 = positions[dst]
        rel = attrs.get("relationship", "DEPENDS_ON")
        both_in = src in in_scope_ids and dst in in_scope_ids
        stroke = "#64748B" if both_in else "#CBD5E1"
        stroke_w = "2" if both_in else "1.4"
        marker = "url(#cg-arrow-in)" if both_in else "url(#cg-arrow-out)"
        dash = "" if both_in else ' stroke-dasharray="4 4"'

        if abs(x2 - x1) < 1.0:
            # Same-column edge curved slightly to the right
            sx = x1 + node_w
            sy = y1 + node_h / 2.0
            ex = x2 + node_w
            ey = y2 + node_h / 2.0
            cx = sx + 28
            cy = (sy + ey) / 2.0
            d_path = f"M {sx:.1f} {sy:.1f} Q {cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}"
        elif x2 > x1:
            sx = x1 + node_w
            sy = y1 + node_h / 2.0
            ex = x2 - 2
            ey = y2 + node_h / 2.0
            mx = (sx + ex) / 2.0
            d_path = f"M {sx:.1f} {sy:.1f} C {mx:.1f} {sy:.1f}, {mx:.1f} {ey:.1f}, {ex:.1f} {ey:.1f}"
        else:
            sx = x1
            sy = y1 + node_h / 2.0
            ex = x2 + node_w + 2
            ey = y2 + node_h / 2.0
            mx = (sx + ex) / 2.0
            d_path = f"M {sx:.1f} {sy:.1f} C {mx:.1f} {sy:.1f}, {mx:.1f} {ey:.1f}, {ex:.1f} {ey:.1f}"

        parts.append(
            f'<g><title>{_esc(src)} —[{_esc(rel)}]→ {_esc(dst)}</title>'
            f'<path d="{d_path}" fill="none" stroke="{stroke}" stroke-width="{stroke_w}" '
            f'marker-end="{marker}"{dash}/></g>'
        )

    # Helper to compute effective state for out-of-scope nodes visually
    def _effective_state(res_id: str) -> str:
        if res_id in obs_map:
            return obs_map[res_id]["state"]
        r = scenario.resources[res_id]
        order = {"NORMAL": 0, "WARNING": 1, "DEGRADED": 2, "CRITICAL": 3}
        states = [r.status]
        for metric, val in (
            ("cpu", r.cpu),
            ("memory", r.memory),
            ("latency_ms", r.latency_ms),
            ("error_rate", r.error_rate),
        ):
            th = SITUATION_THRESHOLDS[metric]
            if val >= th["critical"]:
                states.append("CRITICAL")
            elif val >= th["degraded"]:
                states.append("DEGRADED")
            elif val >= th["warning"]:
                states.append("WARNING")
        return max(states, key=lambda s: order.get(s, 0))

    # Draw nodes
    for node_id, (x, y) in positions.items():
        res = scenario.resources[node_id]
        in_scope = node_id in in_scope_ids
        eff_state = _effective_state(node_id)
        palette = STATUS_COLORS.get(eff_state, STATUS_COLORS["NORMAL"])
        is_target = node_id == target
        is_top = node_id == top_candidate
        is_truth = show_truth and bool(truth_id) and node_id == truth_id

        short_type = RESOURCE_SHORT.get(res.resource_type, res.resource_type[:6])
        opacity = "1" if in_scope else "0.52"
        stroke_color = "#7C3AED" if is_top else (palette["stroke"] if in_scope else "#94A3B8")
        stroke_w = "3" if is_top else ("2.2" if is_target else "1.6")
        card_fill = "#FFFFFF" if in_scope else "#F8FAFC"

        # Tooltip with full details
        dist_txt = f"{distances[node_id]} hop(s)" if node_id in distances else "unreachable"
        score_txt = (
            f" | RCA score: {candidate_scores[node_id]:.3f}"
            if node_id in candidate_scores
            else ""
        )
        scope_txt = "IN search zone" if in_scope else "OUTSIDE search zone"
        tooltip = (
            f"{node_id} ({res.resource_type})\n"
            f"State: {eff_state} (declared: {res.status}) | {scope_txt} | {dist_txt}{score_txt}\n"
            f"CPU: {res.cpu:.1f}% | Mem: {res.memory:.1f}% | "
            f"Latency: {res.latency_ms:.0f} ms | Error: {res.error_rate:.2f}%\n"
            f"Criticality: {res.criticality} | Provider: {res.provider}"
        )

        node_svg = [f'<g opacity="{opacity}" filter="url(#cg-shadow)"><title>{_esc(tooltip)}</title>']
        if is_top:
            node_svg.append(
                f'<rect x="{x - 4:.1f}" y="{y - 4:.1f}" width="{node_w + 8:.1f}" '
                f'height="{node_h + 8:.1f}" rx="14" fill="none" stroke="#7C3AED" '
                f'stroke-opacity="0.35" stroke-width="4"/>'
            )
        node_svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{node_w:.1f}" height="{node_h:.1f}" '
            f'rx="11" fill="{card_fill}" stroke="{stroke_color}" stroke-width="{stroke_w}"/>'
        )
        # Colored header strip
        node_svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{node_w:.1f}" height="20" '
            f'rx="10" fill="{palette["fill"]}"/>'
        )
        node_svg.append(
            f'<rect x="{x:.1f}" y="{y + 12:.1f}" width="{node_w:.1f}" height="8" '
            f'fill="{palette["fill"]}"/>'
        )
        node_svg.append(
            f'<circle cx="{x + 11:.1f}" cy="{y + 10.5:.1f}" r="4" fill="{palette["badge"]}"/>'
        )
        node_svg.append(
            f'<text x="{x + 20:.1f}" y="{y + 14:.1f}" font-size="9.5" font-weight="800" '
            f'fill="{palette["text"]}">{_esc(short_type)} · {_esc(eff_state)}</text>'
        )
        # Node ID
        node_svg.append(
            f'<text x="{x + 10:.1f}" y="{y + 38:.1f}" font-size="12" font-weight="800" '
            f'fill="#0F172A">{_esc(node_id)}</text>'
        )
        # Compact metrics line
        node_svg.append(
            f'<text x="{x + 10:.1f}" y="{y + 53:.1f}" font-size="9.6" fill="#475569">'
            f'CPU {res.cpu:.0f}% · {res.latency_ms:.0f}ms · {res.error_rate:.1f}% err</text>'
        )
        # Bottom status tag(s)
        badges: list[tuple[str, str, str]] = []
        if is_target:
            badges.append(("TARGET", "#2563EB", "#FFFFFF"))
        if is_top:
            badges.append((f"#1 ({candidate_scores[node_id]:.2f})", "#7C3AED", "#FFFFFF"))
        elif node_id in candidate_scores:
            badges.append((f"score {candidate_scores[node_id]:.2f}", "#E2E8F0", "#334155"))
        if is_truth:
            badges.append(("TRUE CAUSE", "#DC2626", "#FFFFFF"))
        elif not in_scope:
            badges.append(("not seen", "#E2E8F0", "#64748B"))

        bx = x + 9
        for text, bg, fg in badges[:2]:
            bw = max(40, len(text) * 5.6 + 10)
            node_svg.append(
                f'<rect x="{bx:.1f}" y="{y + 59:.1f}" width="{bw:.1f}" height="12.5" '
                f'rx="4" fill="{bg}"/>'
            )
            node_svg.append(
                f'<text x="{bx + bw / 2:.1f}" y="{y + 68:.1f}" text-anchor="middle" '
                f'font-size="8" font-weight="700" fill="{fg}">{_esc(text)}</text>'
            )
            bx += bw + 4
        node_svg.append("</g>")
        parts.append("".join(node_svg))

    parts.append("</svg>")
    return "".join(parts), int(round(svg_h))


def build_dependency_graph_document(
    scenario: Scenario,
    result: dict,
    depth: int,
    show_truth: bool = False,
    *,
    max_height: int = 430,
    min_height: int = 240,
) -> tuple[str, int]:
    """Wrap the interactive SVG graph in a clean standalone HTML document for st.components.v1.html."""
    svg, natural_h = build_dependency_graph_svg(scenario, result, depth, show_truth=show_truth)
    frame_h = max(min_height, min(max_height, natural_h + 6))
    doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'/>"
        "<style>"
        "html, body { margin: 0; padding: 0; background: transparent; overflow: hidden; height: 100%; }"
        ".wrap { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }"
        "</style></head><body><div class='wrap'>"
        + svg
        + "</div></body></html>"
    )
    return doc, frame_h


def build_metric_bars_html(target_obs: dict) -> str:
    """Render CPU, Memory, Latency, and Error Rate bars with threshold ticks."""
    specs = [
        ("cpu", "CPU Usage", "%", 100.0, ".1f"),
        ("memory", "Memory Usage", "%", 100.0, ".1f"),
        ("latency_ms", "Response Latency", " ms", 1200.0, ".0f"),
        ("error_rate", "Error Rate", "%", 12.0, ".2f"),
    ]
    rows = []
    for key, label, unit, scale_max, fmt in specs:
        val = float(target_obs["metrics"][key])
        state = target_obs["metric_states"][key]
        palette = STATUS_COLORS[state]
        th = SITUATION_THRESHOLDS[key]
        pct = min(100.0, max(0.0, (val / scale_max) * 100.0))
        w_pos = min(98.0, (th["warning"] / scale_max) * 100.0)
        d_pos = min(98.5, (th["degraded"] / scale_max) * 100.0)
        c_pos = min(99.0, (th["critical"] / scale_max) * 100.0)
        rows.append(
            f'<div class="cg-metric-row">'
            f'<div class="cg-metric-head">'
            f'<span><span class="cg-metric-name">{_esc(label)}</span>'
            f'<span class="cg-metric-badge" style="background:{palette["fill"]};'
            f'color:{palette["text"]};border:1px solid {palette["stroke"]};">{_esc(state)}</span></span>'
            f'<span style="font-weight:800;color:#0F172A;">{val:{fmt}}{_esc(unit)}</span>'
            f"</div>"
            f'<div class="cg-bar-track">'
            f'<div class="cg-bar-fill" style="width:{pct:.1f}%;background:{palette["badge"]};"></div>'
            f'<div class="cg-tick" style="left:{w_pos:.1f}%;" title="Warning ≥ {th["warning"]}{unit}"></div>'
            f'<div class="cg-tick" style="left:{d_pos:.1f}%;" title="Degraded ≥ {th["degraded"]}{unit}"></div>'
            f'<div class="cg-tick" style="left:{c_pos:.1f}%;" title="Critical ≥ {th["critical"]}{unit}"></div>'
            f"</div>"
            f'<div class="cg-tick-legend">'
            f'<span>0</span>'
            f'<span>Warn {th["warning"]:g} · Deg {th["degraded"]:g} · Crit {th["critical"]:g}{_esc(unit)}</span>'
            f"</div>"
            f"</div>"
        )
    return "".join(rows)


def build_action_gates_html(decision: dict) -> str:
    """Render the 7-action policy/safety gatekeeper board."""
    selected = decision["decision"]
    rejected_map = {item["action"]: item["reason"] for item in decision["rejected_actions"]}
    cards = []
    for action in ACTIONS:
        meta = ACTION_META[action]
        if action == selected:
            cls = "cg-gate cg-gate-selected"
            style = f"border-color:{meta['color']}; background:{meta['bg']};"
            tag = "SELECTED"
            tag_style = f"background:{meta['color']}; color:#FFFFFF;"
            reason = meta["plain"]
        elif action in rejected_map:
            code = rejected_map[action]
            cls = "cg-gate cg-gate-blocked"
            style = ""
            tag = "BLOCKED"
            tag_style = "background:#DC2626; color:#FFFFFF;"
            reason = REJECTION_PLAIN.get(code, code)
        else:
            cls = "cg-gate cg-gate-allowed"
            style = ""
            tag = "ALLOWED"
            tag_style = "background:#E2E8F0; color:#334155;"
            reason = f"Safe & permitted ({meta['risk_note'].lower()})"
        cards.append(
            f'<div class="{cls}" style="{style}">'
            f'<span class="cg-gate-tag" style="{tag_style}">{_esc(tag)}</span>'
            f'<div class="cg-gate-name">{_esc(action)}</div>'
            f'<div class="cg-gate-reason">{_esc(reason)}</div>'
            f"</div>"
        )
    return '<div class="cg-gate-grid">' + "".join(cards) + "</div>"


def build_readiness_checklist_html(readiness: dict) -> str:
    """Render the 4 readiness checks with exact weights and pass/fail badges."""
    labels = {
        "standby_health": ("Standby backup server available", READINESS_WEIGHTS["standby_health"]),
        "replication_health": ("Data replication healthy", READINESS_WEIGHTS["replication_health"]),
        "migration_safety": ("No live migration running", READINESS_WEIGHTS["migration_safety"]),
        "policy_availability": ("Failover permitted by policy", READINESS_WEIGHTS["policy_availability"]),
    }
    rows = []
    for key, (label, weight) in labels.items():
        passed = readiness["factors"][key] >= 0.5
        badge_bg = "#ECFDF5" if passed else "#FEF2F2"
        badge_fg = "#065F46" if passed else "#991B1B"
        badge_txt = "PASS" if passed else "FAIL"
        contrib = weight * readiness["factors"][key]
        rows.append(
            f'<div class="cg-check-row">'
            f'<span><strong>{_esc(label)}</strong> '
            f'<span style="color:#64748B;font-size:0.76rem;">(weight {weight:.2f})</span></span>'
            f'<span><span style="background:{badge_bg};color:{badge_fg};padding:0.12rem 0.5rem;'
            f'border-radius:999px;font-weight:800;font-size:0.72rem;margin-right:0.4rem;">'
            f'{badge_txt}</span><strong>+{contrib:.2f}</strong></span>'
            f"</div>"
        )
    return "".join(rows)


def build_impact_bars_chart(impact: dict) -> alt.Chart:
    """Horizontal bar showing each weighted contribution to business impact."""
    weights = {
        "criticality": ("Service criticality", 0.40),
        "affected_users": ("Affected users", 0.25),
        "transaction_importance": ("Transaction importance", 0.20),
        "sla_severity": ("SLA urgency", 0.15),
    }
    rows = []
    for key, (label, w) in weights.items():
        raw = float(impact["factors"][key])
        rows.append(
            {
                "Factor": label,
                "Raw value": raw,
                "Weight": w,
                "Weighted contribution": round(raw * w, 4),
            }
        )
    df = pd.DataFrame(rows)
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=6, color="#D97706", size=22)
        .encode(
            x=alt.X(
                "Weighted contribution:Q",
                scale=alt.Scale(domain=[0, 0.42]),
                title="Points added to Impact Score (max 1.00)",
                axis=alt.Axis(titleLimit=300),
            ),
            y=alt.Y(
                "Factor:N",
                sort=None,
                title=None,
                axis=alt.Axis(labelLimit=220, labelFontSize=12),
            ),
            tooltip=[
                alt.Tooltip("Factor:N"),
                alt.Tooltip("Raw value:Q", format=".2f"),
                alt.Tooltip("Weight:Q", format=".2f"),
                alt.Tooltip("Weighted contribution:Q", format=".3f"),
            ],
        )
        .properties(height=185, padding={"left": 6, "right": 12, "top": 8, "bottom": 6})
        .configure_view(stroke=None)
    )


def build_rca_candidates_chart(result: dict, scenario: Scenario, show_truth: bool) -> tuple[alt.Chart, int] | None:
    """Horizontal bar chart of g3 root-cause candidate scores with explicit height."""
    candidates = result["root_cause"]["candidates"]
    if not candidates:
        return None
    truth = scenario.ground_truth_root_cause
    rows = []
    for idx, c in enumerate(candidates, start=1):
        label = f"#{idx} {c['resource_id']}"
        if show_truth and truth and c["resource_id"] == truth:
            label += " ★"
        dist_val = int(c["distance"])
        rows.append(
            {
                "Candidate": label,
                "Resource ID": c["resource_id"],
                "Score": float(c["score"]),
                "Hops": f"{dist_val} {'hop' if dist_val == 1 else 'hops'}",
                "Status": c["status"],
                "True cause": "Yes" if (show_truth and c["resource_id"] == truth) else "No",
            }
        )
    df = pd.DataFrame(rows)
    chart_h = max(210, len(df) * 48 + 90)
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=6, size=26)
        .encode(
            x=alt.X(
                "Score:Q",
                scale=alt.Scale(domain=[0, 1.05]),
                title="Heuristic ranking score (0–1)",
                axis=alt.Axis(titleLimit=280),
            ),
            y=alt.Y(
                "Candidate:N",
                sort=alt.EncodingSortField(field="Score", order="descending"),
                title=None,
                axis=alt.Axis(labelLimit=220, labelFontSize=12, labelFontWeight="bold"),
            ),
            color=alt.Color(
                "Status:N",
                scale=alt.Scale(
                    domain=["NORMAL", "WARNING", "DEGRADED", "CRITICAL"],
                    range=["#10B981", "#F59E0B", "#F97316", "#EF4444"],
                ),
                legend=alt.Legend(title="State", orient="top", labelLimit=180),
            ),
            tooltip=["Resource ID:N", alt.Tooltip("Score:Q", format=".4f"), "Hops:N", "Status:N"],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(align="left", dx=6, fontWeight="bold", fontSize=11.5, color="#0F172A")
        .encode(
            x=alt.X("Score:Q", title=None),
            y=alt.Y("Candidate:N", sort=alt.EncodingSortField(field="Score", order="descending"), title=None),
            text=alt.Text("Score:Q", format=".2f"),
        )
    )
    chart = (
        (bars + labels)
        .properties(height=chart_h - 45, padding={"left": 6, "right": 28, "top": 8, "bottom": 6})
        .configure_view(stroke=None)
    )
    return chart, chart_h


def build_rq1_overall_chart(rq1_df: pd.DataFrame) -> alt.Chart:
    """Bar chart with Wilson 95% CI error bars for RQ1 overall top-1 accuracy."""
    overall = rq1_df[rq1_df["stratum"] == "ALL"].copy()
    overall["DepthLabel"] = overall["dependency_depth"].map(
        lambda d: f"k = {d} ({'target only' if d == 0 else f'{d} hop' if d == 1 else f'{d} hops'})"
    )
    overall["pct"] = overall["top1_rca_accuracy"] * 100
    overall["lo"] = overall["top1_wilson_95_lower"] * 100
    overall["hi"] = overall["top1_wilson_95_upper"] * 100

    bars = (
        alt.Chart(overall)
        .mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=56)
        .encode(
            x=alt.X(
                "DepthLabel:N",
                title="Dependency search radius (k)",
                axis=alt.Axis(labelAngle=0, labelLimit=180),
            ),
            y=alt.Y(
                "pct:Q",
                scale=alt.Scale(domain=[0, 100]),
                title="Top-1 root-cause match (%)",
                axis=alt.Axis(titleLimit=260),
            ),
            color=alt.Color(
                "DepthLabel:N",
                scale=alt.Scale(range=["#94A3B8", "#3B82F6", "#1D4ED8"]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("DepthLabel:N", title="Radius"),
                alt.Tooltip("pct:Q", title="Top-1 (%)", format=".1f"),
                alt.Tooltip("lo:Q", title="95% CI low (%)", format=".1f"),
                alt.Tooltip("hi:Q", title="95% CI high (%)", format=".1f"),
                alt.Tooltip("mean_resources_examined:Q", title="Avg nodes checked", format=".2f"),
            ],
        )
    )
    err = (
        alt.Chart(overall)
        .mark_errorbar(color="#0F172A", thickness=2)
        .encode(
            x=alt.X("DepthLabel:N", title=None),
            y=alt.Y("lo:Q", title=None),
            y2=alt.Y2("hi:Q", title=None),
        )
    )
    labels = (
        alt.Chart(overall)
        .mark_text(dy=-14, fontWeight="bold", fontSize=13, color="#0F172A")
        .encode(
            x=alt.X("DepthLabel:N", title=None),
            y=alt.Y("hi:Q", title=None),
            text=alt.Text("pct:Q", format=".1f"),
        )
    )
    return (bars + err + labels).properties(height=300).configure_view(stroke=None)


def build_rq1_stratum_heatmap(rq1_df: pd.DataFrame) -> alt.Chart:
    """Dramatic heatmap of Top-1 accuracy by true cause distance vs search radius k."""
    strata = rq1_df[rq1_df["stratum"].str.startswith("cause_distance_")].copy()
    strata["Distance"] = strata["stratum"].str.replace("cause_distance_", "").map(
        lambda s: f"{s} hop" if s == "1" else f"{s} hops"
    )
    strata["Radius"] = strata["dependency_depth"].map(lambda d: f"k = {d}")
    strata["Accuracy %"] = (strata["top1_rca_accuracy"] * 100).round(1)
    strata["Label"] = strata["Accuracy %"].map(lambda v: f"{v:.0f}%")

    base = alt.Chart(strata).encode(
        x=alt.X(
            "Distance:N",
            sort=["0 hops", "1 hop", "2 hops", "3 hops", "4 hops"],
            title="True cause distance from target",
            axis=alt.Axis(labelAngle=0, labelLimit=140),
        ),
        y=alt.Y("Radius:N", sort=["k = 0", "k = 1", "k = 2"], title="Search radius"),
    )
    rects = base.mark_rect(cornerRadius=6, stroke="#FFFFFF", strokeWidth=3).encode(
        color=alt.Color(
            "Accuracy %:Q",
            scale=alt.Scale(domain=[0, 100], range=["#FEE2E2", "#10B981"]),
            legend=alt.Legend(title="Top-1 (%)"),
        ),
        tooltip=[
            "Radius:N",
            "Distance:N",
            alt.Tooltip("Accuracy %:Q", format=".1f"),
            alt.Tooltip("incident_scenarios:Q", title="Scenarios (n)"),
            alt.Tooltip("mean_resources_examined:Q", title="Avg nodes checked", format=".2f"),
        ],
    )
    text = base.mark_text(fontWeight="bold", fontSize=14).encode(
        text="Label:N",
        color=alt.condition(alt.datum["Accuracy %"] >= 50, alt.value("#064E3B"), alt.value("#991B1B")),
    )
    return (rects + text).properties(height=230).configure_view(stroke=None)


def build_rq1_resources_chart(rq1_df: pd.DataFrame) -> alt.Chart:
    overall = rq1_df[rq1_df["stratum"] == "ALL"].copy()
    overall["Radius"] = overall["dependency_depth"].map(lambda d: f"k = {d}")
    bars = (
        alt.Chart(overall)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=56, color="#0D9488")
        .encode(
            x=alt.X("Radius:N", title="Search radius", axis=alt.Axis(labelAngle=0, labelLimit=120)),
            y=alt.Y(
                "mean_resources_examined:Q",
                scale=alt.Scale(domain=[0, 7.6]),
                title="Mean nodes examined",
                axis=alt.Axis(titleLimit=240),
            ),
            tooltip=[
                "Radius:N",
                alt.Tooltip("mean_resources_examined:Q", title="Mean nodes", format=".2f"),
                alt.Tooltip("mean_decision_latency_ms:Q", title="Mean latency (ms)", format=".3f"),
            ],
        )
    )
    labels = (
        alt.Chart(overall)
        .mark_text(dy=-10, fontWeight="bold", fontSize=13, color="#0F172A")
        .encode(
            x=alt.X("Radius:N", title=None),
            y=alt.Y("mean_resources_examined:Q", title=None),
            text=alt.Text("mean_resources_examined:Q", format=".2f"),
        )
    )
    return (bars + labels).properties(height=300).configure_view(stroke=None)


def build_rq2_matrix_html(rq2_df: pd.DataFrame) -> str:
    """Visual table explaining each controlled RQ2 test case."""
    case_notes = {
        "A_baseline": ("All systems go", "High impact, healthy standby & replication, policy allows failover"),
        "B_standby_unavailable": ("Standby turned OFF", "Drops readiness from 1.00 → 0.65; failover unsafe"),
        "C_low_business_impact": ("Criticality set LOW", "Drops impact from 0.81 → 0.21; intervention not justified"),
        "D_failover_forbidden": ("Policy blocks failover", "Hard policy gate rejects failover despite 0.80 readiness"),
        "E_replication_unhealthy": ("Replication unhealthy", "Sync risk blocks failover; drops readiness to 0.75"),
        "F_migration_active": ("Migration in progress", "Active migration blocks failover; drops readiness to 0.80"),
    }
    rows = []
    for _, r in rq2_df.iterrows():
        cname = str(r["case"])
        title, desc = case_notes.get(cname, (cname, ""))
        action = str(r["decision"])
        am = ACTION_META.get(action, ACTION_META["MONITOR"])
        match_ok = bool(r["oracle_match"])
        viol = bool(r["policy_violation"])
        rows.append(
            f"<tr>"
            f'<td style="padding:0.65rem 0.75rem;border-bottom:1px solid #E2E8F0;">'
            f'<strong>{_esc(title)}</strong><div style="font-size:0.78rem;color:#64748B;">{_esc(desc)}</div></td>'
            f'<td style="padding:0.65rem;border-bottom:1px solid #E2E8F0;text-align:center;">'
            f'<strong>{float(r["readiness_score"]):.2f}</strong></td>'
            f'<td style="padding:0.65rem;border-bottom:1px solid #E2E8F0;text-align:center;">'
            f'<strong>{float(r["impact_score"]):.2f}</strong></td>'
            f'<td style="padding:0.65rem;border-bottom:1px solid #E2E8F0;text-align:center;">'
            f'<span style="background:{am["bg"]};color:{am["color"]};border:1px solid {am["border"]};'
            f'padding:0.2rem 0.65rem;border-radius:999px;font-weight:800;font-size:0.78rem;">'
            f'{_esc(action)}</span></td>'
            f'<td style="padding:0.65rem;border-bottom:1px solid #E2E8F0;text-align:center;font-weight:700;'
            f'color:{"#059669" if match_ok else "#DC2626"};">{"Match ✓" if match_ok else "Mismatch"}</td>'
            f'<td style="padding:0.65rem;border-bottom:1px solid #E2E8F0;text-align:center;font-weight:700;'
            f'color:{"#059669" if not viol else "#DC2626"};">{"None (0)" if not viol else "Violation"}</td>'
            f"</tr>"
        )
    return (
        '<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;overflow-x:auto;">'
        '<table style="width:100%;border-collapse:collapse;font-size:0.88rem;">'
        '<thead><tr style="background:#F8FAFC;color:#475569;text-align:left;font-size:0.75rem;'
        'text-transform:uppercase;letter-spacing:0.04em;">'
        '<th style="padding:0.65rem 0.75rem;border-bottom:1px solid #CBD5E1;">Controlled change vs Baseline A</th>'
        '<th style="padding:0.65rem;border-bottom:1px solid #CBD5E1;text-align:center;">Readiness (g4)</th>'
        '<th style="padding:0.65rem;border-bottom:1px solid #CBD5E1;text-align:center;">Impact (g5)</th>'
        '<th style="padding:0.65rem;border-bottom:1px solid #CBD5E1;text-align:center;">Chosen Action (g6)</th>'
        '<th style="padding:0.65rem;border-bottom:1px solid #CBD5E1;text-align:center;">Expected?</th>'
        '<th style="padding:0.65rem;border-bottom:1px solid #CBD5E1;text-align:center;">Policy Violation?</th>'
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )


def build_rq3_comparison_chart(rq3_df: pd.DataFrame) -> alt.Chart:
    """Compare action-producing methods on rubric conformance and policy violations."""
    sub = rq3_df[rq3_df["oracle_conformance_rate"].notna()].copy()
    melted = pd.DataFrame(
        [
            {
                "Method": row["method"],
                "Metric": "Rubric agreement",
                "Value": float(row["oracle_conformance_rate"]) * 100.0,
                "Label": f"{float(row['oracle_conformance_rate']) * 100.0:.1f}%",
            }
            for _, row in sub.iterrows()
        ]
        + [
            {
                "Method": row["method"],
                "Metric": "Policy violations",
                "Value": float(row["independently_checked_policy_violation_rate"]) * 100.0,
                "Label": f"{float(row['independently_checked_policy_violation_rate']) * 100.0:.1f}%",
            }
            for _, row in sub.iterrows()
        ]
    )
    bars = (
        alt.Chart(melted)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
        .encode(
            x=alt.X("Metric:N", title=None, axis=alt.Axis(labelAngle=0, labelLimit=240, labelFontSize=12)),
            xOffset="Method:N",
            y=alt.Y(
                "Value:Q",
                scale=alt.Scale(domain=[0, 100]),
                title="Share of 500 scenarios (%)",
                axis=alt.Axis(titleLimit=260),
            ),
            color=alt.Color(
                "Method:N",
                scale=alt.Scale(domain=["CloudGuardian", "Fixed-rule"], range=["#2563EB", "#94A3B8"]),
                legend=alt.Legend(orient="top", labelLimit=200),
            ),
            tooltip=["Method:N", "Metric:N", alt.Tooltip("Value:Q", format=".1f")],
        )
    )
    labels = (
        alt.Chart(melted)
        .mark_text(dy=-8, fontWeight="bold", fontSize=11.5, color="#0F172A")
        .encode(
            x=alt.X("Metric:N", title=None),
            xOffset="Method:N",
            y=alt.Y("Value:Q", title=None),
            text="Label:N",
        )
    )
    return (bars + labels).properties(height=300).configure_view(stroke=None)


def build_rq3_family_chart(rq3_family_df: pd.DataFrame, metric: str = "oracle_conformance_rate") -> alt.Chart:
    """Per-family grouped bar chart across the 8 scenario families."""
    df = rq3_family_df.copy()
    df["FamilyLabel"] = df["family"].str.replace("_", " ").str.title()
    df["Pct"] = df[metric] * 100.0
    title = "Rubric agreement (%)" if metric == "oracle_conformance_rate" else "Policy violations (%)"
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            y=alt.Y("FamilyLabel:N", title=None, axis=alt.Axis(labelLimit=260, labelFontSize=12)),
            yOffset="method:N",
            x=alt.X("Pct:Q", scale=alt.Scale(domain=[0, 100]), title=title, axis=alt.Axis(titleLimit=240)),
            color=alt.Color(
                "method:N",
                scale=alt.Scale(domain=["CloudGuardian", "Fixed-rule"], range=["#2563EB", "#CBD5E1"]),
                legend=alt.Legend(orient="top", title="Method", labelLimit=200),
            ),
            tooltip=[
                alt.Tooltip("FamilyLabel:N", title="Family"),
                alt.Tooltip("method:N", title="Method"),
                alt.Tooltip("Pct:Q", title=title, format=".1f"),
                alt.Tooltip("scenario_count:Q", title="Scenarios (n)"),
            ],
        )
        .properties(height=390)
        .configure_view(stroke=None)
    )


def build_rq4_latency_chart(rq4_df: pd.DataFrame) -> alt.Chart:
    """Layered p50/p95/mean pipeline latency vs flat graph traversal time."""
    df = rq4_df.copy()
    band = (
        alt.Chart(df)
        .mark_area(color="#BFDBFE", opacity=0.45)
        .encode(
            x=alt.X("graph_size:Q", title="Total resources in graph (N)"),
            y=alt.Y("pipeline_latency_ms_p50:Q", title="Local execution time (ms)", axis=alt.Axis(titleLimit=260)),
            y2=alt.Y2("pipeline_latency_ms_p95:Q", title=None),
            tooltip=[
                alt.Tooltip("graph_size:Q", title="Graph size"),
                alt.Tooltip("pipeline_latency_ms_p50:Q", title="Pipeline p50 (ms)", format=".3f"),
                alt.Tooltip("pipeline_latency_ms_mean:Q", title="Pipeline mean (ms)", format=".3f"),
                alt.Tooltip("pipeline_latency_ms_p95:Q", title="Pipeline p95 (ms)", format=".3f"),
                alt.Tooltip("graph_traversal_ms_mean:Q", title="Traversal mean (ms)", format=".4f"),
            ],
        )
    )
    lines_df = pd.DataFrame(
        [
            {"graph_size": r["graph_size"], "Series": "Pipeline p95", "ms": r["pipeline_latency_ms_p95"]}
            for _, r in df.iterrows()
        ]
        + [
            {"graph_size": r["graph_size"], "Series": "Pipeline mean", "ms": r["pipeline_latency_ms_mean"]}
            for _, r in df.iterrows()
        ]
        + [
            {"graph_size": r["graph_size"], "Series": "Traversal mean", "ms": r["graph_traversal_ms_mean"]}
            for _, r in df.iterrows()
        ]
    )
    lines = (
        alt.Chart(lines_df)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("graph_size:Q", title=None),
            y=alt.Y("ms:Q", title=None),
            color=alt.Color(
                "Series:N",
                scale=alt.Scale(
                    domain=["Pipeline p95", "Pipeline mean", "Traversal mean"],
                    range=["#60A5FA", "#1D4ED8", "#0D9488"],
                ),
                legend=alt.Legend(orient="top", labelLimit=300, title="Series (shaded = p50–p95)"),
            ),
            tooltip=["graph_size:Q", "Series:N", alt.Tooltip("ms:Q", format=".4f")],
        )
    )
    return (band + lines).properties(height=320).configure_view(stroke=None)


def build_ablation_chart(ablation_df: pd.DataFrame) -> alt.Chart:
    """Grouped horizontal bars showing agreement vs policy violations under stage ablations."""
    order = ablation_df["variant"].tolist()
    melted = pd.DataFrame(
        [
            {
                "Variant": row["variant"],
                "Metric": "Rubric agreement (%)",
                "Value": float(row["oracle_conformance_rate"]) * 100.0,
                "Flipped": int(row["decisions_changed_vs_full"]),
            }
            for _, row in ablation_df.iterrows()
        ]
        + [
            {
                "Variant": row["variant"],
                "Metric": "Policy violations (%)",
                "Value": float(row["policy_violation_rate"]) * 100.0,
                "Flipped": int(row["decisions_changed_vs_full"]),
            }
            for _, row in ablation_df.iterrows()
        ]
    )
    bars = (
        alt.Chart(melted)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            y=alt.Y("Variant:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=12)),
            yOffset="Metric:N",
            x=alt.X("Value:Q", scale=alt.Scale(domain=[0, 108]), title="Share of 500 holdout scenarios (%)"),
            color=alt.Color(
                "Metric:N",
                scale=alt.Scale(
                    domain=["Rubric agreement (%)", "Policy violations (%)"],
                    range=["#2563EB", "#DC2626"],
                ),
                legend=alt.Legend(orient="top", labelLimit=240, title=None),
            ),
            tooltip=["Variant:N", "Metric:N", alt.Tooltip("Value:Q", format=".1f"), "Flipped:Q"],
        )
    )
    labels = (
        alt.Chart(melted)
        .mark_text(align="left", dx=4, fontWeight="bold", fontSize=10, color="#0F172A")
        .encode(
            y=alt.Y("Variant:N", sort=order, title=None),
            yOffset="Metric:N",
            x=alt.X("Value:Q", title=None),
            text=alt.Text("Value:Q", format=".1f"),
        )
    )
    return (bars + labels).properties(height=340, padding={"right": 26}).configure_view(stroke=None)


def build_sensitivity_chart(sensitivity_df: pd.DataFrame) -> alt.Chart:
    """Horizontal bar chart of rubric agreement under ±10% cutoff perturbations."""
    df = sensitivity_df.copy()
    df["Pct"] = df["oracle_conformance_rate"] * 100.0
    order = df["variant"].tolist()
    default_pct = float(df.loc[df["variant"] == "Default cutoffs", "Pct"].iloc[0]) if (df["variant"] == "Default cutoffs").any() else 82.4
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=5, size=20)
        .encode(
            y=alt.Y("variant:N", sort=order, title=None, axis=alt.Axis(labelLimit=240, labelFontSize=12)),
            x=alt.X("Pct:Q", scale=alt.Scale(domain=[0, 100]), title="Rubric agreement (%) — 0.0% policy violations across all runs"),
            color=alt.condition(
                alt.datum.variant == "Default cutoffs",
                alt.value("#2563EB"),
                alt.value("#0D9488"),
            ),
            tooltip=[
                alt.Tooltip("variant:N", title="Setting"),
                alt.Tooltip("description:N", title="Threshold(s)"),
                alt.Tooltip("Pct:Q", title="Agreement (%)", format=".1f"),
                alt.Tooltip("decisions_changed_vs_full:Q", title="Flipped vs default"),
                alt.Tooltip("policy_violation_rate:Q", title="Violations", format=".1%"),
            ],
        )
    )
    rule = (
        alt.Chart(pd.DataFrame({"x": [default_pct]}))
        .mark_rule(color="#1E3A8A", strokeDash=[5, 4], strokeWidth=1.8)
        .encode(x="x:Q")
    )
    labels = (
        alt.Chart(df)
        .mark_text(align="right", dx=-8, fontWeight="bold", fontSize=11, color="#FFFFFF")
        .encode(
            y=alt.Y("variant:N", sort=order, title=None),
            x=alt.X("Pct:Q", title=None),
            text=alt.Text("Pct:Q", format=".1f"),
        )
    )
    return (bars + rule + labels).properties(height=360, padding={"right": 16}).configure_view(stroke=None)


def build_g6_decision_flow_html() -> str:
    """Visual filter-then-prioritize flow card for stage g6."""
    steps = [
        ("HARD GATE", "Admissibility Filter", "Remove actions blocked by policy, allow-list, standby, replication, migration, scaling, or rollback prerequisites.", "#DC2626", "#FEF2F2", "#FECACA"),
        ("RULE 1", "Severity Check", "If state is NORMAL → NO_ACTION. If state is WARNING → MONITOR.", "#0284C7", "#F0F9FF", "#BAE6FD"),
        ("RULE 2", "Business Impact Floor", "If business impact B < 0.35 → MONITOR (avoid risky changes on low-impact incidents).", "#D97706", "#FFFBEB", "#FDE68A"),
        ("RULE 3", "Ambiguity Escalation", "If top-2 DEGRADED/CRITICAL suspects are within 0.04 points → ESCALATE to humans.", "#7C3AED", "#F5F3FF", "#DDD6FE"),
        ("RULE 4", "Target Self-Fault", "If the #1 suspect is the target resource itself → RESTART (if allowed).", "#EA580C", "#FFF7ED", "#FED7AA"),
        ("RULE 5", "Safe High-Impact Failover", "If FAILOVER is admissible AND B ≥ 0.60 AND Q ≥ 0.65 → FAILOVER.", "#DC2626", "#FEF2F2", "#FECACA"),
        ("RULE 6", "Ordered Fallback", "Otherwise pick the first admissible option: SCALE → ROLLBACK → RESTART → ESCALATE → MONITOR.", "#059669", "#ECFDF5", "#A7F3D0"),
    ]
    blocks = []
    for idx, (tag, title, desc, color, bg, border) in enumerate(steps):
        blocks.append(
            f'<div style="background:{bg}; border:1.5px solid {border}; border-left:5px solid {color}; '
            f'border-radius:10px; padding:0.58rem 0.85rem; display:flex; gap:0.75rem; align-items:flex-start;">'
            f'<span style="background:{color}; color:#FFFFFF; font-size:0.66rem; font-weight:800; '
            f'padding:0.16rem 0.48rem; border-radius:999px; white-space:nowrap; margin-top:0.12rem;">{_esc(tag)}</span>'
            f'<div><div style="font-size:0.9rem; font-weight:800; color:#0F172A;">{_esc(title)}</div>'
            f'<div style="font-size:0.82rem; color:#334155; line-height:1.38;">{_esc(desc)}</div></div>'
            f"</div>"
        )
        if idx < len(steps) - 1:
            blocks.append('<div style="text-align:center; color:#64748B; font-size:0.95rem; line-height:1; margin:0.15rem 0;">↓</div>')
    return '<div style="width:100%; margin:0.4rem 0 0.9rem 0;">' + "".join(blocks) + "</div>"


def build_worked_trace_html(trace: dict) -> str:
    """Compact visual end-to-end trace card for B_standby_unavailable."""
    if not trace:
        return ""
    out = trace["pipeline_output"]
    tm = trace["inputs"]["target_metrics"]
    cands = out["root_cause"]["candidates"]
    cand_txt = " · ".join(f"#{i+1} {c['resource_id']} = {c['score']:.4f} (d={c['distance']})" for i, c in enumerate(cands))
    rej_txt = ", ".join(f"{r['action']} ({r['reason']})" for r in out["decision"]["rejected_actions"]) or "None"
    adm_txt = ", ".join(out["decision"]["admissible_actions"])
    rows = [
        ("Input", f"Target {trace['inputs']['target']} (CPU {tm['cpu']:.1f}%, mem {tm['memory']:.1f}%, lat {tm['latency_ms']:.1f} ms, err {tm['error_rate']:.2f}%); standby=False, replication=True, migration=False, criticality=HIGH (0.85/0.85/0.85)."),
        ("g1 Evidence", f"{out['number_of_resources_examined']} nodes in N₂; abnormal dependency: {', '.join(out['evidence']['abnormal_dependencies']) or 'None'}."),
        ("g2 Situation", f"{out['situation']['state']} ({', '.join(out['situation']['reasons'])})."),
        ("g3 Ranking", cand_txt),
        ("g4 Readiness", f"Q = {out['readiness']['readiness_score']:.2f} (standby=0, replication=1, no_migration=1, failover_policy=1)."),
        ("g5 Impact", f"B = {out['business_impact']['impact_score']:.2f} ({out['business_impact']['impact_level']}; crit 0.75, users/tx/SLA 0.85)."),
        ("g6 Decision", f"Rejected: {rej_txt} | Admissible: {adm_txt} | Selected: {out['decision']['decision']} (score {out['decision']['decision_score']:.4f}, policy violation: {trace['independent_policy_violation']})."),
        ("g7 Explain", out["recommendation"]["text"].replace("\n\n", " ").replace("\n", " ")),
    ]
    trs = "".join(
        f'<tr><td style="padding:0.5rem 0.7rem;border-bottom:1px solid #E2E8F0;font-weight:800;color:#1E3A8A;white-space:nowrap;vertical-align:top;">{_esc(k)}</td>'
        f'<td style="padding:0.5rem 0.7rem;border-bottom:1px solid #E2E8F0;font-size:0.84rem;color:#1E293B;line-height:1.42;">{_esc(v)}</td></tr>'
        for k, v in rows
    )
    return (
        '<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;overflow-x:auto;">'
        '<table style="width:100%;border-collapse:collapse;">'
        f"<tbody>{trs}</tbody></table></div>"
    )
