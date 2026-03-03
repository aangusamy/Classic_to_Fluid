"""Enum definitions for PeopleSoft object types.

All values verified against actual TEST_FLUID.XML export from PeopleTools 8.61.11.
"""
from enum import IntEnum


class PdmFieldType(IntEnum):
    """Page field UI control types from <eFieldType> in PDM PdmField rows."""
    EDIT_BOX = 0
    DROP_DOWN = 1
    CHECK_BOX = 2
    STATIC_TEXT = 4
    RADIO_BUTTON = 5
    IMAGE = 6
    GROUP_BOX = 7
    SCROLL_BAR = 11        # SubPage reference when atmSubPnlName is set
    SECONDARY_PAGE = 12    # Push to secondary page
    PUSH_BUTTON = 13
    HYPERLINK = 15
    IMAGE_BUTTON = 16
    LONG_EDIT_BOX = 18
    GRID = 19              # Grid control with nGrdColumnCount
    HTML_AREA = 21
    SUB_PAGE = 22
    TAB_SEPARATOR = 27


class RecordType(IntEnum):
    """Record types from <eRecType> in RDM RecDefn."""
    SQL_TABLE = 0
    SQL_VIEW = 1
    DERIVED_WORK = 2
    SUB_RECORD = 3
    DYNAMIC_VIEW = 5
    QUERY_VIEW = 6
    TEMP_TABLE = 7


class RecFieldType(IntEnum):
    """Record field data types from <eFieldType> in RDM RecField."""
    CHARACTER = 0
    LONG_CHARACTER = 1
    NUMBER = 2
    SIGNED_NUMBER = 3
    DATE = 4
    TIME = 5
    DATETIME = 6
    IMAGE = 8
    IMAGE_REF = 9


class PageType(IntEnum):
    """Page types from <ePnlType> in PDM PdmDefn."""
    STANDARD = 0
    SUB_PAGE = 1
    SECONDARY_PAGE = 2
    POPUP = 3


class LabelType(IntEnum):
    """Label types from <eLblType> in PdmField."""
    TEXT = 0
    NONE = 1
    RECORD_FIELD = 2
    STATIC = 3
    MESSAGE_CATALOG = 7


class LabelLocation(IntEnum):
    """Label location from <eLblLoc> in PdmField."""
    NONE = 0
    LEFT = 1
    ABOVE = 2
    RIGHT = 3
    BELOW = 4


class LabelPosition(IntEnum):
    """Fluid label position from <eLabelPosition> in PdmField."""
    DEFAULT = 0
    LEFT = 1
    ABOVE = 2
    NONE = 3


class FieldSizeType(IntEnum):
    """Field size type from <eFieldSizeType>."""
    DEFAULT = 0
    FIXED = 1
    CUSTOM = 2


class PbDisplayType(IntEnum):
    """Push button display type from <ePbDisplayType>."""
    COMMAND = 0
    HYPERLINK = 1
    IMAGE = 2


class PeopleCodeObjectType(IntEnum):
    """eObjectID values that identify PeopleCode attachment points."""
    RECORD = 1
    FIELD = 2
    PAGE = 9
    COMPONENT = 10
    EVENT = 12
    MARKET = 39


class RiskLevel(IntEnum):
    """Migration risk/complexity levels."""
    SIMPLE = 1
    MODERATE = 2
    COMPLEX = 3
    CRITICAL = 4
