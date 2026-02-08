Project: threat-intel Component: On-prem Task: Implement the following updates, bug fixes, and feature enhancements for the On-prem component.

1. Dashboard Module
    1.1 Fix: The "Daily/Monthly" toggle for Log Volume is currently non-functional. Fix the logic.

    1.2 UI Change: Convert the Log Volume visualization to a Bar Chart (replace current line/area chart).

    1.3 Data Integrity: Investigate Log Volume data aggregation; values appear inconsistent.

    1.4 Feature Restoration: Restore the "Published EDLs" widget from the initial design.

    1.5 Enhancement:

        Display file paths as clickable links (opening the raw .txt file).

        Fetch and display the entry count next to each list in the widget.

2. Threat Log Module
    2.1 Data Retention: Implement a retention setting in "Settings" (Options: 1 Month, 3 Months, 6 Months) to manage disk usage automatically.

    2.2 Logic Update: Display both Local and Global logs (Global visibility is required for identifying/marking False Positives).

    2.3 UI Filtering: Add filter buttons on the table: Local | GIP (Global IP) | GDomain.

3. Custom List Management (Smart Lists)
    3.1 New Feature: Attribute-Based List Creation:

        Implement a "Create New List" workflow based on Filtering, not just empty lists.

        Logic: Present all available attributes as filters. Unselected attributes act as wildcards ("All"). The new list is defined by the data matching these specific filters.

        Allow users to name this custom configuration.

    3.2 Blocking Mechanism:

        Add a Checkbox next to each custom list.

        Logic: If checked, the system must BLOCK traffic matching that list's filter criteria.

    3.3 UI Layout:

        Keep "Blacklist" and "Whitelist" fixed.

        Use a ComboBox/Dropdown for custom lists. Selecting a list displays it in the active view (e.g., 3rd slot).

    3.4 Search: Search must query across all lists and indicate the source list in results.

    3.5 Import & Validation:

        Fix the broken IP Import logic.

        Enforce strict Net Format validation.

        Require target list selection via UI dropdown during import.

4. Settings Module
    4.1 Cleanup: Remove "EDL Publishing" section (functionality moved to Custom List).

    4.2 Cleanup: Remove "Trigger Sync" feature entirely.