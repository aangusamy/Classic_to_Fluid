"""PeopleCode program data models."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class PeopleCodeReference:
    """From PcmPnt row - references used in PeopleCode."""
    rec_name: str = ""
    field_name: str = ""
    package_root: str = ""
    qualify_path: str = ""
    app_class_method: str = ""


@dataclass
class PeopleCodeProgram:
    """From PCM -> PcmProg row + peoplecode_text element."""
    # Attachment point identification
    object_id_0: int = 0
    object_value_0: str = ""
    object_id_1: int = 0
    object_value_1: str = ""
    object_id_2: int = 0
    object_value_2: str = ""
    object_id_3: int = 0
    object_value_3: str = ""
    object_id_4: int = 0
    object_value_4: str = ""
    object_id_5: int = 0
    object_value_5: str = ""
    object_id_6: int = 0
    object_value_6: str = ""
    # Source
    source_text: str = ""
    source_len: int = 0
    pc_version: int = 133
    blob_base64: str = ""
    # References
    references: List[PeopleCodeReference] = field(default_factory=list)
    name_count: int = 0
    # Metadata
    last_updated: str = ""
    last_updated_by: str = ""
    run_location: int = 0
    license_code: str = ""
    prog_flag: int = 0
    extends_class: str = ""
    # Raw XML for roundtrip
    raw_data: Dict[str, Any] = field(default_factory=dict)
    raw_xml: str = ""

    @property
    def event_name(self) -> str:
        """Derive the event name from the object hierarchy."""
        if self.object_id_0 == 9:  # Page
            return self.object_value_1
        if self.object_id_0 == 10:  # Component
            if self.object_id_2 == 12:  # Direct event
                return self.object_value_2
            if self.object_id_3 == 12:  # Record.Event
                return self.object_value_3
            if self.object_id_4 == 12:  # Record.Field.Event
                return self.object_value_4
        return "Unknown"

    @property
    def attachment_key(self) -> str:
        """Human-readable attachment point."""
        if self.object_id_0 == 9:  # Page
            return f"Page.{self.object_value_0}.{self.object_value_1}"
        if self.object_id_0 == 10:  # Component
            parts = [f"Component.{self.object_value_0}"]
            if self.object_id_1 == 39:  # Market
                parts.append(self.object_value_1)
            if self.object_id_2 == 12:  # Event
                parts.append(self.object_value_2)
            elif self.object_id_2 == 1:  # Record
                parts.append(self.object_value_2)
                if self.object_id_3 == 12:  # Event
                    parts.append(self.object_value_3)
                elif self.object_id_3 == 2:  # Field
                    parts.append(self.object_value_3)
                    if self.object_id_4 == 12:  # Event
                        parts.append(self.object_value_4)
            return ".".join(parts)
        if self.object_id_0 == 1:  # Record
            parts = [f"Record.{self.object_value_0}"]
            if self.object_id_1 == 2:  # Field
                parts.append(self.object_value_1)
            if self.object_id_2 == 12:  # Event
                parts.append(self.object_value_2)
            return ".".join(parts)
        return f"Unknown.{self.object_value_0}"

    @property
    def is_page_peoplecode(self) -> bool:
        return self.object_id_0 == 9

    @property
    def is_component_peoplecode(self) -> bool:
        return self.object_id_0 == 10

    @property
    def page_name(self) -> str:
        """Get page name if this is page PeopleCode."""
        if self.object_id_0 == 9:
            return self.object_value_0
        return ""

    @property
    def component_name(self) -> str:
        """Get component name if this is component PeopleCode."""
        if self.object_id_0 == 10:
            return self.object_value_0
        return ""
