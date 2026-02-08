Project: threat-intel Component: Cloud Task: Implement the following bug fixes, synchronization logic, and critical business rules.

1. IOC List Module
Fix Filters:

The "Filter by" combo box is non-functional. Fix the selection logic.

The "Min Reputation" filter is ignored. Fix the backend query.

Fix Exports: Ensure CSV/Excel export generates and downloads correctly.

Fix Pagination: Enable navigation to subsequent pages (page numbers are currently unresponsive).

Feature: Add a Delete button to the rightmost column of the Admin/IOC List.

2. Custom List Module (Full Specification)
Core Logic: Smart List Creation (Subset of IOCs)

Source Data: Custom lists must be created by filtering the Main IOC List (Global Intelligence), not from existing Black/White lists.

Workflow:

User clicks "Create New Custom List".

System opens a modal showing attributes/filters available in the IOC List (e.g., Country, Attack Type, Confidence Score).

User applies specific filters.

System generates a dynamic subset list containing only IOCs that match these filters.

User names this list.

Blocking Mechanism:

Add a Checkbox next to each created custom list.

Logic: If checked, the system must BLOCK traffic matching the IOCs in this specific subset list.

UI Layout:

Keep "Blacklist" and "Whitelist" as fixed buttons.

Use a ComboBox/Dropdown to navigate between the created Custom Lists.

Import:

Implement IP Import with strict Net Format/CIDR validation.

Allow selecting the target list during import.

3. False Positives & Dashboard Sync
Issue: Dashboard counter does not decrement when items are deleted from the Queue.

Task: Fix the state synchronization between the Request Queue and the Dashboard counter to reflect real-time changes immediately.

4. Intelligence Ingestion Logic (CRITICAL BUSINESS RULES)
Rule A: Source Country Exclusion (The "Turkey" Rule)

Logic: When parsing logs, if Source Country == 'Turkey', do NOT add the Source IP to the Global Block List.

Action: Route these IPs to a "Quarantine" area for manual or Reputation Engine review.

Reason: Prevent auto-blocking of internal production apps/updates.

Rule B: High Volume Anomaly Detection

Logic: If a specific source sends intelligence logs at a volume significantly above average, do NOT save directly to Global.

Action: Route data to "Quarantine".

Reason: Prevent database poisoning and flooding.