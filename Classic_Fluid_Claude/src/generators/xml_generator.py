"""Layer 6: XML Generator for PeopleSoft Application Designer import.

Generates valid PeopleSoft Application Designer XML matching the exact
schema observed in TEST_FLUID.XML.

Critical Schema Rules:
  1. XML declaration: <?xml version='1.0'?> (single quotes, no encoding)
  2. Warning comment: <!--Warning : Don't edit this file -->
  3. Instances as sibling elements (no wrapper root)
  4. HANDLE/POINTER text before nested rowsets
  5. Empty elements as <tag></tag> (not self-closing)
  6. Boolean values as 0/1 (not true/false)
  7. Element order within rows is FIXED
  8. Dotted element names preserved: <rcField.left>
"""
from typing import TextIO, List, Dict, Optional
from datetime import datetime
import os
import configparser

from src.models.project import (
    ProjectMetadata, RecordDefinition, PageDefinition, PageField,
    ComponentDefinition, Rect, ScrollArea,
)
from src.models.peoplecode import PeopleCodeProgram


class PSXMLGenerator:
    """Generates valid PeopleSoft Application Designer import XML."""

    def __init__(self):
        self.timestamp = datetime.now().strftime('%Y-%m-%d-%H.%M.%S.000000')

    def generate(self, project: ProjectMetadata,
                 records: Dict[str, RecordDefinition],
                 pages: Dict[str, PageDefinition],
                 components: Dict[str, ComponentDefinition],
                 peoplecode: List[PeopleCodeProgram],
                 output_dir: str,
                 project_name: str = None) -> str:
        """Generate the complete project XML and INI files.

        Returns the path to the generated XML file.
        """
        proj_name = project_name or f"FL_{project.project_name}"
        proj_dir = os.path.join(output_dir, proj_name)
        os.makedirs(proj_dir, exist_ok=True)

        xml_path = os.path.join(proj_dir, f"{proj_name}.XML")
        ini_path = os.path.join(proj_dir, f"{proj_name}.ini")

        # Generate XML
        with open(xml_path, 'w', encoding='utf-8') as f:
            self._write_header(f)
            self._write_pjm(f, project, records, pages, components, peoplecode,
                            proj_name)

            # Write RDM instances (records)
            for rec_def in records.values():
                self._write_rdm(f, rec_def)

            # Write PGM instances (components)
            for comp_def in components.values():
                self._write_pgm(f, comp_def)

            # Write PDM instances (pages)
            for page_def in pages.values():
                self._write_pdm(f, page_def)

            # Write PCM instances (PeopleCode)
            for pc in peoplecode:
                self._write_pcm(f, pc)

        # Generate INI
        self._write_ini(ini_path, project)

        return xml_path

    def _write_header(self, f: TextIO) -> None:
        f.write("<?xml version='1.0'?>\n")
        f.write("  <!--Warning : Don't edit this file -->\n")

    def _w(self, f: TextIO, indent: int, tag: str, value: str) -> None:
        """Write a single XML element with proper indentation."""
        spaces = ' ' * indent
        f.write(f'{spaces}<{tag}>{value}</{tag}>\n')

    def _wb(self, f: TextIO, indent: int, tag: str, value: bool) -> None:
        """Write a boolean element (0/1)."""
        self._w(f, indent, tag, '1' if value else '0')

    def _wi(self, f: TextIO, indent: int, tag: str, value: int) -> None:
        """Write an integer element."""
        self._w(f, indent, tag, str(value))

    # ---- PJM Generation ----

    def _write_pjm(self, f: TextIO, project: ProjectMetadata,
                   records, pages, components, peoplecode,
                   proj_name: str) -> None:
        """Write the PJM (Project) instance."""
        f.write('  <instance class="PJM">\n')
        f.write('    <rowset name="PjmDefn" size="2872" count="1">\n')
        f.write('      <row>\n')

        self._w(f, 8, 'szLastUpdDttm', self.timestamp)
        self._w(f, 8, 'szLastUpdOprId', 'PS')
        self._w(f, 8, 'szObjectOwnerID', '')
        self._wi(f, 8, 'nUseCount', 1)
        self._wb(f, 8, 'bUseUpdate', True)
        self._wi(f, 8, 'lVersion', 1)
        self._wi(f, 8, 'lSwapVersion', 0)
        self._wi(f, 8, 'nSwapNum', 0)
        self._w(f, 8, 'szProjectName', proj_name)
        self._w(f, 8, 'szLanguageCd', 'ENG')
        self._w(f, 8, 'szProjectDescr', '')
        self._w(f, 8, 'szSrcDBName', project.source_db)
        self._w(f, 8, 'szSrcOprId', 'PS')
        self._w(f, 8, 'szSessionId', '')
        self._w(f, 8, 'szRunDtTm', self.timestamp)
        self._w(f, 8, 'szTgtServerName', '')
        self._w(f, 8, 'szTgtDBName', '')
        self._w(f, 8, 'szTgtOprId', '')
        self._wi(f, 8, 'fReportFilter', 16232832)
        self._wi(f, 8, 'eTargetOrientation', 0)
        self._wi(f, 8, 'eCompareType', 1)
        self._wi(f, 8, 'fKeepTgt', 31)
        self._wi(f, 8, 'nCommitLimit', 50)
        self._w(f, 8, 'szCompRelease', '')
        self._w(f, 8, 'szCompRelDttm', '')
        self._wb(f, 8, 'bMaintenanceProject', False)
        self._wb(f, 8, 'bUseDbFieldNameAttrib', False)
        self._w(f, 8, 'szReleaseLabel', '')
        self._w(f, 8, 'szReleaseDttm', '')
        self._wi(f, 8, 'nDescrLongLen', 0)
        f.write('        <hDescrLong>HANDLE</hDescrLong>\n')

        # Count project items
        item_count = len(records) + len(pages) + len(components) + len(peoplecode)
        self._wi(f, 8, 'nProjectCount', item_count)

        # Write PjmPit
        f.write('        <lpPit> POINTER\n')
        f.write(f'          <rowset name="PjmPit" size="{item_count * 856}" count="{item_count}">\n')

        # Records (eObjectType=0, eObjectID_0=1)
        for rec_name in records:
            self._write_pjm_pit(f, 0, 1, rec_name)

        # Pages (eObjectType=5, eObjectID_0=9)
        for pnl_name in pages:
            self._write_pjm_pit(f, 5, 9, pnl_name)

        # Components (eObjectType=3, eObjectID_0=10)
        for comp_name in components:
            self._write_pjm_pit(f, 3, 10, comp_name)

        # PeopleCode (eObjectType=8)
        for pc in peoplecode:
            self._write_pjm_pit(f, 8, pc.object_id_0, pc.object_value_0,
                                pc.object_value_1, pc.object_value_2,
                                pc.object_value_3)

        f.write('          </rowset>\n')
        f.write('        </lpPit>\n')

        # Security section (empty)
        self._wi(f, 8, 'nSecurityCount', 0)
        f.write('        <lpSec>POINTER</lpSec>\n')

        f.write('      </row>\n')
        f.write('    </rowset>\n')
        f.write('  </instance>\n')

    def _write_pjm_pit(self, f: TextIO, obj_type: int, obj_id: int,
                       val0: str, val1: str = '', val2: str = '',
                       val3: str = '') -> None:
        """Write a single PjmPit row."""
        f.write('            <row>\n')
        self._wi(f, 14, 'eObjectType', obj_type)
        self._w(f, 14, 'szObjectValue_0', val0)
        self._w(f, 14, 'szObjectValue_1', val1)
        self._w(f, 14, 'szObjectValue_2', val2)
        self._w(f, 14, 'szObjectValue_3', val3)
        self._wi(f, 14, 'eObjectID_0', obj_id)
        self._wi(f, 14, 'eObjectID_1', 0)
        self._wi(f, 14, 'eObjectID_2', 0)
        self._wi(f, 14, 'eObjectID_3', 0)
        self._wb(f, 14, 'bExecute', False)
        self._wi(f, 14, 'eSourceStatus', 0)
        self._wi(f, 14, 'eTargetStatus', 0)
        self._wi(f, 14, 'eUpgradeAction', 0)
        self._wb(f, 14, 'bTakeAction', True)
        self._wb(f, 14, 'bCopyDone', False)
        self._wi(f, 14, 'eRowStatus', 3)
        f.write('            </row>\n')

    # ---- RDM Generation ----

    def _write_rdm(self, f: TextIO, rec: RecordDefinition) -> None:
        """Write an RDM instance using preserved raw data for fidelity."""
        # For records, we preserve the original XML structure via raw_data
        # This ensures field definitions, labels, etc. are exact
        f.write('  <instance class="RDM">\n')
        f.write('    <rowset name="RecDefn" size="920" count="1">\n')
        f.write('      <row>\n')

        self._w(f, 8, 'szLastUpdDttm', rec.raw_data.get('szLastUpdDttm', self.timestamp))
        self._w(f, 8, 'szLastUpdOprId', rec.raw_data.get('szLastUpdOprId', 'PS'))
        self._w(f, 8, 'szObjectOwnerId', rec.owner_id)
        self._wi(f, 8, 'nUseCount', 1)
        self._wb(f, 8, 'bUseUpdate', True)
        self._wi(f, 8, 'lVersion', 1)
        self._wi(f, 8, 'lSwapVersion', 0)
        self._wi(f, 8, 'nSwapNum', 0)
        self._w(f, 8, 'szRecName', rec.rec_name)
        self._w(f, 8, 'szLanguageCd', 'ENG')
        self._wi(f, 8, 'eRecType', rec.rec_type)
        self._wi(f, 8, 'nFieldCount', rec.field_count)
        self._w(f, 8, 'szRecDescr', rec.description)

        # Write RecField rowset
        f.write('        <hRft> HANDLE\n')
        f.write(f'          <rowset name="RecField" size="{rec.field_count * 440}" count="{rec.field_count}">\n')
        for rf in rec.fields:
            self._write_rec_field(f, rf)
        f.write('          </rowset>\n')
        f.write('        </hRft>\n')

        # Remaining fields with defaults
        self._wi(f, 8, 'nLangCount', 0)
        f.write('        <lpLang>POINTER</lpLang>\n')
        self._wi(f, 8, 'nDescrLongLen', 0)
        f.write('        <hDescrLong>HANDLE</hDescrLong>\n')

        f.write('      </row>\n')
        f.write('    </rowset>\n')
        f.write('  </instance>\n')

    def _write_rec_field(self, f: TextIO, rf) -> None:
        """Write a RecField row."""
        f.write('            <row>\n')
        self._w(f, 14, 'atmFieldName', rf.field_name)
        self._wi(f, 14, 'eFieldType', rf.field_type)
        self._wi(f, 14, 'nLength', rf.length)
        self._wi(f, 14, 'nDecimalPos', rf.decimal_pos)
        self._wi(f, 14, 'eFormat', rf.format)

        # Labels
        if rf.labels:
            f.write('              <hDBFldLabel> HANDLE\n')
            f.write(f'                <rowset name="DBFldLabel" size="{len(rf.labels) * 160}" count="{len(rf.labels)}">\n')
            for lbl in rf.labels:
                f.write('                  <row>\n')
                self._w(f, 20, 'atmLabelID', lbl.label_id)
                self._w(f, 20, 'atmLongName', lbl.long_name)
                self._w(f, 20, 'atmShortName', lbl.short_name)
                self._wb(f, 20, 'bIsDefault', lbl.is_default)
                f.write('                  </row>\n')
            f.write('                </rowset>\n')
            f.write('              </hDBFldLabel>\n')
        else:
            f.write('              <hDBFldLabel>HANDLE</hDBFldLabel>\n')

        f.write('            </row>\n')

    # ---- PGM Generation ----

    def _write_pgm(self, f: TextIO, comp: ComponentDefinition) -> None:
        """Write a PGM (Component) instance."""
        f.write('  <instance class="PGM">\n')
        f.write('    <rowset name="PgmDefn" size="1040" count="1">\n')
        f.write('      <row>\n')

        self._w(f, 8, 'szLastUpdDttm', comp.last_updated or self.timestamp)
        self._w(f, 8, 'szLastUpdOprId', comp.last_updated_by or 'PS')
        self._w(f, 8, 'szObjectOwnerId', '')
        self._wi(f, 8, 'nUseCount', 1)
        self._wb(f, 8, 'bUseUpdate', True)
        self._wi(f, 8, 'lVersion', 1)
        self._wi(f, 8, 'lSwapVersion', 0)
        self._wi(f, 8, 'nSwapNum', 0)
        self._wi(f, 8, 'nPnlCount', len(comp.pages))
        self._wi(f, 8, 'nDelCount', len(comp.del_pages))
        self._wi(f, 8, 'nDescrLongLen', 0)
        self._wi(f, 8, 'wActions', comp.actions)
        self._wi(f, 8, 'ePrimaryAction', comp.primary_action)
        self._wi(f, 8, 'eDefaultAction', comp.default_action)
        self._wi(f, 8, 'eDfltSrchType', 0)
        self._wb(f, 8, 'bDeferProcMode', comp.defer_proc_mode)
        self._wb(f, 8, 'bAllowExpEntryProcMode', False)
        self._wb(f, 8, 'bWSRPCompliant', False)
        self._wb(f, 8, 'bReqSecureSSL', False)
        self._wb(f, 8, 'bInclNavigation', comp.incl_navigation)
        self._wb(f, 8, 'bForceSearch', comp.force_search)
        self._wb(f, 8, 'bAllowActModeSel', False)
        self._wi(f, 8, 'nNavFlags', comp.nav_flags)
        self._wi(f, 8, 'nBtnFlags', comp.btn_flags)
        self._wb(f, 8, 'bShowTbar', comp.show_tbar)
        self._wi(f, 8, 'eLoadLoc', 0)
        self._wi(f, 8, 'eSaveLoc', 0)
        self._wi(f, 8, 'nDisableSave', 0)
        self._wi(f, 8, 'nAddLinkMsgSet', 124)
        self._wi(f, 8, 'nAddLinkMsgNum', 62)
        self._wi(f, 8, 'nSrchLinkMsgSet', 124)
        self._wi(f, 8, 'nSrchLinkMsgNum', 63)
        self._wi(f, 8, 'nSrchTextMsgSet', 124)
        self._wi(f, 8, 'nSrchTextMsgNum', 50)
        f.write('        <hDescrLong>HANDLE</hDescrLong>\n')

        # Pages (PnlMenuItem)
        f.write('        <hPgt> HANDLE\n')
        f.write(f'          <rowset name="PnlMenuItem" size="{len(comp.pages) * 256}" count="{len(comp.pages)}">\n')
        for page in comp.pages:
            f.write('            <row>\n')
            self._wb(f, 14, 'bAuthorized', False)
            self._wb(f, 14, 'bDisplayOnly', page.display_only)
            self._wb(f, 14, 'bHidden', page.hidden)
            self._wi(f, 14, 'eStatus', 0)
            self._w(f, 14, 'szItemName', page.item_name)
            self._w(f, 14, 'szItemLabel', page.item_label)
            self._w(f, 14, 'szPnlName', page.pnl_name)
            self._w(f, 14, 'szItemTab', page.item_tab)
            self._wi(f, 14, 'nLangCount', 0)
            f.write('              <hLang>HANDLE</hLang>\n')
            f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </hPgt>\n')

        # Delete pages
        f.write('        <hDelPgt> HANDLE\n')
        del_pages = comp.del_pages or comp.pages
        f.write(f'          <rowset name="PnlDelItem" size="{len(del_pages) * 256}" count="{len(del_pages)}">\n')
        for page in del_pages:
            f.write('            <row>\n')
            self._wb(f, 14, 'bAuthorized', False)
            self._wb(f, 14, 'bDisplayOnly', page.display_only)
            self._wb(f, 14, 'bHidden', page.hidden)
            self._wi(f, 14, 'eStatus', 3)
            self._w(f, 14, 'szItemName', page.item_name)
            self._w(f, 14, 'szItemLabel', page.item_label)
            self._w(f, 14, 'szPnlName', page.pnl_name)
            self._w(f, 14, 'szItemTab', page.item_tab if hasattr(page, 'item_tab') else '')
            f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </hDelPgt>\n')

        self._wi(f, 8, 'nLangCount', 0)
        f.write('        <hLang>HANDLE</hLang>\n')
        self._w(f, 8, 'szMarket', comp.market)
        self._w(f, 8, 'szPnlGrpName', comp.pnl_grp_name)
        self._w(f, 8, 'szSearchRecName', comp.search_rec_name)
        self._w(f, 8, 'szAddSearchRecName', comp.add_search_rec_name)
        self._w(f, 8, 'szSearchPnlName', comp.search_pnl_name)
        self._w(f, 8, 'szPgmDescr', comp.description)
        self._w(f, 8, 'szLanguageCd', comp.language_cd)

        # Extended data
        f.write('        <hPgmDefnExtData> HANDLE\n')
        f.write('          <rowset name="PgmDefnExt" size="844" count="1">\n')
        f.write('            <row>\n')
        self._w(f, 14, 'szCtxSearchRecName', '')
        self._w(f, 14, 'szSESSearchCategory', '')
        self._w(f, 14, 'szSESSearchCriteria', '')
        self._wi(f, 14, 'nKeywdSrchMsgSet', 124)
        self._wi(f, 14, 'nKeywdSrchMsgNum', 433)
        self._wi(f, 14, 'nRtSrchLinkMsgSet', 124)
        self._wi(f, 14, 'nRtSrchLinkMsgNum', 63)
        self._w(f, 14, 'szPivotGridName', '')
        self._w(f, 14, 'szPivotGridView', '')
        self._wb(f, 14, 'bEnableNotify', False)
        self._wb(f, 14, 'bEnableConfigSearch', False)
        f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </hPgmDefnExtData>\n')
        self._wi(f, 8, 'nPgmDefnExtDataCount', 1)

        # Fluid mode flags
        self._wb(f, 8, 'bFluidMode', comp.fluid_mode)
        self._wb(f, 8, 'bLayoutMode', comp.layout_mode)
        self._wb(f, 8, 'bExcludeHeader', comp.exclude_header)
        self._wb(f, 8, 'bEnableMSearch', False)
        self._wb(f, 8, 'bExcludeSide', comp.exclude_side)
        self._wb(f, 8, 'bExcludeSearch', comp.exclude_search)
        self._wi(f, 8, 'eSearchType', comp.search_type)
        self._wi(f, 8, 'eComponentType', comp.component_type)
        self._wb(f, 8, 'bSmallFFOpt', comp.small_ff_opt)
        f.write('        <hPgmScriptData>HANDLE</hPgmScriptData>\n')
        self._wi(f, 8, 'nPgmScriptCount', 0)
        self._wb(f, 8, 'bCNavDisplayMode', False)
        self._wi(f, 8, 'fUse', 1)
        self._wb(f, 8, 'bUseCfgSrch', False)
        self._w(f, 8, 'szCfgSrchId', '')
        self._wb(f, 8, 'bCfgSrchConfigured', False)
        self._w(f, 8, 'szSearchType', '')
        self._w(f, 8, 'szCfgSrchSearchRecName', '')
        self._w(f, 8, 'szCfgSrchAddSearchRecName', '')

        f.write('      </row>\n')
        f.write('    </rowset>\n')
        f.write('  </instance>\n')

    # ---- PDM Generation ----

    def _write_pdm(self, f: TextIO, page: PageDefinition) -> None:
        """Write a PDM (Page) instance with all fields."""
        f.write('  <instance class="PDM">\n')
        f.write('    <rowset name="PdmDefn" size="936" count="1">\n')
        f.write('      <row>\n')

        self._w(f, 8, 'szLastUpdDttm', page.last_updated or self.timestamp)
        self._w(f, 8, 'szLastUpdOprId', page.last_updated_by or 'PS')
        self._w(f, 8, 'szObjectOwnerId', page.owner_id or '')
        self._wi(f, 8, 'nUseCount', 1)
        self._wb(f, 8, 'bUseUpdate', True)
        self._wi(f, 8, 'lVersion', 1)
        self._wi(f, 8, 'lSwapVersion', 0)
        self._wi(f, 8, 'nSwapNum', 0)
        self._w(f, 8, 'szPnlName', page.pnl_name)
        self._w(f, 8, 'szLanguageCd', page.language_cd)
        self._wi(f, 8, 'ePnlType', page.pnl_type)
        self._wi(f, 8, 'nGridHorz', page.grid_horz)
        self._wi(f, 8, 'nGridVert', page.grid_vert)
        self._wi(f, 8, 'nFieldCount', page.field_count)
        self._wi(f, 8, 'lHelpContext', page.help_context)
        self._wi(f, 8, 'rcRect.left', page.rc_rect.left)
        self._wi(f, 8, 'rcRect.top', page.rc_rect.top)
        self._wi(f, 8, 'rcRect.right', page.rc_rect.right)
        self._wi(f, 8, 'rcRect.bottom', page.rc_rect.bottom)
        self._w(f, 8, 'atmPnlStyle', page.pnl_style)
        self._w(f, 8, 'szStyleSheetName', page.stylesheet_name)
        self._wi(f, 8, 'fPnlUse', page.pnl_use)
        self._wb(f, 8, 'bDeferProcMode', page.defer_proc_mode)
        self._w(f, 8, 'szDescr', page.description)
        self._w(f, 8, 'szPopupMenu', page.popup_menu)
        self._w(f, 8, 'szLicenseCode', page.license_code)

        # Write PdmField rowset
        f.write('        <hPft> HANDLE\n')
        f.write(f'          <rowset name="PdmField" size="{page.field_count * 792}" count="{page.field_count}">\n')
        for pf in page.fields:
            self._write_pdm_field(f, pf)
        f.write('          </rowset>\n')
        f.write('        </hPft>\n')

        # Language and description
        self._wi(f, 8, 'nLangCount', 0)
        f.write('        <lpLang>POINTER</lpLang>\n')
        self._wi(f, 8, 'nDescrLongLen', 0)
        f.write('        <hDescrLong>HANDLE</hDescrLong>\n')
        f.write('        <hOrgDefn>HANDLE</hOrgDefn>\n')
        f.write('        <hExpDefn>HANDLE</hExpDefn>\n')
        self._wi(f, 8, 'nMaxPnlFldID', page.max_pnl_fld_id)

        # PnlExtData
        f.write('        <hPnlExtData> HANDLE\n')
        f.write('          <rowset name="PdmPnlExt" size="4" count="1">\n')
        f.write('            <row>\n')
        self._wi(f, 14, 'nSecPgModalHeight', page.sec_pg_modal_height)
        self._wi(f, 14, 'nSecPgModalWidth', page.sec_pg_modal_width)
        f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </hPnlExtData>\n')
        self._wi(f, 8, 'nPnlExtDataCount', 1)

        # Fluid style properties
        self._w(f, 8, 'szFFStyleSheetName', page.ff_stylesheet)
        self._w(f, 8, 'atmFFStyle', page.ff_style)
        self._w(f, 8, 'atmTabletFFStyle', page.tablet_ff_style)
        self._w(f, 8, 'atmPhoneFFStyle', page.phone_ff_style)
        self._w(f, 8, 'atmMediumFFStyle', page.medium_ff_style)
        self._w(f, 8, 'atmExLargeFFStyle', page.ex_large_ff_style)
        self._wi(f, 8, 'fPnlUseTemp', 0)

        f.write('      </row>\n')
        f.write('    </rowset>\n')
        f.write('  </instance>\n')

    def _write_pdm_field(self, f: TextIO, pf: PageField) -> None:
        """Write a single PdmField row with ALL attributes in exact order."""
        f.write('            <row>\n')
        I = 14  # indent

        self._wi(f, I, 'nPnlFldID', pf.pnl_fld_id)
        self._wi(f, I, 'eFieldType', pf.field_type)
        self._wi(f, I, 'nEditSize', pf.edit_size)
        self._wi(f, I, 'rcField.left', pf.rc_field.left)
        self._wi(f, I, 'rcField.top', pf.rc_field.top)
        self._wi(f, I, 'rcField.right', pf.rc_field.right)
        self._wi(f, I, 'rcField.bottom', pf.rc_field.bottom)
        self._wi(f, I, 'rcEditLbl.left', pf.rc_edit_lbl.left)
        self._wi(f, I, 'rcEditLbl.top', pf.rc_edit_lbl.top)
        self._wi(f, I, 'rcEditLbl.right', pf.rc_edit_lbl.right)
        self._wi(f, I, 'rcEditLbl.bottom', pf.rc_edit_lbl.bottom)
        self._wi(f, I, 'fDsplFormat', pf.dspl_format)
        self._w(f, I, 'cDsplFill', pf.dspl_fill)
        self._wi(f, I, 'eLblType', pf.lbl_type)
        self._wi(f, I, 'eLblLoc', pf.lbl_loc)
        self._wi(f, I, 'nLblPadSize', pf.lbl_pad_size)
        self._wb(f, I, 'bUseDefaultLabel', pf.use_default_label)
        self._w(f, I, 'atmLabelID', pf.label_id)
        self._w(f, I, 'atmLblText', pf.lbl_text)
        self._wi(f, I, 'fUse', pf.f_use)
        self._wi(f, I, 'fUseTmp', 0)
        self._wb(f, I, 'bDeferProcMode', pf.defer_proc_mode)
        self._wi(f, I, 'nOccursLevel', pf.occurs_level)
        self._wi(f, I, 'nOccursCount_0', pf.occurs_count_0)
        self._wi(f, I, 'nOccursCount_1', pf.occurs_count_1)
        self._wi(f, I, 'nOccursCount_2', pf.occurs_count_2)
        self._wi(f, I, 'nOccursOffset_0', pf.occurs_offset_0)
        self._wi(f, I, 'nOccursOffset_1', pf.occurs_offset_1)
        self._wi(f, I, 'nOccursOffset_2', pf.occurs_offset_2)
        self._w(f, I, 'atmPnlFieldName', pf.pnl_field_name)
        self._w(f, I, 'atmRecName', pf.rec_name)
        self._w(f, I, 'atmFieldName', pf.field_name)
        self._w(f, I, 'atmSubPnlName', pf.sub_pnl_name)
        self._w(f, I, 'szOnValue', pf.on_value)
        self._w(f, I, 'szOffValue', pf.off_value)
        self._wi(f, I, 'nAssocFieldNum', pf.assoc_field_num)
        self._wi(f, I, 'eImgFmt', pf.img_fmt)
        self._w(f, I, 'atmFieldStyle', pf.field_style)
        self._w(f, I, 'atmLabelStyle', pf.label_style)
        self._wi(f, I, 'eFieldSizeType', pf.field_size_type)
        self._wi(f, I, 'eLabelPosition', pf.label_position)
        self._w(f, I, 'atmPrcsName', pf.prcs_name)
        self._w(f, I, 'atmPrcsType', pf.prcs_type)
        self._w(f, I, 'atmFormatFamily', pf.format_family)
        self._w(f, I, 'atmDispFmtName', pf.disp_fmt_name)
        self._w(f, I, 'atmPromptField', pf.prompt_field)
        self._w(f, I, 'atmPopupMenu', pf.popup_menu)
        self._wi(f, I, 'nTreeCtrlId', pf.tree_ctrl_id)
        self._wi(f, I, 'eTreeCtrlTyp', pf.tree_ctrl_typ)
        self._wb(f, I, 'bMultiRecTree', pf.multi_rec_tree)
        self._wi(f, I, 'nNodeCount', pf.node_count)
        f.write(f'{" " * I}<hTreeNode>HANDLE</hTreeNode>\n')
        self._wi(f, I, 'nGrdColumnCount', pf.grd_column_count)
        self._wb(f, I, 'bGrdShowColHdg', pf.grd_show_col_hdg)
        self._wb(f, I, 'bGrdShowRowHdg', pf.grd_show_row_hdg)
        self._w(f, I, 'atmGrdOddRowStyle', pf.grd_odd_row_style)
        self._w(f, I, 'atmGrdEvenRowStyle', pf.grd_even_row_style)
        self._w(f, I, 'atmGrdActiveTabStyle', pf.grd_active_tab_style)
        self._w(f, I, 'atmGrdInactiveTabStyle', pf.grd_inactive_tab_style)
        self._w(f, I, 'atmGrdNavBarStyle', pf.grd_nav_bar_style)
        self._w(f, I, 'atmGrdLabelStyle', pf.grd_label_style)
        self._wi(f, I, 'nGrdLblMsgSet', pf.grd_lbl_msg_set)
        self._wi(f, I, 'nGrdLblMsgNum', pf.grd_lbl_msg_num)
        self._wi(f, I, 'nGrdLblAlign', pf.grd_lbl_align)
        self._wi(f, I, 'nGrdActTyp', pf.grd_act_typ)
        self._wb(f, I, 'bGrdAllowColSort', pf.grd_allow_col_sort)
        self._wi(f, I, 'nTabEnable', pf.tab_enable)
        self._wi(f, I, 'ePbDisplayType', pf.pb_display_type)
        self._wb(f, I, 'bOpenNewWindow', pf.open_new_window)
        self._wb(f, I, 'bURLDynamic', pf.url_dynamic)
        self._w(f, I, 'atmURLId', pf.url_id)
        self._w(f, I, 'atmGoToPortalName', pf.goto_portal)
        self._w(f, I, 'atmGoToNodeName', pf.goto_node)
        self._w(f, I, 'atmGoToMenuName', pf.goto_menu)
        self._w(f, I, 'atmGoToPnlGrpName', pf.goto_pnl_grp)
        self._w(f, I, 'atmGoToMktName', pf.goto_mkt)
        self._w(f, I, 'atmGoToPnlName', pf.goto_pnl)
        self._wi(f, I, 'eGoToPnlAction', pf.goto_pnl_action)
        self._wb(f, I, 'bSrchByPnlData', pf.srch_by_pnl_data)
        self._wi(f, I, 'eScrollAction', pf.scroll_action)
        self._wi(f, I, 'eToolAction', pf.tool_action)
        self._w(f, I, 'atmContName', pf.cont_name)
        self._w(f, I, 'atmContNameOver', pf.cont_name_over)
        self._w(f, I, 'atmContNameDisabled', pf.cont_name_disabled)
        self._w(f, I, 'atmLblImageCollapsed', pf.lbl_image_collapsed)
        self._w(f, I, 'atmLblImageExpanded', pf.lbl_image_expanded)
        self._wb(f, I, 'bAdjHiddenFields', pf.adj_hidden_fields)
        self._wb(f, I, 'bCollapseDataArea', pf.collapse_data_area)
        self._wb(f, I, 'bDefaultViewExpanded', pf.default_view_expanded)
        self._wb(f, I, 'bHideFields', pf.hide_fields)
        self._wb(f, I, 'bShowColHideRows', pf.show_col_hide_rows)
        self._wb(f, I, 'bLEBExpandField', pf.leb_expand_field)
        self._wb(f, I, 'bShowTabCntlBtn', pf.show_tab_cntl_btn)
        self._wi(f, I, 'eSelectionIndicatorType', pf.selection_indicator_type)
        self._wb(f, I, 'bSecureInvisible', pf.secure_invisible)
        self._wb(f, I, 'bEnableAsAnchor', pf.enable_as_anchor)
        self._wb(f, I, 'bURLEncodedByApp', pf.url_encoded_by_app)
        self._wi(f, I, 'nActiveXDataCount', 0)
        f.write(f'{" " * I}<hActiveXData>HANDLE</hActiveXData>\n')
        self._wi(f, I, 'nFieldSize', pf.field_size)
        self._wi(f, I, 'lHtmlAreaLen', pf.html_area_len)
        f.write(f'{" " * I}<hHtmlArea>HANDLE</hHtmlArea>\n')
        self._wi(f, I, 'lImgLen', pf.img_len)
        f.write(f'{" " * I}<hImgBuf>HANDLE</hImgBuf>\n')

        # Scroll areas
        if pf.scroll_areas:
            self._wi(f, I, 'nScrollAreaCount', len(pf.scroll_areas))
            f.write(f'{" " * I}<hScrollArea> HANDLE\n')
            f.write(f'{" " * (I + 2)}<rowset name="PdmScrollArea" size="{len(pf.scroll_areas) * 712}" count="{len(pf.scroll_areas)}">\n')
            for sa in pf.scroll_areas:
                self._write_scroll_area(f, sa, I + 4)
            f.write(f'{" " * (I + 2)}</rowset>\n')
            f.write(f'{" " * I}</hScrollArea>\n')
        else:
            self._wi(f, I, 'nScrollAreaCount', 0)
            f.write(f'{" " * I}<hScrollArea>HANDLE</hScrollArea>\n')

        self._wi(f, I, 'nAnalyticGridCount', 0)
        f.write(f'{" " * I}<hAnalyticGrid>HANDLE</hAnalyticGrid>\n')
        self._wb(f, I, 'bRelatedEditCtrl', pf.related_edit_ctrl)
        self._wi(f, I, 'nLangCount', 0)
        f.write(f'{" " * I}<lpLang>POINTER</lpLang>\n')
        f.write(f'{" " * I}<hRTEData>HANDLE</hRTEData>\n')
        self._wi(f, I, 'nRTEDataCount', 0)
        self._wb(f, I, 'bIsGridColumn', pf.is_grid_column)

        # PnlFldExt
        if pf.ext_data and pf.ext_data_count > 0:
            f.write(f'{" " * I}<hPnlFldExt> HANDLE\n')
            f.write(f'{" " * (I + 2)}<rowset name="PdmPnlFldExt" size="100" count="1">\n')
            f.write(f'{" " * (I + 4)}<row>\n')
            self._wi(f, I + 6, 'eGrpBoxType', pf.ext_data.grp_box_type)
            self._wi(f, I + 6, 'eGrpBoxHtmlType', pf.ext_data.grp_box_html_type)
            f.write(f'{" " * (I + 4)}</row>\n')
            f.write(f'{" " * (I + 2)}</rowset>\n')
            f.write(f'{" " * I}</hPnlFldExt>\n')
            self._wi(f, I, 'nPnlFldExtCount', 1)
        else:
            f.write(f'{" " * I}<hPnlFldExt>HANDLE</hPnlFldExt>\n')
            self._wi(f, I, 'nPnlFldExtCount', 0)

        self._wi(f, I, 'rcPopupRect.left', pf.popup_rect.left)
        self._wi(f, I, 'rcPopupRect.top', pf.popup_rect.top)
        self._wi(f, I, 'rcPopupRect.right', pf.popup_rect.right)
        self._wi(f, I, 'rcPopupRect.bottom', pf.popup_rect.bottom)
        f.write(f'{" " * I}<hPnlFldRAWidget>HANDLE</hPnlFldRAWidget>\n')
        self._wi(f, I, 'nPnlFldRAWidgetCount', 0)

        f.write('            </row>\n')

    def _write_scroll_area(self, f: TextIO, sa: ScrollArea, indent: int) -> None:
        """Write a PdmScrollArea row."""
        f.write(f'{" " * indent}<row>\n')
        I = indent + 2
        # Write raw data keys to preserve original structure
        for key, val in sa.raw_data.items():
            if isinstance(val, list):
                # Nested rowset
                f.write(f'{" " * I}<{key}> HANDLE\n')
                rowset_name = key.replace('lp', 'Pdm').replace('Data', '')
                f.write(f'{" " * (I + 2)}<rowset name="{rowset_name}" size="{len(val) * 208}" count="{len(val)}">\n')
                for sub_row in val:
                    f.write(f'{" " * (I + 4)}<row>\n')
                    for sk, sv in sub_row.items():
                        if not isinstance(sv, list):
                            self._w(f, I + 6, sk, str(sv))
                    f.write(f'{" " * (I + 4)}</row>\n')
                f.write(f'{" " * (I + 2)}</rowset>\n')
                f.write(f'{" " * I}</{key}>\n')
            else:
                self._w(f, I, key, str(val))
        f.write(f'{" " * indent}</row>\n')

    # ---- PCM Generation ----

    def _write_pcm(self, f: TextIO, pc: PeopleCodeProgram) -> None:
        """Write a PCM (PeopleCode) instance."""
        f.write('  <instance class="PCM">\n')
        f.write('    <rowset name="PcmProg" size="2240" count="1">\n')
        f.write('      <row>\n')

        self._w(f, 8, 'szLastUpdDttm', pc.last_updated or self.timestamp)
        self._w(f, 8, 'szLastUpdOprId', pc.last_updated_by or 'PS')
        self._wi(f, 8, 'nUseCount', 1)
        self._wb(f, 8, 'bUseUpdate', True)
        self._wi(f, 8, 'lVersion', 1)
        self._wi(f, 8, 'lSwapVersion', 0)
        self._wi(f, 8, 'nSwapNum', 0)
        self._wi(f, 8, 'eObjectID_0', pc.object_id_0)
        self._w(f, 8, 'szObjectValue_0', pc.object_value_0)
        self._wi(f, 8, 'eObjectID_1', pc.object_id_1)
        self._w(f, 8, 'szObjectValue_1', pc.object_value_1)
        self._wi(f, 8, 'eObjectID_2', pc.object_id_2)
        self._w(f, 8, 'szObjectValue_2', pc.object_value_2)
        self._wi(f, 8, 'eObjectID_3', pc.object_id_3)
        self._w(f, 8, 'szObjectValue_3', pc.object_value_3)
        self._wi(f, 8, 'eObjectID_4', pc.object_id_4)
        self._w(f, 8, 'szObjectValue_4', pc.object_value_4)
        self._wi(f, 8, 'eObjectID_5', pc.object_id_5)
        self._w(f, 8, 'szObjectValue_5', pc.object_value_5)
        self._wi(f, 8, 'eObjectID_6', pc.object_id_6)
        self._w(f, 8, 'szObjectValue_6', pc.object_value_6)
        self._wi(f, 8, 'nNameCount', pc.name_count)

        # Source
        f.write('        <lpProgSource> POINTER\n')
        f.write('          <rowset name="PcmProgSource" size="64" count="1">\n')
        f.write('            <row>\n')
        self._wi(f, 14, 'lSourceLen', pc.source_len)
        self._w(f, 14, 'lpSource', 'custom field')
        self._wi(f, 14, 'lEntryNamesLen', 0)
        self._wi(f, 14, 'nEntry', 0)
        self._w(f, 14, 'lpEntryTab', 'custom field')
        self._wi(f, 14, 'nParams', 0)
        self._w(f, 14, 'lpParams', 'custom field')
        self._wi(f, 14, 'nPCVersion', pc.pc_version)
        f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </lpProgSource>\n')
        self._wi(f, 8, 'nProgSource', 1)

        # References (PcmPnt)
        f.write('        <lpPnt> POINTER\n')
        ref_count = len(pc.references) or pc.name_count
        f.write(f'          <rowset name="PcmPnt" size="{ref_count * 534}" count="{ref_count}">\n')
        for ref in pc.references:
            f.write('            <row>\n')
            self._w(f, 14, 'szRecName', ref.rec_name)
            self._w(f, 14, 'szFieldName', ref.field_name)
            self._w(f, 14, 'szPackageRoot', ref.package_root)
            self._w(f, 14, 'szQualifyPath', ref.qualify_path)
            self._w(f, 14, 'szAppClassMethod', ref.app_class_method)
            f.write('            </row>\n')
        f.write('          </rowset>\n')
        f.write('        </lpPnt>\n')

        self._w(f, 8, 'lpProgCode', 'custom field')
        self._wi(f, 8, 'nProgCode', 0)
        self._wi(f, 8, 'eRunLocation', pc.run_location)
        self._w(f, 8, 'szLicenseCode', pc.license_code)
        f.write('        <lpHashTable>POINTER</lpHashTable>\n')
        self._wi(f, 8, 'eProgFlag', pc.prog_flag)
        self._w(f, 8, 'szExtendsClass', pc.extends_class)
        self._w(f, 8, 'szCompiledRelease', '')

        f.write('      </row>\n')
        f.write('    </rowset>\n')

        # PeopleCode text (HTML-encoded, preserved as-is)
        if pc.source_text:
            # Re-encode for XML
            encoded = (pc.source_text
                       .replace('&', '&amp;')
                       .replace('<', '&lt;')
                       .replace('>', '&gt;')
                       .replace('"', '&quot;'))
            f.write(f'    <peoplecode_text>{encoded}</peoplecode_text>\n')

        # PeopleCode blob (preserved as-is)
        if pc.blob_base64:
            f.write(f'    <peoplecode_blob>{pc.blob_base64}</peoplecode_blob>\n')

        f.write('  </instance>\n')

    # ---- INI Generation ----

    def _write_ini(self, ini_path: str, project: ProjectMetadata) -> None:
        """Generate the .ini file for the project."""
        config = configparser.ConfigParser()
        config['GENERAL'] = {
            'TOOLSREL': project.tools_release or '8.61.11',
            'PATCHBASELANG': 'ENG',
        }
        config['PROJECT'] = {
            'RELEASE': 'HRMS 9.20.000',
            'SRVPACK': '0',
            'MAINTPROJ': '0',
        }
        config['RELEASES'] = {
            'COUNT': '001',
            'Release000': 'HRMS 9.20.00.000',
            'RelDTTM000': '2013-03-06-06.36.51.974659',
        }
        with open(ini_path, 'w') as f:
            config.write(f)
