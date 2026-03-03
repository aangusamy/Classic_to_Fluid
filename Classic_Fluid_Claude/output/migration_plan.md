# Migration Plan: USERMAINT

**Generated:** 2026-03-03 14:50:46
**Complexity:** Level 4 (Critical) - Score: 197.0

## Executive Summary

Component **USERMAINT** (User Profile Maintenance) contains 7 pages, 116 fields, and 8 PeopleCode programs.

- **Search Record:** PSOPRDEFN_SRCH
- **Market:** GBL
- **Current Mode:** Classic
- **Max Scroll Level:** 2
- **Records Used:** 19

## Layout Transformation Strategy

### Page-by-Page Plan

#### USER_GENERAL
- **Type:** Standard
- **Fields:** 28
- **Classic Dimensions:** 776x423
- **Fluid Target:** 1200x846 (responsive)
- **Group Boxes (6):** Convert to Fluid collapsible sections
  - "Password Expired?"
  - "Change Password?"
  - "Enable Expert Entry"
  - "Allow Switch User"
  - "Allow Lock"
  - "Is Locked"
- **SubPages (1):** Must also be converted
  - USERID

#### PSOPRALIAS
- **Type:** Standard
- **Fields:** 17
- **Classic Dimensions:** 760x330
- **Fluid Target:** 1200x660 (responsive)
- **Grids (1):** Convert to Fluid responsive grids
  - Record: PSOPRALIASFIELD, 7 columns
- **SubPages (1):** Must also be converted
  - USERID
- **Secondary Pages (1):** Convert to Fluid modals/overlays
- **Tabs (2):** Convert to Fluid accordion sections

#### USER_ROLES
- **Type:** Standard
- **Fields:** 22
- **Classic Dimensions:** 760x330
- **Fluid Target:** 1200x660 (responsive)
- **Group Boxes (2):** Convert to Fluid collapsible sections
  - "Publish"
  - "Dynamic"
- **Grids (2):** Convert to Fluid responsive grids
  - Record: PSROLEUSER_VW, 5 columns
  - Record: RUN_CNTLLDAP, 4 columns
- **SubPages (1):** Must also be converted
  - USERID
- **Secondary Pages (6):** Convert to Fluid modals/overlays

#### USER_WORKFLOW
- **Type:** Standard
- **Fields:** 14
- **Classic Dimensions:** 760x330
- **Fluid Target:** 1200x660 (responsive)
- **Group Boxes (3):** Convert to Fluid collapsible sections
  - "Worklist User"
  - "Email User"
  - "Re-assign"
- **SubPages (1):** Must also be converted
  - USERID

#### USER_AUDIT
- **Type:** Standard
- **Fields:** 4
- **Classic Dimensions:** 760x330
- **Fluid Target:** 1200x660 (responsive)
- **SubPages (1):** Must also be converted
  - USERID

#### USER_OTHER
- **Type:** Standard
- **Fields:** 5
- **Classic Dimensions:** 570x330
- **Fluid Target:** 1200x660 (responsive)
- **Grids (1):** Convert to Fluid responsive grids
  - Record: PSCLASSDEFN, 2 columns
- **SubPages (1):** Must also be converted
  - USERID
- **Secondary Pages (1):** Convert to Fluid modals/overlays

#### USER_QUERY
- **Type:** Standard
- **Fields:** 26
- **Classic Dimensions:** 1206x517
- **Fluid Target:** 1200x1034 (responsive)
- **SubPages (1):** Must also be converted
  - USERID

## Risk Areas

- **Field Count:** 116 fields across all pages (score: 58.0)
- **Scroll Depth:** Max scroll level: 2 (score: 10.0)
- **Grid Count:** 4 grid controls (score: 12.0)
- **SubPage Count:** 7 subpage references (score: 14.0)
- **PeopleCode UI References:** 36 UI-specific PeopleCode patterns (score: 72.0)
- **Classic-Only Constructs:** 5 deprecated/Classic-only functions (score: 25.0)
- **Dynamic Views:** 1 dynamic view records (score: 4.0)
- **Page Count (>5):** 7 pages (2 above threshold) (score: 2.0)

## PeopleCode Review Requirements

### Page.USER_GENERAL.Activate
- **Risk:** MEDIUM (Score: 12)
- **Lines:** 25
- `.Visible` (LOW): Field visibility toggle x2
  - *Suggestion:* Compatible with Fluid - no change needed
- `.Enabled` (LOW): Field enable/disable x5
  - *Suggestion:* Compatible with Fluid - no change needed
- `SQLExec` (LOW): Direct SQL execution x1
  - *Suggestion:* No Fluid impact - review for performance only
- `%Page` (LOW): Page system variable x1
  - *Suggestion:* Compatible with Fluid
- `SetCursorPos` (MEDIUM): Cursor positioning API x1
  - *Suggestion:* Review for Fluid - may behave differently on mobile

### Page.USER_ROLES.Activate
- **Risk:** MEDIUM (Score: 12)
- **Lines:** 13
- `.Visible` (LOW): Field visibility toggle x1
  - *Suggestion:* Compatible with Fluid - no change needed
- `%Component` (LOW): Component system variable x1
  - *Suggestion:* Compatible with Fluid
- `Component.xxx` (LOW): Component reference x1
  - *Suggestion:* Generally compatible with Fluid
- `GetGrid` (MEDIUM): Grid API access x1
  - *Suggestion:* Verify Fluid grid compatibility - check responsive behavior
- `GetColumn` (MEDIUM): Grid column access x1
  - *Suggestion:* Verify in Fluid grid context
- `Panel.xxx` (MEDIUM): Classic Panel reference x1
  - *Suggestion:* Review for Fluid page naming

### Component.USERMAINT.GBL.PostBuild
- **Risk:** HIGH (Score: 53)
- **Lines:** 39
- `SQLExec` (LOW): Direct SQL execution x1
  - *Suggestion:* No Fluid impact - review for performance only
- `%Page` (LOW): Page system variable x1
  - *Suggestion:* Compatible with Fluid
- `SetCursorPos` (MEDIUM): Cursor positioning API x1
  - *Suggestion:* Review for Fluid - may behave differently on mobile
- `GetRowset` (MEDIUM): Rowset access x1
  - *Suggestion:* Compatible but review scroll context
- `Hide()` (HIGH): Deprecated Hide() function x6
  - *Suggestion:* Replace with RECORD.FIELD.Visible = False
- `Unhide()` (HIGH): Deprecated Unhide() function x3
  - *Suggestion:* Replace with RECORD.FIELD.Visible = True

### Component.USERMAINT.GBL.SavePostChange
- **Risk:** HIGH (Score: 48)
- **Lines:** 130
- `SQLExec` (LOW): Direct SQL execution x7
  - *Suggestion:* No Fluid impact - review for performance only
- `%Page` (LOW): Page system variable x1
  - *Suggestion:* Compatible with Fluid
- `%Component` (LOW): Component system variable x2
  - *Suggestion:* Compatible with Fluid
- `SetCursorPos` (MEDIUM): Cursor positioning API x1
  - *Suggestion:* Review for Fluid - may behave differently on mobile
- `GetRowset` (MEDIUM): Rowset access x5
  - *Suggestion:* Compatible but review scroll context
- `Hide()` (HIGH): Deprecated Hide() function x3
  - *Suggestion:* Replace with RECORD.FIELD.Visible = False
- `Unhide()` (HIGH): Deprecated Unhide() function x1
  - *Suggestion:* Replace with RECORD.FIELD.Visible = True

### Component.USERMAINT.GBL.SavePreChange
- **Risk:** HIGH (Score: 17)
- **Lines:** 187
- `SQLExec` (LOW): Direct SQL execution x2
  - *Suggestion:* No Fluid impact - review for performance only
- `GetField` (MEDIUM): Field object access x1
  - *Suggestion:* Review field references for Fluid page structure
- `GetRecord` (MEDIUM): Record object access x1
  - *Suggestion:* Generally compatible - review context
- `GetRowset` (MEDIUM): Rowset access x3
  - *Suggestion:* Compatible but review scroll context

### Component.USERMAINT.GBL.PSOPRDEFN.SaveEdit
- **Risk:** HIGH (Score: 69)
- **Lines:** 202
- `SQLExec` (LOW): Direct SQL execution x3
  - *Suggestion:* No Fluid impact - review for performance only
- `SetCursorPos` (MEDIUM): Cursor positioning API x1
  - *Suggestion:* Review for Fluid - may behave differently on mobile
- `Panel.xxx` (MEDIUM): Classic Panel reference x3
  - *Suggestion:* Review for Fluid page naming
- `GetField` (MEDIUM): Field object access x6
  - *Suggestion:* Review field references for Fluid page structure
- `GetRecord` (MEDIUM): Record object access x5
  - *Suggestion:* Generally compatible - review context
- `GetRowset` (MEDIUM): Rowset access x6
  - *Suggestion:* Compatible but review scroll context
- `DoModal` (MEDIUM): Modal dialog x1
  - *Suggestion:* Review for Fluid modal/overlay behavior

### Component.USERMAINT.GBL.PSROLEUSER_VW.RowInit
- **Risk:** LOW (Score: 5)
- **Lines:** 6
- `Gray()` (HIGH): Deprecated Gray() function x1
  - *Suggestion:* Replace with RECORD.FIELD.Enabled = False

## Required Manual Review Areas

- [ ] PeopleCode: Page.USER_GENERAL.Activate (Risk: MEDIUM, Score: 12)
- [ ] PeopleCode: Page.USER_ROLES.Activate (Risk: MEDIUM, Score: 12)
- [ ] PeopleCode: Component.USERMAINT.GBL.PostBuild (Risk: HIGH, Score: 53)
- [ ] PeopleCode: Component.USERMAINT.GBL.SavePostChange (Risk: HIGH, Score: 48)
- [ ] PeopleCode: Component.USERMAINT.GBL.SavePreChange (Risk: HIGH, Score: 17)
- [ ] PeopleCode: Component.USERMAINT.GBL.PSOPRDEFN.SaveEdit (Risk: HIGH, Score: 69)
- [ ] Grid on page PSOPRALIAS: record=PSOPRALIASFIELD, 7 columns
- [ ] Grid on page USER_ROLES: record=PSROLEUSER_VW, 5 columns
- [ ] Grid on page USER_ROLES: record=RUN_CNTLLDAP, 4 columns
- [ ] Grid on page USER_OTHER: record=PSCLASSDEFN, 2 columns

## Recommendations

- CRITICAL: 5 deprecated PeopleCode functions (Gray/Hide/ScrollSelect etc.) must be refactored before Fluid conversion.
- Scroll depth of 2 requires careful Fluid scroll container nesting. Consider flattening deep scroll hierarchies.
- 4 grids detected. Test responsive grid behavior on mobile/tablet form factors.
- 7 subpage(s) referenced. Verify all subpages are also converted to Fluid.
- 1 dynamic view record(s) found. Dynamic views may behave differently with Fluid data fetching.
- Heavy PeopleCode UI manipulation detected. Consider a phased migration approach.
- HIGH RISK: Consider redesigning this component rather than direct conversion. The complexity level suggests significant manual effort will be required.
