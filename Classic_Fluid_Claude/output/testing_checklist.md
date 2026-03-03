# Testing Checklist: USERMAINT

**Generated:** 2026-03-03 14:50:46
**Complexity:** Level 4 (Critical)

## Pre-Import Validation

- [ ] Verify Fluid XML file is well-formed
- [ ] Verify .ini file contains correct PeopleTools version
- [ ] Back up existing Classic component before import
- [ ] Ensure target environment is on matching PeopleTools version

## Import Steps

1. [ ] Open Application Designer
2. [ ] File > Import Project from File
3. [ ] Select the generated FL_USERMAINT project folder
4. [ ] Review import comparison results
5. [ ] Accept import
6. [ ] Build project (Build > Project)

## Page-by-Page Functional Testing

### Page: USER_GENERAL

- [ ] Page opens without errors
- [ ] All 28 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] 6 group box(es) expand/collapse correctly
- [ ] SubPage USERID renders correctly

### Page: PSOPRALIAS

- [ ] Page opens without errors
- [ ] All 17 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] Grid (PSOPRALIASFIELD): all 7 columns visible
- [ ] Grid: column sorting works
- [ ] Grid: row add/delete works
- [ ] SubPage USERID renders correctly

### Page: USER_ROLES

- [ ] Page opens without errors
- [ ] All 22 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] 2 group box(es) expand/collapse correctly
- [ ] Grid (PSROLEUSER_VW): all 5 columns visible
- [ ] Grid: column sorting works
- [ ] Grid: row add/delete works
- [ ] Grid (RUN_CNTLLDAP): all 4 columns visible
- [ ] Grid: column sorting works
- [ ] Grid: row add/delete works
- [ ] SubPage USERID renders correctly

### Page: USER_WORKFLOW

- [ ] Page opens without errors
- [ ] All 14 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] 3 group box(es) expand/collapse correctly
- [ ] SubPage USERID renders correctly

### Page: USER_AUDIT

- [ ] Page opens without errors
- [ ] All 4 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] SubPage USERID renders correctly

### Page: USER_OTHER

- [ ] Page opens without errors
- [ ] All 5 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] Grid (PSCLASSDEFN): all 2 columns visible
- [ ] Grid: column sorting works
- [ ] Grid: row add/delete works
- [ ] SubPage USERID renders correctly

### Page: USER_QUERY

- [ ] Page opens without errors
- [ ] All 26 fields render correctly
- [ ] Labels display properly (stacked/left position)
- [ ] SubPage USERID renders correctly

## PeopleCode Event Testing

### Page.USER_GENERAL.Activate
- [ ] Event fires without errors
- [ ] Verify `.Visible` behavior in Fluid mode
- [ ] Verify `.Enabled` behavior in Fluid mode
- [ ] Verify `SQLExec` behavior in Fluid mode
- [ ] Verify `%Page` behavior in Fluid mode
- [ ] Verify `SetCursorPos` behavior in Fluid mode

### Page.USER_ROLES.Activate
- [ ] Event fires without errors
- [ ] Verify `.Visible` behavior in Fluid mode
- [ ] Verify `%Component` behavior in Fluid mode
- [ ] Verify `Component.xxx` behavior in Fluid mode
- [ ] Verify `GetGrid` behavior in Fluid mode
- [ ] Verify `GetColumn` behavior in Fluid mode
- [ ] Verify `Panel.xxx` behavior in Fluid mode

### Component.USERMAINT.GBL.PostBuild
- [ ] Event fires without errors
- [ ] Verify `SQLExec` behavior in Fluid mode
- [ ] Verify `%Page` behavior in Fluid mode
- [ ] Verify `SetCursorPos` behavior in Fluid mode
- [ ] Verify `GetRowset` behavior in Fluid mode
- [ ] Verify `Hide()` behavior in Fluid mode
- [ ] Verify `Unhide()` behavior in Fluid mode

### Component.USERMAINT.GBL.SavePostChange
- [ ] Event fires without errors
- [ ] Verify `SQLExec` behavior in Fluid mode
- [ ] Verify `%Page` behavior in Fluid mode
- [ ] Verify `%Component` behavior in Fluid mode
- [ ] Verify `SetCursorPos` behavior in Fluid mode
- [ ] Verify `GetRowset` behavior in Fluid mode
- [ ] Verify `Hide()` behavior in Fluid mode
- [ ] Verify `Unhide()` behavior in Fluid mode

### Component.USERMAINT.GBL.SavePreChange
- [ ] Event fires without errors
- [ ] Verify `SQLExec` behavior in Fluid mode
- [ ] Verify `GetField` behavior in Fluid mode
- [ ] Verify `GetRecord` behavior in Fluid mode
- [ ] Verify `GetRowset` behavior in Fluid mode

### Component.USERMAINT.GBL.PSOPRDEFN.SaveEdit
- [ ] Event fires without errors
- [ ] Verify `SQLExec` behavior in Fluid mode
- [ ] Verify `SetCursorPos` behavior in Fluid mode
- [ ] Verify `Panel.xxx` behavior in Fluid mode
- [ ] Verify `GetField` behavior in Fluid mode
- [ ] Verify `GetRecord` behavior in Fluid mode
- [ ] Verify `GetRowset` behavior in Fluid mode
- [ ] Verify `DoModal` behavior in Fluid mode

### Component.USERMAINT.GBL.PSROLEUSER_VW.RowInit
- [ ] Event fires without errors
- [ ] Verify `Gray()` behavior in Fluid mode

### Component.USERMAINT.GBL.PSOPRDEFN_DVW.OPRDEFNDESC.FieldDefault
- [ ] Event fires without errors

## Responsive Design Testing

- [ ] Desktop (>= 1200px): 4-column layout renders correctly
- [ ] Tablet (768-1199px): 2-column layout renders correctly
- [ ] Phone (< 768px): Single-column stacked layout renders correctly
- [ ] Grids scroll horizontally on small screens
- [ ] All buttons/links are tap-friendly on mobile

## Search & Navigation Testing

- [ ] Search record (PSOPRDEFN_SRCH) works in Fluid search
- [ ] Add mode search works
- [ ] Component navigation between pages works
- [ ] Save/Submit/Delete actions work correctly

## Security Testing

- [ ] Permission lists grant correct access to Fluid component
- [ ] Row-level security still applies
- [ ] Search record security functions correctly

## Post-Import: PeopleCode Recompilation

- [ ] Open each PeopleCode program in Application Designer
- [ ] Verify source code displays correctly
- [ ] Recompile all PeopleCode (Edit > Compile All PeopleCode)
- [ ] Verify no compilation errors
