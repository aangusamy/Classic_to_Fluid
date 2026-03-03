"""Layer 1: XML Parser for PeopleSoft Application Designer project exports.

Parses the XML file exported from Application Designer into structured
Python model objects. Handles the specific XML patterns found in PeopleSoft
exports (PeopleTools 8.61.11):

- No single root element (instances are siblings)
- HANDLE/POINTER text before nested rowsets
- Dotted element names (rcField.left)
- PeopleCode source in <peoplecode_text> (HTML-entity-encoded)
- PeopleCode binary in <peoplecode_blob> (base64)
"""
import xml.etree.ElementTree as ET
from html import unescape
from typing import Dict, List, Any, Optional
import os
import configparser

from src.models.project import (
    ProjectMetadata, ProjectItem, RecordDefinition, RecordField,
    FieldLabel, PageDefinition, PageField, Rect, ScrollArea,
    ScrollAreaButton, PnlFieldExtData, ComponentDefinition,
    ComponentPage,
)
from src.models.peoplecode import PeopleCodeProgram, PeopleCodeReference


class PSProjectXMLParser:
    """Parses a PeopleSoft project XML file into model objects."""

    def __init__(self, xml_path: str):
        self.xml_path = xml_path
        self.ini_path = self._find_ini_path(xml_path)
        self.project: Optional[ProjectMetadata] = None
        self.records: Dict[str, RecordDefinition] = {}
        self.pages: Dict[str, PageDefinition] = {}
        self.components: Dict[str, ComponentDefinition] = {}
        self.peoplecode: List[PeopleCodeProgram] = []
        self.field_definitions: Dict[str, dict] = {}

    def _find_ini_path(self, xml_path: str) -> Optional[str]:
        """Find the .ini file next to the XML file."""
        directory = os.path.dirname(xml_path)
        base = os.path.splitext(os.path.basename(xml_path))[0]
        ini_path = os.path.join(directory, f"{base}.ini")
        if os.path.exists(ini_path):
            return ini_path
        return None

    def parse(self) -> None:
        """Main parse entry point. Reads and parses the XML file."""
        tools_release = ""
        if self.ini_path:
            tools_release = self._parse_ini()

        # Read file and wrap in synthetic root (PS XML has no single root)
        with open(self.xml_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Remove XML declaration if present
        if content.startswith('<?xml'):
            decl_end = content.index('?>') + 2
            content = content[decl_end:]

        # Remove comment
        content = content.strip()
        if content.startswith('<!--'):
            comment_end = content.index('-->') + 3
            content = content[comment_end:]

        # Wrap in synthetic root
        wrapped = f"<root>{content}</root>"
        root = ET.fromstring(wrapped)

        # Parse each instance
        for instance in root.findall('instance'):
            cls = instance.get('class', '')
            if cls == 'PJM':
                self._parse_pjm(instance, tools_release)
            elif cls == 'RDM':
                self._parse_rdm(instance)
            elif cls == 'FIELD':
                self._parse_field_def(instance)
            elif cls == 'PGM':
                self._parse_pgm(instance)
            elif cls == 'PDM':
                self._parse_pdm(instance)
            elif cls == 'PCM':
                self._parse_pcm(instance)

    def _parse_ini(self) -> str:
        """Parse the .ini file for tools release info."""
        config = configparser.ConfigParser()
        config.read(self.ini_path)
        return config.get('GENERAL', 'TOOLSREL', fallback='')

    # ---- Helper methods ----

    def _get_text(self, elem: ET.Element, tag: str, default: str = '') -> str:
        """Get text content of a child element."""
        child = elem.find(tag)
        if child is not None and child.text is not None:
            return child.text.strip()
        return default

    def _get_int(self, elem: ET.Element, tag: str, default: int = 0) -> int:
        """Get integer value of a child element."""
        text = self._get_text(elem, tag, str(default))
        try:
            return int(text)
        except (ValueError, TypeError):
            return default

    def _get_bool(self, elem: ET.Element, tag: str, default: bool = False) -> bool:
        """Get boolean (0/1) value of a child element."""
        return self._get_int(elem, tag, 1 if default else 0) != 0

    def _get_nested_rowset(self, elem: ET.Element, handle_tag: str) -> List[ET.Element]:
        """Get rows from a nested rowset inside a HANDLE/POINTER element."""
        handle_elem = elem.find(handle_tag)
        if handle_elem is None:
            return []
        rowset = handle_elem.find('rowset')
        if rowset is None:
            return []
        return rowset.findall('row')

    def _get_all_raw_data(self, row: ET.Element) -> Dict[str, Any]:
        """Extract all direct child elements as raw key:value dict."""
        data = {}
        for child in row:
            tag = child.tag
            nested_rowset = child.find('rowset')
            if nested_rowset is not None:
                # Nested rowset - store as list of dicts
                rows_data = []
                for sub_row in nested_rowset.findall('row'):
                    rows_data.append(self._get_all_raw_data(sub_row))
                data[tag] = rows_data
            else:
                data[tag] = child.text.strip() if child.text else ''
        return data

    # ---- PJM parsing ----

    def _parse_pjm(self, instance: ET.Element, tools_release: str) -> None:
        """Parse PJM (Project Manager) instance."""
        defn_rows = self._get_nested_rowset(instance, 'rowset/../../..')
        # PJM has rowsets as direct children of instance
        rowset = instance.find('rowset')
        if rowset is None:
            return

        row = rowset.find('row')
        if row is None:
            return

        self.project = ProjectMetadata(
            project_name=self._get_text(row, 'szProjectName'),
            source_db=self._get_text(row, 'szSrcDBName'),
            tools_release=tools_release,
            language_cd=self._get_text(row, 'szLanguageCd', 'ENG'),
            last_updated=self._get_text(row, 'szLastUpdDttm'),
            last_updated_by=self._get_text(row, 'szLastUpdOprId'),
            item_count=self._get_int(row, 'nProjectCount'),
        )

        # Parse PjmPit items
        pit_rows = self._get_nested_rowset(row, 'lpPit')
        for pit_row in pit_rows:
            item = ProjectItem(
                object_type=self._get_int(pit_row, 'eObjectType'),
                object_id=self._get_int(pit_row, 'eObjectID_0'),
                object_name=self._get_text(pit_row, 'szObjectValue_0'),
                object_value_1=self._get_text(pit_row, 'szObjectValue_1'),
                object_value_2=self._get_text(pit_row, 'szObjectValue_2'),
                object_value_3=self._get_text(pit_row, 'szObjectValue_3'),
            )
            self.project.items.append(item)

    # ---- RDM parsing ----

    def _parse_rdm(self, instance: ET.Element) -> None:
        """Parse RDM (Record Definition Manager) instance."""
        rowset = instance.find('rowset')
        if rowset is None:
            return

        for row in rowset.findall('row'):
            rec_name = self._get_text(row, 'szRecName')
            if not rec_name:
                continue

            rec_def = RecordDefinition(
                rec_name=rec_name,
                rec_type=self._get_int(row, 'eRecType'),
                field_count=self._get_int(row, 'nFieldCount'),
                description=self._get_text(row, 'szRecDescr'),
                owner_id=self._get_text(row, 'szObjectOwnerId'),
                audit_rec_name=self._get_text(row, 'szAuditRecName'),
                parent_rec_name=self._get_text(row, 'szParentRecName'),
                sql_table_name=self._get_text(row, 'szSqlTableName'),
                set_ctrl_field=self._get_text(row, 'szSetCntrlFld'),
                raw_data=self._get_all_raw_data(row),
            )

            # Parse RecField entries
            field_rows = self._get_nested_rowset(row, 'hRft')
            for field_row in field_rows:
                rec_field = RecordField(
                    field_name=self._get_text(field_row, 'atmFieldName'),
                    field_type=self._get_int(field_row, 'eFieldType'),
                    length=self._get_int(field_row, 'nLength'),
                    decimal_pos=self._get_int(field_row, 'nDecimalPos'),
                    format=self._get_int(field_row, 'eFormat'),
                    long_name=self._get_text(field_row, 'atmLongName'),
                    short_name=self._get_text(field_row, 'atmShortName'),
                    raw_data=self._get_all_raw_data(field_row),
                )

                # Parse DBFldLabel entries
                label_rows = self._get_nested_rowset(field_row, 'hDBFldLabel')
                for label_row in label_rows:
                    label = FieldLabel(
                        label_id=self._get_text(label_row, 'atmLabelID'),
                        long_name=self._get_text(label_row, 'atmLongName'),
                        short_name=self._get_text(label_row, 'atmShortName'),
                        is_default=self._get_bool(label_row, 'bIsDefault'),
                    )
                    rec_field.labels.append(label)

                rec_def.fields.append(rec_field)

            self.records[rec_name] = rec_def

    # ---- FIELD definition parsing ----

    def _parse_field_def(self, instance: ET.Element) -> None:
        """Parse standalone FIELD instance."""
        rowset = instance.find('rowset')
        if rowset is None:
            return
        for row in rowset.findall('row'):
            field_name = self._get_text(row, 'atmFieldName',
                                        self._get_text(row, 'szFieldName'))
            if field_name:
                self.field_definitions[field_name] = self._get_all_raw_data(row)

    # ---- PGM parsing ----

    def _parse_pgm(self, instance: ET.Element) -> None:
        """Parse PGM (Component/Panel Group Manager) instance."""
        rowset = instance.find('rowset')
        if rowset is None:
            return

        for row in rowset.findall('row'):
            comp = ComponentDefinition(
                pnl_grp_name=self._get_text(row, 'szPnlGrpName'),
                market=self._get_text(row, 'szMarket', 'GBL'),
                description=self._get_text(row, 'szPgmDescr'),
                search_rec_name=self._get_text(row, 'szSearchRecName'),
                add_search_rec_name=self._get_text(row, 'szAddSearchRecName'),
                search_pnl_name=self._get_text(row, 'szSearchPnlName'),
                fluid_mode=self._get_bool(row, 'bFluidMode'),
                layout_mode=self._get_bool(row, 'bLayoutMode'),
                force_search=self._get_bool(row, 'bForceSearch'),
                incl_navigation=self._get_bool(row, 'bInclNavigation'),
                nav_flags=self._get_int(row, 'nNavFlags'),
                btn_flags=self._get_int(row, 'nBtnFlags'),
                component_type=self._get_int(row, 'eComponentType'),
                actions=self._get_int(row, 'wActions'),
                primary_action=self._get_int(row, 'ePrimaryAction'),
                default_action=self._get_int(row, 'eDefaultAction'),
                defer_proc_mode=self._get_bool(row, 'bDeferProcMode'),
                show_tbar=self._get_bool(row, 'bShowTbar'),
                small_ff_opt=self._get_bool(row, 'bSmallFFOpt'),
                exclude_header=self._get_bool(row, 'bExcludeHeader'),
                exclude_side=self._get_bool(row, 'bExcludeSide'),
                exclude_search=self._get_bool(row, 'bExcludeSearch'),
                search_type=self._get_int(row, 'eSearchType'),
                language_cd=self._get_text(row, 'szLanguageCd', 'ENG'),
                last_updated=self._get_text(row, 'szLastUpdDttm'),
                last_updated_by=self._get_text(row, 'szLastUpdOprId'),
                raw_data=self._get_all_raw_data(row),
            )

            # Parse component pages (PnlMenuItem)
            page_rows = self._get_nested_rowset(row, 'hPgt')
            for page_row in page_rows:
                page = ComponentPage(
                    item_name=self._get_text(page_row, 'szItemName'),
                    item_label=self._get_text(page_row, 'szItemLabel'),
                    pnl_name=self._get_text(page_row, 'szPnlName'),
                    hidden=self._get_bool(page_row, 'bHidden'),
                    display_only=self._get_bool(page_row, 'bDisplayOnly'),
                    item_tab=self._get_text(page_row, 'szItemTab'),
                )
                comp.pages.append(page)

            # Parse delete pages (PnlDelItem)
            del_page_rows = self._get_nested_rowset(row, 'hDelPgt')
            for del_row in del_page_rows:
                del_page = ComponentPage(
                    item_name=self._get_text(del_row, 'szItemName'),
                    item_label=self._get_text(del_row, 'szItemLabel'),
                    pnl_name=self._get_text(del_row, 'szPnlName'),
                    hidden=self._get_bool(del_row, 'bHidden'),
                    display_only=self._get_bool(del_row, 'bDisplayOnly'),
                )
                comp.del_pages.append(del_page)

            self.components[comp.pnl_grp_name] = comp

    # ---- PDM parsing ----

    def _parse_pdm(self, instance: ET.Element) -> None:
        """Parse PDM (Page Definition Manager) instance."""
        rowset = instance.find('rowset')
        if rowset is None:
            return

        for row in rowset.findall('row'):
            page_def = PageDefinition(
                pnl_name=self._get_text(row, 'szPnlName'),
                pnl_type=self._get_int(row, 'ePnlType'),
                description=self._get_text(row, 'szDescr'),
                field_count=self._get_int(row, 'nFieldCount'),
                rc_rect=Rect(
                    left=self._get_int(row, 'rcRect.left'),
                    top=self._get_int(row, 'rcRect.top'),
                    right=self._get_int(row, 'rcRect.right'),
                    bottom=self._get_int(row, 'rcRect.bottom'),
                ),
                grid_horz=self._get_int(row, 'nGridHorz', 4),
                grid_vert=self._get_int(row, 'nGridVert', 4),
                pnl_style=self._get_text(row, 'atmPnlStyle'),
                stylesheet_name=self._get_text(row, 'szStyleSheetName'),
                pnl_use=self._get_int(row, 'fPnlUse'),
                defer_proc_mode=self._get_bool(row, 'bDeferProcMode'),
                license_code=self._get_text(row, 'szLicenseCode'),
                popup_menu=self._get_text(row, 'szPopupMenu'),
                max_pnl_fld_id=self._get_int(row, 'nMaxPnlFldID'),
                help_context=self._get_int(row, 'lHelpContext'),
                language_cd=self._get_text(row, 'szLanguageCd', 'ENG'),
                last_updated=self._get_text(row, 'szLastUpdDttm'),
                last_updated_by=self._get_text(row, 'szLastUpdOprId'),
                owner_id=self._get_text(row, 'szObjectOwnerId'),
                ff_style=self._get_text(row, 'atmFFStyle'),
                tablet_ff_style=self._get_text(row, 'atmTabletFFStyle'),
                phone_ff_style=self._get_text(row, 'atmPhoneFFStyle'),
                medium_ff_style=self._get_text(row, 'atmMediumFFStyle'),
                ex_large_ff_style=self._get_text(row, 'atmExLargeFFStyle'),
                ff_stylesheet=self._get_text(row, 'szFFStyleSheetName'),
                raw_data=self._get_all_raw_data(row),
            )

            # Parse PdmPnlExt
            ext_rows = self._get_nested_rowset(row, 'hPnlExtData')
            for ext_row in ext_rows:
                page_def.sec_pg_modal_height = self._get_int(ext_row, 'nSecPgModalHeight')
                page_def.sec_pg_modal_width = self._get_int(ext_row, 'nSecPgModalWidth')

            # Parse page fields (PdmField)
            field_rows = self._get_nested_rowset(row, 'hPft')
            for field_row in field_rows:
                pf = self._parse_page_field(field_row)
                page_def.fields.append(pf)

            if not page_def.pnl_name:
                continue
            self.pages[page_def.pnl_name] = page_def

    def _parse_page_field(self, row: ET.Element) -> PageField:
        """Parse a single PdmField row with all 124 attributes."""
        pf = PageField(
            pnl_fld_id=self._get_int(row, 'nPnlFldID'),
            field_type=self._get_int(row, 'eFieldType'),
            edit_size=self._get_int(row, 'nEditSize'),
            rc_field=Rect(
                left=self._get_int(row, 'rcField.left'),
                top=self._get_int(row, 'rcField.top'),
                right=self._get_int(row, 'rcField.right'),
                bottom=self._get_int(row, 'rcField.bottom'),
            ),
            rc_edit_lbl=Rect(
                left=self._get_int(row, 'rcEditLbl.left'),
                top=self._get_int(row, 'rcEditLbl.top'),
                right=self._get_int(row, 'rcEditLbl.right'),
                bottom=self._get_int(row, 'rcEditLbl.bottom'),
            ),
            dspl_format=self._get_int(row, 'fDsplFormat'),
            dspl_fill=self._get_text(row, 'cDsplFill', ' '),
            lbl_type=self._get_int(row, 'eLblType'),
            lbl_loc=self._get_int(row, 'eLblLoc'),
            lbl_pad_size=self._get_int(row, 'nLblPadSize'),
            use_default_label=self._get_bool(row, 'bUseDefaultLabel'),
            label_id=self._get_text(row, 'atmLabelID'),
            lbl_text=self._get_text(row, 'atmLblText'),
            f_use=self._get_int(row, 'fUse'),
            defer_proc_mode=self._get_bool(row, 'bDeferProcMode'),
            occurs_level=self._get_int(row, 'nOccursLevel'),
            occurs_count_0=self._get_int(row, 'nOccursCount_0', 1),
            occurs_count_1=self._get_int(row, 'nOccursCount_1', 1),
            occurs_count_2=self._get_int(row, 'nOccursCount_2', 1),
            occurs_offset_0=self._get_int(row, 'nOccursOffset_0', 20),
            occurs_offset_1=self._get_int(row, 'nOccursOffset_1', 20),
            occurs_offset_2=self._get_int(row, 'nOccursOffset_2', 20),
            pnl_field_name=self._get_text(row, 'atmPnlFieldName'),
            rec_name=self._get_text(row, 'atmRecName'),
            field_name=self._get_text(row, 'atmFieldName'),
            sub_pnl_name=self._get_text(row, 'atmSubPnlName'),
            on_value=self._get_text(row, 'szOnValue'),
            off_value=self._get_text(row, 'szOffValue'),
            assoc_field_num=self._get_int(row, 'nAssocFieldNum'),
            img_fmt=self._get_int(row, 'eImgFmt'),
            field_style=self._get_text(row, 'atmFieldStyle'),
            label_style=self._get_text(row, 'atmLabelStyle'),
            field_size_type=self._get_int(row, 'eFieldSizeType'),
            label_position=self._get_int(row, 'eLabelPosition'),
            prcs_name=self._get_text(row, 'atmPrcsName'),
            prcs_type=self._get_text(row, 'atmPrcsType'),
            format_family=self._get_text(row, 'atmFormatFamily'),
            disp_fmt_name=self._get_text(row, 'atmDispFmtName'),
            prompt_field=self._get_text(row, 'atmPromptField'),
            popup_menu=self._get_text(row, 'atmPopupMenu'),
            tree_ctrl_id=self._get_int(row, 'nTreeCtrlId'),
            tree_ctrl_typ=self._get_int(row, 'eTreeCtrlTyp'),
            multi_rec_tree=self._get_bool(row, 'bMultiRecTree'),
            node_count=self._get_int(row, 'nNodeCount'),
            grd_column_count=self._get_int(row, 'nGrdColumnCount'),
            grd_show_col_hdg=self._get_bool(row, 'bGrdShowColHdg'),
            grd_show_row_hdg=self._get_bool(row, 'bGrdShowRowHdg'),
            grd_odd_row_style=self._get_text(row, 'atmGrdOddRowStyle'),
            grd_even_row_style=self._get_text(row, 'atmGrdEvenRowStyle'),
            grd_active_tab_style=self._get_text(row, 'atmGrdActiveTabStyle'),
            grd_inactive_tab_style=self._get_text(row, 'atmGrdInactiveTabStyle'),
            grd_nav_bar_style=self._get_text(row, 'atmGrdNavBarStyle'),
            grd_label_style=self._get_text(row, 'atmGrdLabelStyle'),
            grd_lbl_msg_set=self._get_int(row, 'nGrdLblMsgSet'),
            grd_lbl_msg_num=self._get_int(row, 'nGrdLblMsgNum'),
            grd_lbl_align=self._get_int(row, 'nGrdLblAlign'),
            grd_act_typ=self._get_int(row, 'nGrdActTyp'),
            grd_allow_col_sort=self._get_bool(row, 'bGrdAllowColSort'),
            tab_enable=self._get_int(row, 'nTabEnable'),
            pb_display_type=self._get_int(row, 'ePbDisplayType'),
            open_new_window=self._get_bool(row, 'bOpenNewWindow'),
            url_dynamic=self._get_bool(row, 'bURLDynamic'),
            url_id=self._get_text(row, 'atmURLId'),
            goto_portal=self._get_text(row, 'atmGoToPortalName'),
            goto_node=self._get_text(row, 'atmGoToNodeName'),
            goto_menu=self._get_text(row, 'atmGoToMenuName'),
            goto_pnl_grp=self._get_text(row, 'atmGoToPnlGrpName'),
            goto_mkt=self._get_text(row, 'atmGoToMktName'),
            goto_pnl=self._get_text(row, 'atmGoToPnlName'),
            goto_pnl_action=self._get_int(row, 'eGoToPnlAction'),
            srch_by_pnl_data=self._get_bool(row, 'bSrchByPnlData'),
            scroll_action=self._get_int(row, 'eScrollAction'),
            tool_action=self._get_int(row, 'eToolAction'),
            cont_name=self._get_text(row, 'atmContName'),
            cont_name_over=self._get_text(row, 'atmContNameOver'),
            cont_name_disabled=self._get_text(row, 'atmContNameDisabled'),
            lbl_image_collapsed=self._get_text(row, 'atmLblImageCollapsed'),
            lbl_image_expanded=self._get_text(row, 'atmLblImageExpanded'),
            adj_hidden_fields=self._get_bool(row, 'bAdjHiddenFields'),
            collapse_data_area=self._get_bool(row, 'bCollapseDataArea'),
            default_view_expanded=self._get_bool(row, 'bDefaultViewExpanded'),
            hide_fields=self._get_bool(row, 'bHideFields'),
            show_col_hide_rows=self._get_bool(row, 'bShowColHideRows'),
            leb_expand_field=self._get_bool(row, 'bLEBExpandField'),
            show_tab_cntl_btn=self._get_bool(row, 'bShowTabCntlBtn'),
            selection_indicator_type=self._get_int(row, 'eSelectionIndicatorType'),
            secure_invisible=self._get_bool(row, 'bSecureInvisible'),
            enable_as_anchor=self._get_bool(row, 'bEnableAsAnchor'),
            url_encoded_by_app=self._get_bool(row, 'bURLEncodedByApp'),
            field_size=self._get_int(row, 'nFieldSize'),
            html_area_len=self._get_int(row, 'lHtmlAreaLen'),
            img_len=self._get_int(row, 'lImgLen'),
            is_grid_column=self._get_bool(row, 'bIsGridColumn'),
            related_edit_ctrl=self._get_bool(row, 'bRelatedEditCtrl'),
            ext_data_count=self._get_int(row, 'nPnlFldExtCount'),
            popup_rect=Rect(
                left=self._get_int(row, 'rcPopupRect.left'),
                top=self._get_int(row, 'rcPopupRect.top'),
                right=self._get_int(row, 'rcPopupRect.right'),
                bottom=self._get_int(row, 'rcPopupRect.bottom'),
            ),
            raw_data=self._get_all_raw_data(row),
        )

        # Parse scroll areas
        scroll_rows = self._get_nested_rowset(row, 'hScrollArea')
        for scroll_row in scroll_rows:
            scroll = ScrollArea(
                hdr_show=self._get_text(scroll_row, 'eHdrShow'),
                hdr_row_act_btns=self._get_text(scroll_row, 'eHdrRowActBtns'),
                hdr_row_act_btns_align=self._get_int(scroll_row, 'eHdrRowActBtnsAlign'),
                raw_data=self._get_all_raw_data(scroll_row),
            )
            # Parse header action buttons
            btn_rows = self._get_nested_rowset(scroll_row, 'lpHdrRowActBtnsData')
            for btn_row in btn_rows:
                btn = ScrollAreaButton(
                    button_field_type=self._get_int(btn_row, 'eButtonFieldType'),
                    invisible=self._get_text(btn_row, 'eInvisible', 'O'),
                    button_label_type=self._get_int(btn_row, 'eButtonLabelType'),
                    raw_data=self._get_all_raw_data(btn_row),
                )
                scroll.buttons.append(btn)
            pf.scroll_areas.append(scroll)

        # Parse field extension data
        ext_rows = self._get_nested_rowset(row, 'hPnlFldExt')
        for ext_row in ext_rows:
            pf.ext_data = PnlFieldExtData(
                grp_box_type=self._get_int(ext_row, 'eGrpBoxType'),
                grp_box_html_type=self._get_int(ext_row, 'eGrpBoxHtmlType'),
                raw_data=self._get_all_raw_data(ext_row),
            )

        return pf

    # ---- PCM parsing ----

    def _parse_pcm(self, instance: ET.Element) -> None:
        """Parse PCM (PeopleCode Manager) instance."""
        rowset = instance.find('rowset')
        if rowset is None:
            return

        for row in rowset.findall('row'):
            pc = PeopleCodeProgram(
                object_id_0=self._get_int(row, 'eObjectID_0'),
                object_value_0=self._get_text(row, 'szObjectValue_0'),
                object_id_1=self._get_int(row, 'eObjectID_1'),
                object_value_1=self._get_text(row, 'szObjectValue_1'),
                object_id_2=self._get_int(row, 'eObjectID_2'),
                object_value_2=self._get_text(row, 'szObjectValue_2'),
                object_id_3=self._get_int(row, 'eObjectID_3'),
                object_value_3=self._get_text(row, 'szObjectValue_3'),
                object_id_4=self._get_int(row, 'eObjectID_4'),
                object_value_4=self._get_text(row, 'szObjectValue_4'),
                object_id_5=self._get_int(row, 'eObjectID_5'),
                object_value_5=self._get_text(row, 'szObjectValue_5'),
                object_id_6=self._get_int(row, 'eObjectID_6'),
                object_value_6=self._get_text(row, 'szObjectValue_6'),
                name_count=self._get_int(row, 'nNameCount'),
                last_updated=self._get_text(row, 'szLastUpdDttm'),
                last_updated_by=self._get_text(row, 'szLastUpdOprId'),
                run_location=self._get_int(row, 'eRunLocation'),
                license_code=self._get_text(row, 'szLicenseCode'),
                prog_flag=self._get_int(row, 'eProgFlag'),
                extends_class=self._get_text(row, 'szExtendsClass'),
                raw_data=self._get_all_raw_data(row),
            )

            # Parse source
            src_rows = self._get_nested_rowset(row, 'lpProgSource')
            for src_row in src_rows:
                pc.source_len = self._get_int(src_row, 'lSourceLen')
                pc.pc_version = self._get_int(src_row, 'nPCVersion', 133)

            # Parse references (PcmPnt)
            ref_rows = self._get_nested_rowset(row, 'lpPnt')
            for ref_row in ref_rows:
                ref = PeopleCodeReference(
                    rec_name=self._get_text(ref_row, 'szRecName'),
                    field_name=self._get_text(ref_row, 'szFieldName'),
                    package_root=self._get_text(ref_row, 'szPackageRoot'),
                    qualify_path=self._get_text(ref_row, 'szQualifyPath'),
                    app_class_method=self._get_text(ref_row, 'szAppClassMethod'),
                )
                pc.references.append(ref)

        # PeopleCode text and blob are siblings of the rowset, not inside it
        pc_text_elem = instance.find('peoplecode_text')
        if pc_text_elem is not None and pc_text_elem.text:
            pc.source_text = unescape(pc_text_elem.text)

        pc_blob_elem = instance.find('peoplecode_blob')
        if pc_blob_elem is not None and pc_blob_elem.text:
            pc.blob_base64 = pc_blob_elem.text.strip()

        self.peoplecode.append(pc)

    def get_summary(self) -> dict:
        """Return a summary of parsed objects."""
        return {
            'project': self.project.project_name if self.project else 'N/A',
            'source_db': self.project.source_db if self.project else 'N/A',
            'tools_release': self.project.tools_release if self.project else 'N/A',
            'records': len(self.records),
            'pages': len(self.pages),
            'components': len(self.components),
            'peoplecode': len(self.peoplecode),
            'field_definitions': len(self.field_definitions),
            'record_names': sorted(self.records.keys()),
            'page_names': sorted(self.pages.keys()),
            'component_names': sorted(self.components.keys()),
            'peoplecode_attachments': [pc.attachment_key for pc in self.peoplecode],
        }
