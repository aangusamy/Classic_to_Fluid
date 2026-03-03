"""Layer 2: Metadata Graph Builder.

Builds an in-memory object graph connecting:
  Component -> Pages -> Fields -> Records
  Component -> PeopleCode programs

Resolves cross-references:
  - Subpage references (eFieldType=11, atmSubPnlName)
  - Page field -> Record.Field (atmRecName + atmFieldName)
  - Grid columns (bIsGridColumn=1)
  - Scroll hierarchy (nOccursLevel 0-3)
  - PeopleCode -> component/page attachment
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional

from src.models.project import (
    PageDefinition, PageField, RecordDefinition, RecordField,
    ComponentDefinition,
)
from src.models.peoplecode import PeopleCodeProgram
from src.models.enums import PdmFieldType
from src.parsers.xml_parser import PSProjectXMLParser


@dataclass
class FieldNode:
    """A field within the object graph, linking page field to record field."""
    page_field: PageField
    record_field: Optional[RecordField] = None
    record_def: Optional[RecordDefinition] = None


@dataclass
class GridNode:
    """A grid control with its columns."""
    grid_field: PageField
    columns: List[PageField] = field(default_factory=list)
    record_name: str = ""


@dataclass
class PageNode:
    """A page within the object graph."""
    page_def: PageDefinition
    field_nodes: List[FieldNode] = field(default_factory=list)
    sub_pages: List[PageNode] = field(default_factory=list)
    parent_page: Optional[PageNode] = None
    grids: List[GridNode] = field(default_factory=list)
    scroll_hierarchy: Dict[int, List[FieldNode]] = field(default_factory=dict)
    group_boxes: List[PageField] = field(default_factory=list)
    peoplecode: List[PeopleCodeProgram] = field(default_factory=list)


@dataclass
class ComponentNode:
    """The root of the graph for one component."""
    component_def: ComponentDefinition
    page_nodes: List[PageNode] = field(default_factory=list)
    peoplecode: List[PeopleCodeProgram] = field(default_factory=list)
    all_records: Set[str] = field(default_factory=set)
    all_page_names: Set[str] = field(default_factory=set)
    total_fields: int = 0
    max_scroll_level: int = 0


class MetadataGraphBuilder:
    """Builds the object graph from parsed data."""

    def __init__(self, parser: PSProjectXMLParser):
        self.parser = parser
        self.component_graph: Dict[str, ComponentNode] = {}
        self._page_node_cache: Dict[str, PageNode] = {}

    def build(self) -> None:
        """Build the complete graph for all components."""
        for comp_name, comp_def in self.parser.components.items():
            node = ComponentNode(component_def=comp_def)

            # Link pages
            for page_item in comp_def.pages:
                page_def = self.parser.pages.get(page_item.pnl_name)
                if page_def:
                    page_node = self._build_page_node(page_def)
                    node.page_nodes.append(page_node)
                    node.all_page_names.add(page_def.pnl_name)
                    # Collect subpage names too
                    self._collect_sub_page_names(page_node, node.all_page_names)

            # Link PeopleCode
            for pc in self.parser.peoplecode:
                if self._pc_belongs_to_component(pc, comp_name, node.all_page_names):
                    node.peoplecode.append(pc)
                    # Also attach page-level PC to the page node
                    if pc.is_page_peoplecode:
                        pg_name = pc.page_name
                        if pg_name in self._page_node_cache:
                            self._page_node_cache[pg_name].peoplecode.append(pc)

            # Compute aggregates
            node.all_records = self._collect_records(node)
            node.total_fields = sum(p.page_def.field_count for p in node.page_nodes)
            node.max_scroll_level = max(
                (max((fn.page_field.occurs_level for fn in p.field_nodes), default=0)
                 for p in node.page_nodes),
                default=0
            )

            self.component_graph[comp_name] = node

    def _build_page_node(self, page_def: PageDefinition) -> PageNode:
        """Build a page node including subpage resolution and field linking."""
        if page_def.pnl_name in self._page_node_cache:
            return self._page_node_cache[page_def.pnl_name]

        page_node = PageNode(page_def=page_def)
        self._page_node_cache[page_def.pnl_name] = page_node

        current_grid: Optional[GridNode] = None

        for pf in page_def.fields:
            level = pf.occurs_level
            if level not in page_node.scroll_hierarchy:
                page_node.scroll_hierarchy[level] = []

            fn = FieldNode(page_field=pf)

            # Resolve record field reference
            if pf.rec_name:
                rec_def = self.parser.records.get(pf.rec_name)
                if rec_def:
                    fn.record_def = rec_def
                    for rf in rec_def.fields:
                        if rf.field_name == pf.field_name:
                            fn.record_field = rf
                            break

            page_node.field_nodes.append(fn)
            page_node.scroll_hierarchy[level].append(fn)

            # Handle subpage references
            if pf.field_type == PdmFieldType.SCROLL_BAR and pf.sub_pnl_name:
                sub_def = self.parser.pages.get(pf.sub_pnl_name)
                if sub_def:
                    sub_node = self._build_page_node(sub_def)
                    sub_node.parent_page = page_node
                    page_node.sub_pages.append(sub_node)

            # Identify grids
            if pf.field_type == PdmFieldType.GRID:
                grid_node = GridNode(
                    grid_field=pf,
                    record_name=pf.pnl_field_name or pf.rec_name,
                )
                page_node.grids.append(grid_node)
                current_grid = grid_node
            elif pf.is_grid_column and current_grid is not None:
                current_grid.columns.append(pf)

            # Identify group boxes
            if pf.field_type == PdmFieldType.GROUP_BOX:
                page_node.group_boxes.append(pf)

        return page_node

    def _collect_sub_page_names(self, page_node: PageNode, names: Set[str]) -> None:
        """Recursively collect all subpage names."""
        for sub in page_node.sub_pages:
            names.add(sub.page_def.pnl_name)
            self._collect_sub_page_names(sub, names)

    def _pc_belongs_to_component(self, pc: PeopleCodeProgram,
                                  comp_name: str,
                                  page_names: Set[str]) -> bool:
        """Check if a PeopleCode program belongs to this component."""
        if pc.is_component_peoplecode and pc.component_name == comp_name:
            return True
        if pc.is_page_peoplecode and pc.page_name in page_names:
            return True
        return False

    def _collect_records(self, node: ComponentNode) -> Set[str]:
        """Collect all unique record names referenced by pages."""
        records = set()
        for page_node in node.page_nodes:
            for fn in page_node.field_nodes:
                if fn.page_field.rec_name:
                    records.add(fn.page_field.rec_name)
            for sub in page_node.sub_pages:
                for fn in sub.field_nodes:
                    if fn.page_field.rec_name:
                        records.add(fn.page_field.rec_name)
        return records

    def get_component_summary(self, comp_name: str) -> dict:
        """Get a summary of a component's structure."""
        node = self.component_graph.get(comp_name)
        if not node:
            return {}

        pages_info = []
        for pn in node.page_nodes:
            page_info = {
                'name': pn.page_def.pnl_name,
                'type': pn.page_def.pnl_type,
                'description': pn.page_def.description,
                'field_count': pn.page_def.field_count,
                'scroll_levels': sorted(pn.scroll_hierarchy.keys()),
                'grids': len(pn.grids),
                'group_boxes': len(pn.group_boxes),
                'sub_pages': [sp.page_def.pnl_name for sp in pn.sub_pages],
                'peoplecode_events': [pc.attachment_key for pc in pn.peoplecode],
            }
            # Grid details
            if pn.grids:
                page_info['grid_details'] = [
                    {
                        'record': g.record_name,
                        'columns': len(g.columns),
                        'column_names': [c.field_name for c in g.columns],
                    }
                    for g in pn.grids
                ]
            pages_info.append(page_info)

        return {
            'component_name': node.component_def.pnl_grp_name,
            'market': node.component_def.market,
            'description': node.component_def.description,
            'search_record': node.component_def.search_rec_name,
            'fluid_mode': node.component_def.fluid_mode,
            'total_pages': len(node.page_nodes),
            'total_fields': node.total_fields,
            'max_scroll_level': node.max_scroll_level,
            'total_records': len(node.all_records),
            'records': sorted(node.all_records),
            'peoplecode_count': len(node.peoplecode),
            'peoplecode_events': [pc.attachment_key for pc in node.peoplecode],
            'pages': pages_info,
        }
