"""Layer 4: PeopleCode Analyzer.

Extracts and analyzes PeopleCode for UI-specific patterns and migration risks.
Detects Classic-only constructs that need refactoring for Fluid UI.

Risk Classification:
  LOW (1pt):    Compatible with Fluid, no changes needed
  MEDIUM (3pt): May need review/adjustment for Fluid
  HIGH (5pt):   Deprecated/Classic-only, must be refactored
"""
import re
from typing import List, Dict, Tuple

from src.models.peoplecode import PeopleCodeProgram


# Pattern: (regex, name, risk_level, description, suggestion)
UI_PATTERNS = [
    # LOW risk - generally compatible with Fluid
    (r'\.Visible\s*=\s*(True|False)', '.Visible', 'LOW',
     'Field visibility toggle', 'Compatible with Fluid - no change needed'),
    (r'\.Enabled\s*=\s*(True|False)', '.Enabled', 'LOW',
     'Field enable/disable', 'Compatible with Fluid - no change needed'),
    (r'SQLExec\s*\(', 'SQLExec', 'LOW',
     'Direct SQL execution', 'No Fluid impact - review for performance only'),
    (r'%Page\b', '%Page', 'LOW',
     'Page system variable', 'Compatible with Fluid'),
    (r'%Component\b', '%Component', 'LOW',
     'Component system variable', 'Compatible with Fluid'),
    (r'Component\.\w+', 'Component.xxx', 'LOW',
     'Component reference', 'Generally compatible with Fluid'),

    # MEDIUM risk - may need review
    (r'SetCursorPos\s*\(', 'SetCursorPos', 'MEDIUM',
     'Cursor positioning API', 'Review for Fluid - may behave differently on mobile'),
    (r'GetGrid\s*\(', 'GetGrid', 'MEDIUM',
     'Grid API access', 'Verify Fluid grid compatibility - check responsive behavior'),
    (r'\.GetColumn\s*\(', 'GetColumn', 'MEDIUM',
     'Grid column access', 'Verify in Fluid grid context'),
    (r'Panel\.\w+', 'Panel.xxx', 'MEDIUM',
     'Classic Panel reference', 'Review for Fluid page naming'),
    (r'ActiveRowCount\s*\(', 'ActiveRowCount', 'MEDIUM',
     'Classic scroll function', 'Consider using Rowset.ActiveRowCount instead'),
    (r'GetField\s*\(', 'GetField', 'MEDIUM',
     'Field object access', 'Review field references for Fluid page structure'),
    (r'GetRecord\s*\(', 'GetRecord', 'MEDIUM',
     'Record object access', 'Generally compatible - review context'),
    (r'GetRowset\s*\(', 'GetRowset', 'MEDIUM',
     'Rowset access', 'Compatible but review scroll context'),
    (r'TransferPage\s*\(', 'TransferPage', 'MEDIUM',
     'Page transfer', 'Review for Fluid navigation patterns'),
    (r'DoModal\s*\(', 'DoModal', 'MEDIUM',
     'Modal dialog', 'Review for Fluid modal/overlay behavior'),
    (r'DoModalComponent\s*\(', 'DoModalComponent', 'MEDIUM',
     'Modal component', 'Review for Fluid component modal behavior'),

    # HIGH risk - Classic-only, must be refactored
    (r'Gray\s*\(', 'Gray()', 'HIGH',
     'Deprecated Gray() function', 'Replace with RECORD.FIELD.Enabled = False'),
    (r'Ungray\s*\(', 'Ungray()', 'HIGH',
     'Deprecated Ungray() function', 'Replace with RECORD.FIELD.Enabled = True'),
    (r'Hide\s*\(', 'Hide()', 'HIGH',
     'Deprecated Hide() function', 'Replace with RECORD.FIELD.Visible = False'),
    (r'Unhide\s*\(', 'Unhide()', 'HIGH',
     'Deprecated Unhide() function', 'Replace with RECORD.FIELD.Visible = True'),
    (r'FetchValue\s*\(', 'FetchValue()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset API'),
    (r'UpdateValue\s*\(', 'UpdateValue()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset API'),
    (r'ScrollSelect\s*\(', 'ScrollSelect()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset.Select()'),
    (r'ScrollFlush\s*\(', 'ScrollFlush()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset.Flush()'),
    (r'TotalRowCount\s*\(', 'TotalRowCount()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset.TotalRowCount'),
    (r'DeleteRow\s*\(', 'DeleteRow()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset.DeleteRow()'),
    (r'InsertRow\s*\(', 'InsertRow()', 'HIGH',
     'Deprecated scroll function', 'Replace with Rowset.InsertRow()'),
    (r'HideRow\s*\(', 'HideRow()', 'HIGH',
     'Deprecated scroll function', 'Replace with Row.Visible = False'),
]

RISK_WEIGHTS = {'LOW': 1, 'MEDIUM': 3, 'HIGH': 5}


class PeopleCodeAnalyzer:
    """Analyzes PeopleCode for UI patterns and migration risks."""

    def analyze(self, pc: PeopleCodeProgram) -> dict:
        """Analyze a single PeopleCode program."""
        source = pc.source_text or ""
        findings = []
        risk_score = 0

        for pattern, name, risk, description, suggestion in UI_PATTERNS:
            matches = re.findall(pattern, source, re.IGNORECASE)
            if matches:
                finding = {
                    'pattern': name,
                    'risk': risk,
                    'count': len(matches),
                    'description': description,
                    'suggestion': suggestion,
                }
                findings.append(finding)
                risk_score += RISK_WEIGHTS[risk] * len(matches)

        # Classify overall risk
        if risk_score == 0:
            overall_risk = 'NONE'
        elif risk_score <= 5:
            overall_risk = 'LOW'
        elif risk_score <= 15:
            overall_risk = 'MEDIUM'
        else:
            overall_risk = 'HIGH'

        # Extract referenced records and fields
        referenced_records = set()
        for ref in pc.references:
            if ref.rec_name and ref.rec_name not in ('PACKAGE', 'PANEL',
                                                       'COMPONENT', 'SCROLL',
                                                       'RECORD', 'FIELD', ''):
                referenced_records.add(f"{ref.rec_name}.{ref.field_name}")

        return {
            'attachment': pc.attachment_key,
            'event': pc.event_name,
            'source_length': len(source),
            'source_lines': source.count('\n') + 1 if source else 0,
            'findings': findings,
            'risk_score': risk_score,
            'overall_risk': overall_risk,
            'referenced_fields': sorted(referenced_records),
            'source_preview': source[:200] + '...' if len(source) > 200 else source,
            'has_source': bool(source.strip()),
        }

    def analyze_all(self, programs: List[PeopleCodeProgram]) -> List[dict]:
        """Analyze all PeopleCode programs."""
        return [self.analyze(pc) for pc in programs]

    def get_aggregate_risk(self, analyses: List[dict]) -> dict:
        """Get aggregate risk metrics across all PeopleCode programs."""
        total_score = sum(a['risk_score'] for a in analyses)
        total_findings = sum(len(a['findings']) for a in analyses)
        high_risk = [a for a in analyses if a['overall_risk'] == 'HIGH']
        medium_risk = [a for a in analyses if a['overall_risk'] == 'MEDIUM']

        # Collect all unique patterns found
        pattern_counts = {}
        for a in analyses:
            for f in a['findings']:
                name = f['pattern']
                if name not in pattern_counts:
                    pattern_counts[name] = {'count': 0, 'risk': f['risk'],
                                             'description': f['description'],
                                             'suggestion': f['suggestion']}
                pattern_counts[name]['count'] += f['count']

        return {
            'total_programs': len(analyses),
            'total_risk_score': total_score,
            'total_findings': total_findings,
            'high_risk_count': len(high_risk),
            'medium_risk_count': len(medium_risk),
            'high_risk_programs': [a['attachment'] for a in high_risk],
            'pattern_summary': pattern_counts,
            'programs_with_source': sum(1 for a in analyses if a['has_source']),
        }
