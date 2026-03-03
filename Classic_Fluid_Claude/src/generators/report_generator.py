"""Report Generator - produces all 5 output deliverables.

1. Component Summary (JSON)
2. Migration Plan (Markdown)
3. Risk Report (JSON)
4. Testing Checklist (Markdown)
5. Generated Fluid XML (via xml_generator)
"""
import json
import os
from datetime import datetime
from typing import List, Dict

from src.parsers.graph_builder import ComponentNode
from src.analyzers.risk_engine import RiskAssessment
from src.analyzers.layout_analyzer import LayoutTree


class ReportGenerator:
    """Generates all migration reports."""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def generate_component_summary(self, comp_node: ComponentNode,
                                    assessment: RiskAssessment,
                                    layouts: Dict[str, LayoutTree],
                                    pc_analyses: List[dict]) -> str:
        """Generate JSON component summary."""
        comp = comp_node.component_def
        summary = {
            'generated_at': self.timestamp,
            'component': {
                'name': comp.pnl_grp_name,
                'market': comp.market,
                'description': comp.description,
                'search_record': comp.search_rec_name,
                'add_search_record': comp.add_search_rec_name,
                'fluid_mode': comp.fluid_mode,
                'page_count': len(comp.pages),
            },
            'metrics': {
                'total_fields': comp_node.total_fields,
                'max_scroll_level': comp_node.max_scroll_level,
                'total_records': len(comp_node.all_records),
                'total_grids': sum(len(p.grids) for p in comp_node.page_nodes),
                'total_subpages': sum(len(p.sub_pages) for p in comp_node.page_nodes),
                'total_group_boxes': sum(len(p.group_boxes) for p in comp_node.page_nodes),
                'peoplecode_programs': len(comp_node.peoplecode),
            },
            'complexity': {
                'level': assessment.risk_level,
                'label': assessment.risk_label,
                'score': assessment.total_score,
            },
            'scroll_levels': sorted(set(
                level
                for pn in comp_node.page_nodes
                for level in pn.scroll_hierarchy.keys()
            )),
            'records': sorted(comp_node.all_records),
            'pages': [],
            'peoplecode_events': [],
        }

        # Page details
        for pn in comp_node.page_nodes:
            page_info = {
                'name': pn.page_def.pnl_name,
                'type': pn.page_def.pnl_type,
                'type_label': {0: 'Standard', 1: 'SubPage', 2: 'Secondary', 3: 'Popup'}.get(pn.page_def.pnl_type, 'Unknown'),
                'description': pn.page_def.description,
                'field_count': pn.page_def.field_count,
                'dimensions': f'{pn.page_def.rc_rect.right}x{pn.page_def.rc_rect.bottom}',
                'scroll_levels': sorted(pn.scroll_hierarchy.keys()),
                'grids': len(pn.grids),
                'group_boxes': len(pn.group_boxes),
                'sub_pages': [sp.page_def.pnl_name for sp in pn.sub_pages],
            }

            # Grid details
            if pn.grids:
                page_info['grid_details'] = []
                for g in pn.grids:
                    page_info['grid_details'].append({
                        'record': g.record_name,
                        'column_count': len(g.columns),
                        'columns': [c.field_name for c in g.columns],
                    })

            # Layout summary if available
            layout = layouts.get(pn.page_def.pnl_name)
            if layout:
                page_info['layout'] = {
                    'grouped_fields': sum(len(r.fields) for g in layout.root_groups for r in g.rows),
                    'ungrouped_fields': sum(len(r.fields) for r in layout.ungrouped_rows),
                    'secondary_pages': len(layout.secondary_pages),
                    'tabs': len(layout.tabs),
                }

            summary['pages'].append(page_info)

        # PeopleCode events
        for a in pc_analyses:
            summary['peoplecode_events'].append({
                'attachment': a['attachment'],
                'event': a['event'],
                'risk': a['overall_risk'],
                'score': a['risk_score'],
                'source_lines': a['source_lines'],
                'findings_count': len(a['findings']),
            })

        path = os.path.join(self.output_dir, 'component_summary.json')
        with open(path, 'w') as f:
            json.dump(summary, f, indent=2)
        return path

    def generate_risk_report(self, assessment: RiskAssessment,
                              pc_analyses: List[dict]) -> str:
        """Generate JSON risk report."""
        report = {
            'generated_at': self.timestamp,
            'component': assessment.component_name,
            'overall': {
                'score': assessment.total_score,
                'level': assessment.risk_level,
                'label': assessment.risk_label,
            },
            'factors': [
                {
                    'name': f.name,
                    'count': f.count,
                    'weight': f.weight,
                    'score': f.score,
                    'details': f.details,
                }
                for f in assessment.factors
            ],
            'page_scores': assessment.page_scores,
            'recommendations': assessment.recommendations,
            'manual_review_areas': assessment.manual_review_areas,
            'redesign_candidates': assessment.redesign_candidates,
            'peoplecode_analysis': [],
        }

        for a in pc_analyses:
            pc_entry = {
                'attachment': a['attachment'],
                'event': a['event'],
                'risk': a['overall_risk'],
                'score': a['risk_score'],
                'source_lines': a['source_lines'],
                'has_source': a['has_source'],
                'findings': a['findings'],
            }
            report['peoplecode_analysis'].append(pc_entry)

        path = os.path.join(self.output_dir, 'risk_report.json')
        with open(path, 'w') as f:
            json.dump(report, f, indent=2)
        return path

    def generate_migration_plan(self, comp_node: ComponentNode,
                                 assessment: RiskAssessment,
                                 layouts: Dict[str, LayoutTree],
                                 pc_analyses: List[dict]) -> str:
        """Generate Markdown migration plan."""
        comp = comp_node.component_def
        lines = []
        lines.append(f"# Migration Plan: {comp.pnl_grp_name}")
        lines.append(f"")
        lines.append(f"**Generated:** {self.timestamp}")
        lines.append(f"**Complexity:** Level {assessment.risk_level} ({assessment.risk_label}) - Score: {assessment.total_score:.1f}")
        lines.append(f"")

        # Executive Summary
        lines.append("## Executive Summary")
        lines.append(f"")
        lines.append(f"Component **{comp.pnl_grp_name}** ({comp.description}) contains "
                      f"{len(comp.pages)} pages, {comp_node.total_fields} fields, "
                      f"and {len(comp_node.peoplecode)} PeopleCode programs.")
        lines.append(f"")
        lines.append(f"- **Search Record:** {comp.search_rec_name}")
        lines.append(f"- **Market:** {comp.market}")
        lines.append(f"- **Current Mode:** {'Fluid' if comp.fluid_mode else 'Classic'}")
        lines.append(f"- **Max Scroll Level:** {comp_node.max_scroll_level}")
        lines.append(f"- **Records Used:** {len(comp_node.all_records)}")
        lines.append(f"")

        # Layout Transformation Strategy
        lines.append("## Layout Transformation Strategy")
        lines.append("")
        lines.append("### Page-by-Page Plan")
        lines.append("")

        for pn in comp_node.page_nodes:
            layout = layouts.get(pn.page_def.pnl_name)
            lines.append(f"#### {pn.page_def.pnl_name}")
            lines.append(f"- **Type:** {['Standard', 'SubPage', 'Secondary', 'Popup'][pn.page_def.pnl_type]}")
            lines.append(f"- **Fields:** {pn.page_def.field_count}")
            lines.append(f"- **Classic Dimensions:** {pn.page_def.rc_rect.right}x{pn.page_def.rc_rect.bottom}")
            lines.append(f"- **Fluid Target:** 1200x{max(600, pn.page_def.rc_rect.bottom * 2)} (responsive)")

            if pn.group_boxes:
                lines.append(f"- **Group Boxes ({len(pn.group_boxes)}):** Convert to Fluid collapsible sections")
                for gb in pn.group_boxes:
                    lines.append(f"  - \"{gb.lbl_text or gb.label_id}\"")

            if pn.grids:
                lines.append(f"- **Grids ({len(pn.grids)}):** Convert to Fluid responsive grids")
                for g in pn.grids:
                    lines.append(f"  - Record: {g.record_name}, {len(g.columns)} columns")

            if pn.sub_pages:
                lines.append(f"- **SubPages ({len(pn.sub_pages)}):** Must also be converted")
                for sp in pn.sub_pages:
                    lines.append(f"  - {sp.page_def.pnl_name}")

            if layout:
                if layout.secondary_pages:
                    lines.append(f"- **Secondary Pages ({len(layout.secondary_pages)}):** Convert to Fluid modals/overlays")
                if layout.tabs:
                    lines.append(f"- **Tabs ({len(layout.tabs)}):** Convert to Fluid accordion sections")

            lines.append("")

        # Risk Areas
        lines.append("## Risk Areas")
        lines.append("")
        for factor in assessment.factors:
            if factor.score > 0:
                lines.append(f"- **{factor.name}:** {factor.details} (score: {factor.score:.1f})")
        lines.append("")

        # PeopleCode Review
        lines.append("## PeopleCode Review Requirements")
        lines.append("")
        for a in pc_analyses:
            if a['findings']:
                lines.append(f"### {a['attachment']}")
                lines.append(f"- **Risk:** {a['overall_risk']} (Score: {a['risk_score']})")
                lines.append(f"- **Lines:** {a['source_lines']}")
                for finding in a['findings']:
                    lines.append(f"- `{finding['pattern']}` ({finding['risk']}): "
                                 f"{finding['description']} x{finding['count']}")
                    lines.append(f"  - *Suggestion:* {finding['suggestion']}")
                lines.append("")

        # Manual Review Areas
        if assessment.manual_review_areas:
            lines.append("## Required Manual Review Areas")
            lines.append("")
            for area in assessment.manual_review_areas:
                lines.append(f"- [ ] {area}")
            lines.append("")

        # Redesign Candidates
        if assessment.redesign_candidates:
            lines.append("## Redesign Candidates")
            lines.append("")
            lines.append("These areas may benefit from redesign rather than direct conversion:")
            lines.append("")
            for candidate in assessment.redesign_candidates:
                lines.append(f"- {candidate}")
            lines.append("")

        # Recommendations
        lines.append("## Recommendations")
        lines.append("")
        for rec in assessment.recommendations:
            lines.append(f"- {rec}")
        lines.append("")

        path = os.path.join(self.output_dir, 'migration_plan.md')
        with open(path, 'w') as f:
            f.write('\n'.join(lines))
        return path

    def generate_testing_checklist(self, comp_node: ComponentNode,
                                    assessment: RiskAssessment,
                                    pc_analyses: List[dict]) -> str:
        """Generate Markdown testing checklist."""
        comp = comp_node.component_def
        lines = []
        lines.append(f"# Testing Checklist: {comp.pnl_grp_name}")
        lines.append(f"")
        lines.append(f"**Generated:** {self.timestamp}")
        lines.append(f"**Complexity:** Level {assessment.risk_level} ({assessment.risk_label})")
        lines.append(f"")

        # Pre-Import Checks
        lines.append("## Pre-Import Validation")
        lines.append("")
        lines.append("- [ ] Verify Fluid XML file is well-formed")
        lines.append("- [ ] Verify .ini file contains correct PeopleTools version")
        lines.append("- [ ] Back up existing Classic component before import")
        lines.append("- [ ] Ensure target environment is on matching PeopleTools version")
        lines.append("")

        # Import Steps
        lines.append("## Import Steps")
        lines.append("")
        lines.append("1. [ ] Open Application Designer")
        lines.append(f"2. [ ] File > Import Project from File")
        lines.append(f"3. [ ] Select the generated FL_{comp.pnl_grp_name} project folder")
        lines.append("4. [ ] Review import comparison results")
        lines.append("5. [ ] Accept import")
        lines.append("6. [ ] Build project (Build > Project)")
        lines.append("")

        # Page-by-Page Testing
        lines.append("## Page-by-Page Functional Testing")
        lines.append("")

        for pn in comp_node.page_nodes:
            lines.append(f"### Page: {pn.page_def.pnl_name}")
            lines.append("")
            lines.append(f"- [ ] Page opens without errors")
            lines.append(f"- [ ] All {pn.page_def.field_count} fields render correctly")
            lines.append(f"- [ ] Labels display properly (stacked/left position)")

            if pn.group_boxes:
                lines.append(f"- [ ] {len(pn.group_boxes)} group box(es) expand/collapse correctly")

            if pn.grids:
                for g in pn.grids:
                    lines.append(f"- [ ] Grid ({g.record_name}): all {len(g.columns)} columns visible")
                    lines.append(f"- [ ] Grid: column sorting works")
                    lines.append(f"- [ ] Grid: row add/delete works")

            if pn.sub_pages:
                for sp in pn.sub_pages:
                    lines.append(f"- [ ] SubPage {sp.page_def.pnl_name} renders correctly")

            lines.append("")

        # PeopleCode Testing
        lines.append("## PeopleCode Event Testing")
        lines.append("")
        for a in pc_analyses:
            lines.append(f"### {a['attachment']}")
            lines.append(f"- [ ] Event fires without errors")
            if a['findings']:
                for finding in a['findings']:
                    lines.append(f"- [ ] Verify `{finding['pattern']}` behavior in Fluid mode")
            lines.append("")

        # Responsive Testing
        lines.append("## Responsive Design Testing")
        lines.append("")
        lines.append("- [ ] Desktop (>= 1200px): 4-column layout renders correctly")
        lines.append("- [ ] Tablet (768-1199px): 2-column layout renders correctly")
        lines.append("- [ ] Phone (< 768px): Single-column stacked layout renders correctly")
        lines.append("- [ ] Grids scroll horizontally on small screens")
        lines.append("- [ ] All buttons/links are tap-friendly on mobile")
        lines.append("")

        # Search Testing
        lines.append("## Search & Navigation Testing")
        lines.append("")
        lines.append(f"- [ ] Search record ({comp.search_rec_name}) works in Fluid search")
        lines.append(f"- [ ] Add mode search works")
        lines.append(f"- [ ] Component navigation between pages works")
        lines.append(f"- [ ] Save/Submit/Delete actions work correctly")
        lines.append("")

        # Security Testing
        lines.append("## Security Testing")
        lines.append("")
        lines.append("- [ ] Permission lists grant correct access to Fluid component")
        lines.append("- [ ] Row-level security still applies")
        lines.append("- [ ] Search record security functions correctly")
        lines.append("")

        # PeopleCode Recompilation
        if any(a['has_source'] for a in pc_analyses):
            lines.append("## Post-Import: PeopleCode Recompilation")
            lines.append("")
            lines.append("- [ ] Open each PeopleCode program in Application Designer")
            lines.append("- [ ] Verify source code displays correctly")
            lines.append("- [ ] Recompile all PeopleCode (Edit > Compile All PeopleCode)")
            lines.append("- [ ] Verify no compilation errors")
            lines.append("")

        path = os.path.join(self.output_dir, 'testing_checklist.md')
        with open(path, 'w') as f:
            f.write('\n'.join(lines))
        return path
