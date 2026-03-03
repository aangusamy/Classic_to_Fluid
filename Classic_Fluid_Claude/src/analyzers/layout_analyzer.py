"""Layer 3: Scroll & Layout Analyzer.

Analyzes Classic page layouts:
1. Clusters fields into rows by Y-coordinate proximity
2. Groups fields within GroupBox spatial bounds
3. Identifies grid structures with column definitions
4. Detects subpage insertions
5. Builds a LayoutTree for transformation
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional

from src.models.project import PageField, Rect
from src.models.enums import PdmFieldType
from src.parsers.graph_builder import PageNode, GridNode, FieldNode


@dataclass
class LayoutRow:
    """A horizontal row of fields at similar Y coordinates."""
    y_position: int = 0
    fields: List[PageField] = field(default_factory=list)


@dataclass
class LayoutGroup:
    """A group of fields contained within a GroupBox."""
    group_box: Optional[PageField] = None
    rows: List[LayoutRow] = field(default_factory=list)
    children: List[LayoutGroup] = field(default_factory=list)
    label: str = ""


@dataclass
class LayoutTree:
    """Complete layout analysis result for a page."""
    page_name: str = ""
    page_type: int = 0
    page_width: int = 0
    page_height: int = 0
    root_groups: List[LayoutGroup] = field(default_factory=list)
    ungrouped_rows: List[LayoutRow] = field(default_factory=list)
    grids: List[GridNode] = field(default_factory=list)
    sub_pages: List[str] = field(default_factory=list)
    max_scroll_level: int = 0
    total_data_fields: int = 0
    secondary_pages: List[PageField] = field(default_factory=list)
    tabs: List[PageField] = field(default_factory=list)


class LayoutAnalyzer:
    """Analyzes Classic page layouts."""

    Y_TOLERANCE = 8  # Pixels tolerance for same-row detection

    def analyze_page(self, page_node: PageNode) -> LayoutTree:
        """Analyze a page's layout structure."""
        tree = LayoutTree(
            page_name=page_node.page_def.pnl_name,
            page_type=page_node.page_def.pnl_type,
            page_width=page_node.page_def.rc_rect.right or 760,
            page_height=page_node.page_def.rc_rect.bottom or 400,
        )

        # Separate fields by type
        group_boxes = []
        data_fields = []
        sub_page_fields = []
        secondary_fields = []
        tab_fields = []

        for fn in page_node.field_nodes:
            pf = fn.page_field
            ft = pf.field_type

            if ft == PdmFieldType.GROUP_BOX:
                group_boxes.append(pf)
            elif ft == PdmFieldType.SCROLL_BAR and pf.sub_pnl_name:
                tree.sub_pages.append(pf.sub_pnl_name)
                sub_page_fields.append(pf)
            elif ft == PdmFieldType.GRID:
                pass  # Handled via page_node.grids
            elif ft == PdmFieldType.SECONDARY_PAGE:
                secondary_fields.append(pf)
            elif ft == PdmFieldType.TAB_SEPARATOR:
                tab_fields.append(pf)
            else:
                data_fields.append(pf)

        tree.grids = page_node.grids
        tree.secondary_pages = secondary_fields
        tree.tabs = tab_fields
        tree.total_data_fields = len(data_fields)
        tree.max_scroll_level = max(
            (fn.page_field.occurs_level for fn in page_node.field_nodes),
            default=0
        )

        # Cluster data fields into rows by Y coordinate
        all_rows = self._cluster_into_rows(data_fields)

        # Sort group boxes by Y position (top to bottom)
        group_boxes.sort(key=lambda gb: gb.rc_field.top)

        # Assign rows to group boxes based on spatial containment
        assigned_row_ids = set()
        for gb in group_boxes:
            group = self._build_group(gb, all_rows, assigned_row_ids)
            tree.root_groups.append(group)

        # Remaining ungrouped rows
        for i, row in enumerate(all_rows):
            if id(row) not in assigned_row_ids:
                tree.ungrouped_rows.append(row)

        return tree

    def _cluster_into_rows(self, fields: List[PageField]) -> List[LayoutRow]:
        """Cluster fields into rows by Y coordinate proximity."""
        if not fields:
            return []

        sorted_fields = sorted(fields, key=lambda f: (f.rc_field.top, f.rc_field.left))
        rows = []
        current_row = LayoutRow(y_position=sorted_fields[0].rc_field.top)
        rows.append(current_row)

        for f in sorted_fields:
            if abs(f.rc_field.top - current_row.y_position) > self.Y_TOLERANCE:
                current_row = LayoutRow(y_position=f.rc_field.top)
                rows.append(current_row)
            current_row.fields.append(f)

        return rows

    def _build_group(self, gb: PageField, rows: List[LayoutRow],
                     assigned: set) -> LayoutGroup:
        """Build a LayoutGroup from a GroupBox and contained rows."""
        group = LayoutGroup(
            group_box=gb,
            label=gb.lbl_text or gb.label_id or "",
        )
        gb_rect = gb.rc_field

        for row in rows:
            if id(row) in assigned:
                continue
            # Check if this row's Y position is within the GroupBox bounds
            # GroupBox right/bottom of 0 means auto-size, so only check top
            if row.y_position >= gb_rect.top:
                if gb_rect.bottom == 0 or row.y_position <= gb_rect.bottom:
                    # Check if at least one field in the row is within X bounds
                    contained = False
                    for f in row.fields:
                        if f.rc_field.left >= gb_rect.left:
                            if gb_rect.right == 0 or f.rc_field.left <= gb_rect.right:
                                contained = True
                                break
                    if contained:
                        group.rows.append(row)
                        assigned.add(id(row))

        return group

    def get_layout_summary(self, tree: LayoutTree) -> dict:
        """Get a summary of the layout analysis."""
        return {
            'page_name': tree.page_name,
            'page_type': tree.page_type,
            'page_dimensions': f'{tree.page_width}x{tree.page_height}',
            'total_data_fields': tree.total_data_fields,
            'group_boxes': len(tree.root_groups),
            'group_details': [
                {
                    'label': g.label,
                    'rows': len(g.rows),
                    'fields': sum(len(r.fields) for r in g.rows),
                }
                for g in tree.root_groups
            ],
            'ungrouped_rows': len(tree.ungrouped_rows),
            'ungrouped_fields': sum(len(r.fields) for r in tree.ungrouped_rows),
            'grids': len(tree.grids),
            'sub_pages': tree.sub_pages,
            'secondary_pages': len(tree.secondary_pages),
            'tabs': len(tree.tabs),
            'max_scroll_level': tree.max_scroll_level,
        }
