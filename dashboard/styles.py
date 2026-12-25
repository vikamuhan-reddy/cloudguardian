"""Custom CSS design system for the CloudGuardian visual explainer dashboard."""

from __future__ import annotations

DASHBOARD_CSS = """
<style>
  .block-container,
  [data-testid="stMainBlockContainer"] {
    padding-top: 4.5rem !important;
    padding-bottom: 2.5rem !important;
    max-width: 1320px;
  }
  section[data-testid="stSidebar"] {
    min-width: 290px !important;
    max-width: 315px !important;
  }

  /* Hero card */
  .cg-hero {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 58%, #0F766E 100%);
    color: #F8FAFC;
    border-radius: 18px;
    padding: 1.75rem 2rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 12px 30px rgba(15, 23, 42, 0.14);
    border: 1px solid rgba(255,255,255,0.12);
  }
  .cg-hero-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
    margin-bottom: 0.6rem;
  }
  .cg-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.25rem 0.7rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    letter-spacing: 0.02em;
    background: rgba(255,255,255,0.14);
    color: #E2E8F0;
    border: 1px solid rgba(255,255,255,0.22);
  }
  .cg-pill-amber {
    background: rgba(245, 158, 11, 0.2);
    color: #FEF3C7;
    border-color: rgba(251, 191, 36, 0.45);
  }
  .cg-hero h1 {
    margin: 0.1rem 0 0.35rem 0;
    font-size: 2.05rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: #FFFFFF;
    line-height: 1.15;
  }
  .cg-hero p {
    margin: 0;
    font-size: 1.02rem;
    color: #DBEAFE;
    max-width: 780px;
    line-height: 1.5;
  }

  /* Soft surface cards */
  .cg-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 1.05rem 1.2rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    height: 100%;
  }
  .cg-card-tight {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.85rem 1rem;
    box-shadow: 0 1px 6px rgba(15, 23, 42, 0.04);
  }
  .cg-card-muted {
    background: #F1F5F9;
    border: 1px solid #CBD5E1;
    border-radius: 12px;
    padding: 0.85rem 1rem;
  }
  .cg-callout {
    background: #EFF6FF;
    border-left: 4px solid #2563EB;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    color: #1E3A8A;
    font-size: 0.93rem;
    line-height: 1.48;
  }
  .cg-callout-warn {
    background: #FFFBEB;
    border-left: 4px solid #D97706;
    border-radius: 8px;
    padding: 0.72rem 0.95rem;
    color: #78350F;
    font-size: 0.88rem;
    line-height: 1.45;
  }
  .cg-callout-ok {
    background: #ECFDF5;
    border-left: 4px solid #059669;
    border-radius: 8px;
    padding: 0.8rem 1rem;
    color: #065F46;
    font-size: 0.92rem;
    line-height: 1.45;
  }

  /* KPI Grid */
  .cg-kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.85rem;
    margin: 0.8rem 0 1.2rem 0;
  }
  @media (max-width: 900px) {
    .cg-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .cg-kpi {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid var(--accent, #2563EB);
    border-radius: 12px;
    padding: 0.9rem 1rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
  }
  .cg-kpi-label {
    font-size: 0.75rem;
    font-weight: 700;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.25rem;
  }
  .cg-kpi-value {
    font-size: 1.65rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.15;
    letter-spacing: -0.02em;
  }
  .cg-kpi-sub {
    font-size: 0.8rem;
    color: #475569;
    margin-top: 0.25rem;
    line-height: 1.35;
  }

  /* 7-stage horizontal pipeline ribbon */
  .cg-pipeline {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    gap: 0.5rem;
    margin: 0.7rem 0 1rem 0;
  }
  @media (max-width: 1050px) {
    .cg-pipeline { grid-template-columns: repeat(4, minmax(0, 1fr)); }
  }
  @media (max-width: 640px) {
    .cg-pipeline { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .cg-stage {
    position: relative;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 4px solid var(--sc, #2563EB);
    border-radius: 12px;
    padding: 0.72rem 0.68rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    gap: 0.24rem;
    min-height: 112px;
  }
  .cg-stage-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .cg-stage-id {
    font-size: 0.72rem;
    font-weight: 800;
    color: var(--sc, #2563EB);
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    padding: 0.1rem 0.42rem;
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  .cg-stage-num {
    width: 20px;
    height: 20px;
    border-radius: 999px;
    background: var(--sc, #2563EB);
    color: #FFFFFF;
    font-size: 0.7rem;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .cg-stage-title {
    font-size: 0.9rem;
    font-weight: 750;
    color: #0F172A;
    margin-top: 0.1rem;
  }
  .cg-stage-sub {
    font-size: 0.74rem;
    color: #64748B;
    line-height: 1.3;
  }
  .cg-stage-val {
    margin-top: auto;
    padding-top: 0.35rem;
    border-top: 1px dashed #E2E8F0;
    font-size: 0.76rem;
    font-weight: 700;
    color: #0F172A;
    word-break: break-word;
  }

  /* Verdict banner */
  .cg-verdict {
    border-radius: 14px;
    padding: 1.05rem 1.3rem;
    border: 1.5px solid var(--vb, #CBD5E1);
    background: var(--vbg, #FFFFFF);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
    margin-bottom: 0.9rem;
  }
  .cg-verdict-badge {
    display: inline-block;
    padding: 0.32rem 0.85rem;
    border-radius: 999px;
    background: var(--vc, #2563EB);
    color: #FFFFFF;
    font-size: 0.82rem;
    font-weight: 800;
    letter-spacing: 0.04em;
    margin-bottom: 0.25rem;
  }
  .cg-verdict-title {
    font-size: 1.28rem;
    font-weight: 800;
    color: #0F172A;
    margin: 0.1rem 0 0.2rem 0;
  }
  .cg-verdict-desc {
    font-size: 0.92rem;
    color: #334155;
    margin: 0;
    line-height: 1.45;
  }

  /* Metric threshold bars */
  .cg-metric-row {
    margin-bottom: 0.78rem;
  }
  .cg-metric-head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 0.22rem;
    font-size: 0.85rem;
  }
  .cg-metric-name {
    font-weight: 700;
    color: #1E293B;
  }
  .cg-metric-badge {
    font-size: 0.68rem;
    font-weight: 700;
    padding: 0.08rem 0.45rem;
    border-radius: 999px;
    margin-left: 0.4rem;
    vertical-align: middle;
  }
  .cg-bar-track {
    position: relative;
    height: 11px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: visible;
  }
  .cg-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.25s ease;
  }
  .cg-tick {
    position: absolute;
    top: -3px;
    width: 2px;
    height: 17px;
    background: rgba(15, 23, 42, 0.35);
    border-radius: 1px;
  }
  .cg-tick-legend {
    display: flex;
    justify-content: space-between;
    font-size: 0.7rem;
    color: #64748B;
    margin-top: 0.2rem;
  }

  /* Action gatekeeper grid */
  .cg-gate-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 0.6rem;
    margin-top: 0.5rem;
  }
  .cg-gate {
    border-radius: 11px;
    padding: 0.68rem 0.75rem;
    border: 1.5px solid #E2E8F0;
    background: #FFFFFF;
    display: flex;
    flex-direction: column;
    gap: 0.22rem;
  }
  .cg-gate-selected {
    border-width: 2.5px;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.14);
  }
  .cg-gate-blocked {
    background: #FEF2F2;
    border-color: #FECACA;
    opacity: 0.92;
  }
  .cg-gate-allowed {
    background: #F8FAFC;
    border-color: #CBD5E1;
  }
  .cg-gate-tag {
    font-size: 0.66rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 0.1rem 0.42rem;
    border-radius: 999px;
    align-self: flex-start;
  }
  .cg-gate-name {
    font-size: 0.88rem;
    font-weight: 800;
    color: #0F172A;
  }
  .cg-gate-reason {
    font-size: 0.74rem;
    color: #475569;
    line-height: 1.32;
  }

  /* Compare strip (Anomaly vs Fixed vs CG) */
  .cg-compare-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.85rem;
    margin: 0.6rem 0 0.8rem 0;
  }
  @media (max-width: 820px) {
    .cg-compare-grid { grid-template-columns: 1fr; }
  }
  .cg-compare-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
  }
  .cg-compare-highlight {
    border: 2px solid #2563EB;
    background: #F8FAFF;
  }
  .cg-compare-title {
    font-size: 0.78rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748B;
    margin-bottom: 0.25rem;
  }
  .cg-compare-output {
    font-size: 1.18rem;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 0.25rem;
  }
  .cg-compare-note {
    font-size: 0.82rem;
    color: #475569;
    line-height: 1.4;
  }

  /* Checklist row */
  .cg-check-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.45rem 0.65rem;
    border-radius: 8px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    margin-bottom: 0.4rem;
    font-size: 0.84rem;
  }
  .cg-diff-arrow {
    text-align: center;
    font-size: 1.6rem;
    font-weight: 800;
    color: #2563EB;
    padding-top: 2.2rem;
  }
  .cg-section-kicker {
    font-size: 0.74rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #2563EB;
    margin-bottom: 0.1rem;
  }
  .cg-section-title {
    font-size: 1.25rem;
    font-weight: 800;
    color: #0F172A;
    margin: 0 0 0.25rem 0;
  }
  .cg-section-sub {
    font-size: 0.9rem;
    color: #475569;
    margin: 0 0 0.8rem 0;
    line-height: 1.45;
  }

  /* Clean Streamlit tabs styling */
  button[data-baseweb="tab"] {
    font-weight: 650 !important;
    font-size: 0.94rem !important;
    padding: 0.55rem 0.95rem !important;
  }
</style>
"""
