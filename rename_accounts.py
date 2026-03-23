"""
Optional: Rename email accounts to remove '- GMail' suffix after migration.

Run after migrate_email_accounts.py:
    docker compose exec backend bench --site erp.acplgroupindia.com execute smtp_separator.rename_accounts.run
"""

import frappe


def run():
    accounts = frappe.get_all(
        "Email Account",
        filters={"name": ["like", "% - GMail"]},
        fields=["name"],
    )

    print(f"Renaming {len(accounts)} accounts...")
    for account in accounts:
        old_name = account.name
        new_name = old_name.replace(" - GMail", "")

        # Check if the new name already exists
        if frappe.db.exists("Email Account", new_name):
            print(f"  SKIP: {old_name} -> {new_name} (already exists)")
            continue

        frappe.rename_doc("Email Account", old_name, new_name, force=True)
        print(f"  Renamed: {old_name} -> {new_name}")

    # Also handle special cases
    special_renames = {
        "Prasad Bhat - Incoming": "Prasad Bhat",
    }
    for old_name, new_name in special_renames.items():
        if frappe.db.exists("Email Account", old_name):
            if not frappe.db.exists("Email Account", new_name):
                frappe.rename_doc("Email Account", old_name, new_name, force=True)
                print(f"  Renamed: {old_name} -> {new_name}")

    frappe.db.commit()
    print("Done.")
