"""Core data models for PeopleSoft project objects.

Dataclasses mirroring the XML schema observed in PeopleSoft Application Designer
project exports (PeopleTools 8.61.11).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


@dataclass
class ProjectMetadata:
    """From PJM -> PjmDefn row."""
    project_name: str = ""
    source_db: str = ""
    tools_release: str = ""
    language_cd: str = "ENG"
    last_updated: str = ""
    last_updated_by: str = ""
    item_count: int = 0
    items: List[ProjectItem] = field(default_factory=list)


@dataclass
class ProjectItem:
    """From PJM -> PjmPit row."""
    object_type: int = 0
    object_id: int = 0
    object_name: str = ""
    object_value_1: str = ""
    object_value_2: str = ""
    object_value_3: str = ""


@dataclass
class FieldLabel:
    """From DBFldLabel row in RecField."""
    label_id: str = ""
    long_name: str = ""
    short_name: str = ""
    is_default: bool = False


@dataclass
class RecordField:
    """From RecField row inside RDM."""
    field_name: str = ""
    field_type: int = 0        # RecFieldType enum (data type)
    length: int = 0
    decimal_pos: int = 0
    format: int = 0
    labels: List[FieldLabel] = field(default_factory=list)
    long_name: str = ""
    short_name: str = ""
    def_gui_ctl: int = 99
    # Raw XML data preserved for regeneration
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RecordDefinition:
    """From RDM -> RecDefn row."""
    rec_name: str = ""
    rec_type: int = 0          # RecordType enum
    field_count: int = 0
    description: str = ""
    owner_id: str = ""
    audit_rec_name: str = ""
    parent_rec_name: str = ""
    sql_table_name: str = ""
    set_ctrl_field: str = ""
    fields: List[RecordField] = field(default_factory=list)
    # Raw XML data for roundtrip generation
    raw_data: Dict[str, Any] = field(default_factory=dict)
    raw_xml: str = ""


@dataclass
class Rect:
    """Pixel rectangle from rcField/rcEditLbl/rcRect."""
    left: int = 0
    top: int = 0
    right: int = 0
    bottom: int = 0


@dataclass
class ScrollAreaButton:
    """From PdmHdrRowActBtns row."""
    button_field_type: int = 0
    invisible: str = "O"
    button_label_type: int = 0
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScrollArea:
    """From PdmScrollArea row."""
    hdr_show: str = ""
    hdr_row_act_btns: str = ""
    hdr_row_act_btns_align: int = 0
    buttons: List[ScrollAreaButton] = field(default_factory=list)
    nav_buttons: List[Dict[str, Any]] = field(default_factory=list)
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PnlFieldExtData:
    """From PdmPnlFldExt row - extended Fluid properties."""
    grp_box_type: int = 0
    grp_box_html_type: int = 0
    edit_box_html_type: int = 0
    scroll_bar_type: int = 0
    page_pnl_fld_id: str = ""
    parent_pnl_fld_id: str = ""
    placeholder_text: str = ""
    placeholder_type: int = 0
    modal_height: int = 0
    modal_width: int = 0
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PageField:
    """From PdmField row inside PDM. Mirrors the 124-element XML schema."""
    pnl_fld_id: int = 0
    field_type: int = 0        # PdmFieldType enum (UI control type)
    edit_size: int = 0
    rc_field: Rect = field(default_factory=Rect)
    rc_edit_lbl: Rect = field(default_factory=Rect)
    dspl_format: int = 0
    dspl_fill: str = " "
    lbl_type: int = 0
    lbl_loc: int = 0
    lbl_pad_size: int = 0
    use_default_label: bool = False
    label_id: str = ""
    lbl_text: str = ""
    f_use: int = 0
    defer_proc_mode: bool = True
    occurs_level: int = 0
    occurs_count_0: int = 1
    occurs_count_1: int = 1
    occurs_count_2: int = 1
    occurs_offset_0: int = 20
    occurs_offset_1: int = 20
    occurs_offset_2: int = 20
    pnl_field_name: str = ""
    rec_name: str = ""
    field_name: str = ""
    sub_pnl_name: str = ""
    on_value: str = ""
    off_value: str = ""
    assoc_field_num: int = 0
    img_fmt: int = 0
    field_style: str = ""
    label_style: str = ""
    field_size_type: int = 0
    label_position: int = 1
    prcs_name: str = ""
    prcs_type: str = ""
    format_family: str = ""
    disp_fmt_name: str = ""
    prompt_field: str = ""
    popup_menu: str = ""
    tree_ctrl_id: int = 0
    tree_ctrl_typ: int = 0
    multi_rec_tree: bool = False
    node_count: int = 0
    # Grid properties
    grd_column_count: int = 0
    grd_show_col_hdg: bool = False
    grd_show_row_hdg: bool = False
    grd_odd_row_style: str = ""
    grd_even_row_style: str = ""
    grd_active_tab_style: str = ""
    grd_inactive_tab_style: str = ""
    grd_nav_bar_style: str = ""
    grd_label_style: str = ""
    grd_lbl_msg_set: int = 0
    grd_lbl_msg_num: int = 0
    grd_lbl_align: int = 0
    grd_act_typ: int = 0
    grd_allow_col_sort: bool = False
    tab_enable: int = 0
    # Push button / hyperlink properties
    pb_display_type: int = 0
    open_new_window: bool = False
    url_dynamic: bool = False
    url_id: str = ""
    goto_portal: str = ""
    goto_node: str = ""
    goto_menu: str = ""
    goto_pnl_grp: str = ""
    goto_mkt: str = ""
    goto_pnl: str = ""
    goto_pnl_action: int = 0
    srch_by_pnl_data: bool = False
    scroll_action: int = 0
    tool_action: int = 0
    # Content/image
    cont_name: str = ""
    cont_name_over: str = ""
    cont_name_disabled: str = ""
    lbl_image_collapsed: str = ""
    lbl_image_expanded: str = ""
    # GroupBox properties
    adj_hidden_fields: bool = False
    collapse_data_area: bool = False
    default_view_expanded: bool = False
    hide_fields: bool = False
    show_col_hide_rows: bool = False
    leb_expand_field: bool = False
    show_tab_cntl_btn: bool = False
    selection_indicator_type: int = 0
    secure_invisible: bool = False
    enable_as_anchor: bool = False
    url_encoded_by_app: bool = False
    # Sizes
    field_size: int = 0
    html_area_len: int = 0
    html_area_content: str = ""
    img_len: int = 0
    # Scroll area
    scroll_areas: List[ScrollArea] = field(default_factory=list)
    # Grid column marker
    is_grid_column: bool = False
    # Extended data
    ext_data: Optional[PnlFieldExtData] = None
    ext_data_count: int = 0
    # Popup rect
    popup_rect: Rect = field(default_factory=Rect)
    # Related edit
    related_edit_ctrl: bool = False
    # Raw XML for roundtrip
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PageDefinition:
    """From PDM -> PdmDefn row."""
    pnl_name: str = ""
    pnl_type: int = 0         # PageType enum
    description: str = ""
    field_count: int = 0
    rc_rect: Rect = field(default_factory=Rect)
    grid_horz: int = 4
    grid_vert: int = 4
    pnl_style: str = ""
    stylesheet_name: str = ""
    pnl_use: int = 0
    defer_proc_mode: bool = True
    license_code: str = ""
    popup_menu: str = ""
    max_pnl_fld_id: int = 0
    help_context: int = 0
    language_cd: str = "ENG"
    last_updated: str = ""
    last_updated_by: str = ""
    owner_id: str = ""
    # Fluid style properties
    ff_style: str = ""
    tablet_ff_style: str = ""
    phone_ff_style: str = ""
    medium_ff_style: str = ""
    ex_large_ff_style: str = ""
    ff_stylesheet: str = ""
    # PnlExtData
    sec_pg_modal_height: int = 0
    sec_pg_modal_width: int = 0
    # Fields
    fields: List[PageField] = field(default_factory=list)
    # Raw XML for roundtrip
    raw_data: Dict[str, Any] = field(default_factory=dict)
    raw_xml: str = ""


@dataclass
class ComponentPage:
    """From PnlMenuItem row inside PGM."""
    item_name: str = ""
    item_label: str = ""
    pnl_name: str = ""
    hidden: bool = False
    display_only: bool = False
    item_tab: str = ""


@dataclass
class ComponentDefinition:
    """From PGM -> PgmDefn row."""
    pnl_grp_name: str = ""
    market: str = "GBL"
    description: str = ""
    search_rec_name: str = ""
    add_search_rec_name: str = ""
    search_pnl_name: str = ""
    fluid_mode: bool = False
    layout_mode: bool = False
    force_search: bool = False
    incl_navigation: bool = True
    nav_flags: int = 0
    btn_flags: int = 0
    component_type: int = 0
    actions: int = 0
    primary_action: int = 0
    default_action: int = 0
    defer_proc_mode: bool = False
    show_tbar: bool = True
    small_ff_opt: bool = False
    exclude_header: bool = False
    exclude_side: bool = False
    exclude_search: bool = False
    search_type: int = 0
    language_cd: str = "ENG"
    last_updated: str = ""
    last_updated_by: str = ""
    # Pages
    pages: List[ComponentPage] = field(default_factory=list)
    del_pages: List[ComponentPage] = field(default_factory=list)
    # Raw XML for roundtrip
    raw_data: Dict[str, Any] = field(default_factory=dict)
    raw_xml: str = ""
