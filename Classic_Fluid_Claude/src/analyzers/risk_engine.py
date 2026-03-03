"""Layer 7: Risk & Complexity Engine.

Scores migration complexity for PeopleSoft components.

Scoring Formula:
  score = (field_count * 0.5) + (scroll_depth * 5) + (grid_count * 3)
        + (subpage_count * 2) + (peoplecode_ui_refs * 2)
        + (classic_only_constructs * 5) + (dynamic_view_count * 4)

Classification:
  Level 1 (Simple):   score < 15
  Level 2 (Moderate): score 15-40
  Level 3 (Complex):  score 40-80
  Level 4 (Critical): score > 80
"""
from dataclasses import dataclass, field
from typing import List, Dict

from src.models.enums import RiskLevel, RecordType
from src.parsers.graph_builder import ComponentNode


@dataclass
class RiskFactor:
    """Individual risk factor with score contribution."""
    name: str
    count: int
    weight: float
    score: float
    details: str


@dataclass
class RiskAssessment:
    """Complete risk assessment for a component."""
    component_name: str = ""
    total_score: float = 0.0
    risk_level: int = 1
    risk_label: str = "Simple"
    factors: List[RiskFactor] = field(default_factory=list)
    page_scores: Dict[str, float] = field(default_factory=dict)
    peoplecode_risks: List[dict] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    manual_review_areas: List[str] = field(default_factory=list)
    redesign_candidates: List[str] = field(default_factory=list)


class RiskEngine:
    """Scores migration complexity for components."""

    THRESHOLDS = {
        RiskLevel.SIMPLE: 15,
        RiskLevel.MODERATE: 40,
        RiskLevel.COMPLEX: 80,
    }

    LABELS = {
        RiskLevel.SIMPLE: 'Simple',
        RiskLevel.MODERATE: 'Moderate',
        RiskLevel.COMPLEX: 'Complex',
        RiskLevel.CRITICAL: 'Critical',
    }

    def assess(self, comp_node: ComponentNode,
               pc_analyses: List[dict],
               records: dict = None) -> RiskAssessment:
        """Assess migration risk for a component."""
        factors = []
        total_score = 0.0

        # 1. Field count
        total_fields = comp_node.total_fields
        f = RiskFactor('Field Count', total_fields, 0.5,
                       total_fields * 0.5,
                       f'{total_fields} fields across all pages')
        factors.append(f)
        total_score += f.score

        # 2. Scroll depth
        max_scroll = comp_node.max_scroll_level
        f = RiskFactor('Scroll Depth', max_scroll, 5.0,
                       max_scroll * 5.0,
                       f'Max scroll level: {max_scroll}')
        factors.append(f)
        total_score += f.score

        # 3. Grid count
        total_grids = sum(len(p.grids) for p in comp_node.page_nodes)
        f = RiskFactor('Grid Count', total_grids, 3.0,
                       total_grids * 3.0,
                       f'{total_grids} grid controls')
        factors.append(f)
        total_score += f.score

        # 4. Subpage count
        total_subpages = sum(len(p.sub_pages) for p in comp_node.page_nodes)
        f = RiskFactor('SubPage Count', total_subpages, 2.0,
                       total_subpages * 2.0,
                       f'{total_subpages} subpage references')
        factors.append(f)
        total_score += f.score

        # 5. PeopleCode UI references
        total_ui_refs = sum(len(a.get('findings', [])) for a in pc_analyses)
        f = RiskFactor('PeopleCode UI References', total_ui_refs, 2.0,
                       total_ui_refs * 2.0,
                       f'{total_ui_refs} UI-specific PeopleCode patterns')
        factors.append(f)
        total_score += f.score

        # 6. Classic-only constructs
        classic_only = sum(
            1 for a in pc_analyses
            for finding in a.get('findings', [])
            if finding['risk'] == 'HIGH'
        )
        f = RiskFactor('Classic-Only Constructs', classic_only, 5.0,
                       classic_only * 5.0,
                       f'{classic_only} deprecated/Classic-only functions')
        factors.append(f)
        total_score += f.score

        # 7. Dynamic view count
        dynamic_views = 0
        if records:
            for rec_name in comp_node.all_records:
                rec = records.get(rec_name)
                if rec and rec.rec_type == RecordType.DYNAMIC_VIEW:
                    dynamic_views += 1
        f = RiskFactor('Dynamic Views', dynamic_views, 4.0,
                       dynamic_views * 4.0,
                       f'{dynamic_views} dynamic view records')
        factors.append(f)
        total_score += f.score

        # 8. Page count factor
        page_count = len(comp_node.page_nodes)
        if page_count > 5:
            extra = page_count - 5
            f = RiskFactor('Page Count (>5)', extra, 1.0,
                           extra * 1.0,
                           f'{page_count} pages ({extra} above threshold)')
            factors.append(f)
            total_score += f.score

        # Classify risk level
        if total_score < self.THRESHOLDS[RiskLevel.SIMPLE]:
            level = RiskLevel.SIMPLE
        elif total_score < self.THRESHOLDS[RiskLevel.MODERATE]:
            level = RiskLevel.MODERATE
        elif total_score < self.THRESHOLDS[RiskLevel.COMPLEX]:
            level = RiskLevel.COMPLEX
        else:
            level = RiskLevel.CRITICAL

        # Generate recommendations
        recommendations = self._generate_recommendations(
            level, max_scroll, total_grids, classic_only,
            total_ui_refs, total_subpages, dynamic_views
        )

        # Identify manual review areas
        manual_review = self._identify_manual_reviews(
            comp_node, pc_analyses
        )

        # Identify redesign candidates
        redesign = self._identify_redesign_candidates(
            comp_node, pc_analyses
        )

        # Per-page scores
        page_scores = {}
        for pn in comp_node.page_nodes:
            pg_score = (pn.page_def.field_count * 0.5
                        + len(pn.grids) * 3
                        + len(pn.sub_pages) * 2
                        + len(pn.group_boxes) * 0.5)
            page_scores[pn.page_def.pnl_name] = pg_score

        return RiskAssessment(
            component_name=comp_node.component_def.pnl_grp_name,
            total_score=total_score,
            risk_level=level,
            risk_label=self.LABELS[level],
            factors=factors,
            page_scores=page_scores,
            peoplecode_risks=pc_analyses,
            recommendations=recommendations,
            manual_review_areas=manual_review,
            redesign_candidates=redesign,
        )

    def _generate_recommendations(self, level, max_scroll, total_grids,
                                   classic_only, ui_refs, subpages,
                                   dynamic_views) -> List[str]:
        """Generate actionable recommendations based on risk factors."""
        recs = []

        if classic_only > 0:
            recs.append(
                f"CRITICAL: {classic_only} deprecated PeopleCode functions "
                f"(Gray/Hide/ScrollSelect etc.) must be refactored before "
                f"Fluid conversion."
            )

        if max_scroll >= 2:
            recs.append(
                f"Scroll depth of {max_scroll} requires careful Fluid scroll "
                f"container nesting. Consider flattening deep scroll hierarchies."
            )

        if total_grids > 3:
            recs.append(
                f"{total_grids} grids detected. Test responsive grid behavior "
                f"on mobile/tablet form factors."
            )

        if subpages > 0:
            recs.append(
                f"{subpages} subpage(s) referenced. Verify all subpages are "
                f"also converted to Fluid."
            )

        if dynamic_views > 0:
            recs.append(
                f"{dynamic_views} dynamic view record(s) found. Dynamic views "
                f"may behave differently with Fluid data fetching."
            )

        if ui_refs > 10:
            recs.append(
                "Heavy PeopleCode UI manipulation detected. Consider a "
                "phased migration approach."
            )

        if level == RiskLevel.CRITICAL:
            recs.append(
                "HIGH RISK: Consider redesigning this component rather than "
                "direct conversion. The complexity level suggests significant "
                "manual effort will be required."
            )
        elif level == RiskLevel.SIMPLE:
            recs.append(
                "LOW RISK: This component is a good candidate for automated "
                "conversion with minimal manual review."
            )

        return recs

    def _identify_manual_reviews(self, comp_node, pc_analyses) -> List[str]:
        """Identify areas requiring manual review."""
        areas = []

        for a in pc_analyses:
            if a['overall_risk'] in ('MEDIUM', 'HIGH'):
                areas.append(
                    f"PeopleCode: {a['attachment']} "
                    f"(Risk: {a['overall_risk']}, Score: {a['risk_score']})"
                )

        for pn in comp_node.page_nodes:
            if pn.grids:
                for g in pn.grids:
                    areas.append(
                        f"Grid on page {pn.page_def.pnl_name}: "
                        f"record={g.record_name}, {len(g.columns)} columns"
                    )
            if pn.page_def.pnl_type == 2:  # SecondaryPage
                areas.append(
                    f"Secondary page: {pn.page_def.pnl_name} - "
                    f"review modal dimensions for Fluid"
                )

        return areas

    def _identify_redesign_candidates(self, comp_node, pc_analyses) -> List[str]:
        """Identify areas where redesign is better than direct conversion."""
        candidates = []

        # Complex grids with many columns
        for pn in comp_node.page_nodes:
            for g in pn.grids:
                if len(g.columns) > 8:
                    candidates.append(
                        f"Grid on {pn.page_def.pnl_name} with "
                        f"{len(g.columns)} columns - consider redesigning "
                        f"as master-detail layout for mobile"
                    )

        # Pages with too many fields
        for pn in comp_node.page_nodes:
            if pn.page_def.field_count > 50:
                candidates.append(
                    f"Page {pn.page_def.pnl_name} has "
                    f"{pn.page_def.field_count} fields - consider splitting "
                    f"into multiple Fluid sub-sections"
                )

        return candidates
