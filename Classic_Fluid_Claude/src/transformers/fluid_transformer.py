"""Layer 5: Fluid Layout Transformer.

Transforms Classic PeopleSoft page definitions into Fluid equivalents.

Transformation Rules:
  Component: bFluidMode=1, bLayoutMode=1, bSmallFFOpt=1
  Page: Fluid styles, responsive dimensions, use flags
  GroupBox -> Fluid collapsible LayoutGroup
  Grid -> Fluid responsive Grid
  Tabs -> Accordion sections
  All fields -> responsive layout with stacked labels
  Absolute coords -> sequential row-based layout
"""
import copy
from datetime import datetime
from typing import List, Dict, Optional

from src.models.project import (
    ComponentDefinition, ComponentPage, PageDefinition, PageField,
    Rect, PnlFieldExtData,
)
from src.models.enums import (
    PdmFieldType, PageType, LabelPosition, FieldSizeType,
)
from src.analyzers.layout_analyzer import LayoutTree, LayoutRow, LayoutGroup


# Fluid page width (standard responsive breakpoint)
FLUID_PAGE_WIDTH = 1200
FLUID_ROW_HEIGHT = 30
FLUID_LABEL_HEIGHT = 15
FLUID_GROUP_HEADER_HEIGHT = 25
FLUID_GRID_DEFAULT_HEIGHT = 200
FLUID_START_Y = 10
FLUID_MARGIN = 10


class FluidTransformer:
    """Transforms Classic page definitions into Fluid equivalents."""

    def __init__(self):
        self.timestamp = datetime.now().strftime('%Y-%m-%d-%H.%M.%S.000000')

    def transform_component(self, comp: ComponentDefinition) -> ComponentDefinition:
        """Transform component from Classic to Fluid mode."""
        fluid = copy.deepcopy(comp)
        fluid.fluid_mode = True
        fluid.layout_mode = True
        fluid.small_ff_opt = True
        fluid.last_updated = self.timestamp
        fluid.last_updated_by = 'PS'

        # Update page names with FL_ prefix for Fluid versions
        fluid.pages = []
        for page in comp.pages:
            fluid_page = ComponentPage(
                item_name=self._fluid_name(page.item_name),
                item_label=page.item_label,
                pnl_name=self._fluid_name(page.pnl_name),
                hidden=page.hidden,
                display_only=page.display_only,
                item_tab=page.item_tab,
            )
            fluid.pages.append(fluid_page)

        # Update component name
        fluid.pnl_grp_name = self._fluid_name(comp.pnl_grp_name)
        fluid.description = f"Fluid: {comp.description}"

        return fluid

    def transform_page(self, page_def: PageDefinition,
                       layout: LayoutTree) -> PageDefinition:
        """Transform a Classic page definition to Fluid."""
        fluid_page = copy.deepcopy(page_def)

        # Update name and metadata
        fluid_page.pnl_name = self._fluid_name(page_def.pnl_name)
        fluid_page.description = f"Fluid: {page_def.description}"
        fluid_page.last_updated = self.timestamp
        fluid_page.last_updated_by = 'PS'

        # Set Fluid page properties
        fluid_page.ff_style = "PSPAGE"
        fluid_page.phone_ff_style = "PSPAGE"
        fluid_page.tablet_ff_style = "PSPAGE"
        fluid_page.medium_ff_style = "PSPAGE"
        fluid_page.ex_large_ff_style = "PSPAGE"
        fluid_page.ff_stylesheet = "PSSTYLEDEF_FLUID"

        # Expand page dimensions for Fluid
        fluid_page.rc_rect = Rect(
            left=0, top=0,
            right=FLUID_PAGE_WIDTH,
            bottom=max(600, page_def.rc_rect.bottom * 2),
        )

        # Set Fluid use flag (add 0x40 for Fluid)
        fluid_page.pnl_use = page_def.pnl_use | 0x40

        # Transform fields based on layout analysis
        fluid_page.fields = []
        row_y = FLUID_START_Y

        # Process groups first
        for group in layout.root_groups:
            # Add GroupBox header
            if group.group_box:
                gb_field = self._transform_group_box(group.group_box, row_y)
                fluid_page.fields.append(gb_field)
                row_y += FLUID_GROUP_HEADER_HEIGHT

            # Add fields within group
            for row in group.rows:
                row_fields = self._transform_row(row.fields, row_y)
                fluid_page.fields.extend(row_fields)
                row_y += FLUID_ROW_HEIGHT

            row_y += FLUID_MARGIN  # Space after group

        # Process ungrouped rows
        for row in layout.ungrouped_rows:
            row_fields = self._transform_row(row.fields, row_y)
            fluid_page.fields.extend(row_fields)
            row_y += FLUID_ROW_HEIGHT

        # Process grids
        for grid in layout.grids:
            grid_field = self._transform_grid(grid.grid_field, row_y)
            fluid_page.fields.append(grid_field)
            # Add grid columns
            for col_pf in grid.columns:
                col_field = self._transform_grid_column(col_pf)
                fluid_page.fields.append(col_field)
            row_y += FLUID_GRID_DEFAULT_HEIGHT

        # Process subpage references
        for sub_name in layout.sub_pages:
            sub_field = self._create_subpage_ref(sub_name, row_y)
            fluid_page.fields.append(sub_field)
            row_y += FLUID_ROW_HEIGHT

        # Process secondary page pushes
        for sec_pf in layout.secondary_pages:
            sec_field = self._transform_secondary_page(sec_pf, row_y)
            fluid_page.fields.append(sec_field)
            row_y += FLUID_ROW_HEIGHT

        # Renumber fields sequentially
        for i, f in enumerate(fluid_page.fields, 1):
            f.pnl_fld_id = i
        fluid_page.max_pnl_fld_id = len(fluid_page.fields)
        fluid_page.field_count = len(fluid_page.fields)

        # Update page height
        fluid_page.rc_rect.bottom = max(fluid_page.rc_rect.bottom, row_y + 50)

        return fluid_page

    def _fluid_name(self, name: str) -> str:
        """Generate Fluid object name from Classic name."""
        if name.startswith('FL_'):
            return name
        return f"FL_{name}"

    def _transform_group_box(self, gb: PageField, y: int) -> PageField:
        """Transform a Classic GroupBox to Fluid collapsible LayoutGroup."""
        fluid_gb = copy.deepcopy(gb)
        fluid_gb.field_type = PdmFieldType.GROUP_BOX
        fluid_gb.collapse_data_area = True
        fluid_gb.default_view_expanded = True
        fluid_gb.label_position = LabelPosition.ABOVE
        fluid_gb.rc_field = Rect(left=0, top=y, right=FLUID_PAGE_WIDTH, bottom=0)
        fluid_gb.rc_edit_lbl = Rect(left=0, top=y, right=200, bottom=y + 15)
        fluid_gb.field_style = "PSGROUPBOX"
        if fluid_gb.ext_data is None:
            fluid_gb.ext_data = PnlFieldExtData()
            fluid_gb.ext_data_count = 1
        fluid_gb.ext_data.grp_box_type = 1
        fluid_gb.ext_data.grp_box_html_type = 1
        return fluid_gb

    def _transform_row(self, fields: List[PageField], y: int) -> List[PageField]:
        """Transform a row of Classic fields to Fluid responsive layout."""
        result = []
        n = len(fields)
        if n == 0:
            return result

        col_width = FLUID_PAGE_WIDTH // max(n, 1)

        for i, f in enumerate(fields):
            fluid_f = copy.deepcopy(f)

            # Set responsive coordinates
            fluid_f.rc_field = Rect(
                left=i * col_width + FLUID_MARGIN,
                top=y,
                right=(i + 1) * col_width - FLUID_MARGIN,
                bottom=y + 22,
            )
            fluid_f.rc_edit_lbl = Rect(
                left=i * col_width + FLUID_MARGIN,
                top=y - FLUID_LABEL_HEIGHT,
                right=i * col_width + 150,
                bottom=y,
            )

            # Set Fluid label and sizing
            fluid_f.label_position = LabelPosition.LEFT
            fluid_f.field_size_type = FieldSizeType.CUSTOM

            # Set Fluid field style based on type
            fluid_f.field_style = self._get_fluid_field_style(f.field_type)

            # Ensure extension data exists
            if fluid_f.ext_data is None:
                fluid_f.ext_data = PnlFieldExtData()
                fluid_f.ext_data_count = 1

            result.append(fluid_f)

        return result

    def _transform_grid(self, grid_pf: PageField, y: int) -> PageField:
        """Transform a Classic grid to Fluid responsive grid."""
        fluid = copy.deepcopy(grid_pf)
        fluid.rc_field = Rect(
            left=0, top=y,
            right=FLUID_PAGE_WIDTH,
            bottom=y + FLUID_GRID_DEFAULT_HEIGHT,
        )
        fluid.grd_allow_col_sort = True
        fluid.field_style = "PSGRID"
        return fluid

    def _transform_grid_column(self, col_pf: PageField) -> PageField:
        """Transform a grid column for Fluid grid."""
        fluid = copy.deepcopy(col_pf)
        fluid.label_position = LabelPosition.ABOVE
        fluid.field_style = self._get_fluid_field_style(col_pf.field_type)
        return fluid

    def _create_subpage_ref(self, sub_name: str, y: int) -> PageField:
        """Create a subpage reference field for Fluid."""
        return PageField(
            field_type=PdmFieldType.SCROLL_BAR,
            rc_field=Rect(left=0, top=y, right=FLUID_PAGE_WIDTH, bottom=y + 50),
            rc_edit_lbl=Rect(left=0, top=0, right=0, bottom=0),
            sub_pnl_name=self._fluid_name(sub_name),
            lbl_type=1,  # NONE
            lbl_loc=0,
            f_use=0,
            defer_proc_mode=True,
        )

    def _transform_secondary_page(self, sec_pf: PageField,
                                   y: int) -> PageField:
        """Transform a secondary page push for Fluid."""
        fluid = copy.deepcopy(sec_pf)
        fluid.rc_field = Rect(
            left=FLUID_MARGIN, top=y,
            right=200, bottom=y + 22,
        )
        fluid.field_style = "PSBUTTON"
        return fluid

    def _get_fluid_field_style(self, field_type: int) -> str:
        """Get the appropriate Fluid CSS style class for a field type."""
        styles = {
            PdmFieldType.EDIT_BOX: "PSEDITBOX",
            PdmFieldType.DROP_DOWN: "PSDROPDOWN",
            PdmFieldType.CHECK_BOX: "PSCHECKBOX",
            PdmFieldType.STATIC_TEXT: "PSDISPLAY",
            PdmFieldType.RADIO_BUTTON: "PSRADIOBUTTON",
            PdmFieldType.IMAGE: "PSIMAGE",
            PdmFieldType.GROUP_BOX: "PSGROUPBOX",
            PdmFieldType.PUSH_BUTTON: "PSBUTTON",
            PdmFieldType.HYPERLINK: "PSHYPERLINK",
            PdmFieldType.LONG_EDIT_BOX: "PSLONGEDIT",
            PdmFieldType.HTML_AREA: "PSHTMLAREA",
        }
        return styles.get(field_type, "")

    def get_transformation_summary(self, original_page: PageDefinition,
                                    fluid_page: PageDefinition) -> dict:
        """Get a summary of transformations applied."""
        return {
            'original_name': original_page.pnl_name,
            'fluid_name': fluid_page.pnl_name,
            'original_field_count': original_page.field_count,
            'fluid_field_count': fluid_page.field_count,
            'original_dimensions': f'{original_page.rc_rect.right}x{original_page.rc_rect.bottom}',
            'fluid_dimensions': f'{fluid_page.rc_rect.right}x{fluid_page.rc_rect.bottom}',
            'fluid_styles_applied': {
                'ff_style': fluid_page.ff_style,
                'phone_ff_style': fluid_page.phone_ff_style,
                'tablet_ff_style': fluid_page.tablet_ff_style,
                'ff_stylesheet': fluid_page.ff_stylesheet,
            },
            'pnl_use_flag': f'0x{fluid_page.pnl_use:X}',
        }
