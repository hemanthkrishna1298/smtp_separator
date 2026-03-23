"""
Migration script to consolidate Email Accounts.

Deletes the 33 Sendgrid-only accounts and updates the 33 Gmail accounts
to also handle outgoing via SendGrid using the separate SMTP credentials
feature from the smtp_separator app.

Run this inside the Docker container via bench console:
    docker compose exec backend bench --site erp.acplgroupindia.com console

Then paste this script, OR run it as:
    docker compose exec backend bench --site erp.acplgroupindia.com execute smtp_separator.migrate_email_accounts.run

IMPORTANT: Before running, set your SendGrid API key below.
"""

import frappe


# ──────────────────────────────────────────────
# CONFIGURATION - SET THESE BEFORE RUNNING
# ──────────────────────────────────────────────
SENDGRID_API_KEY = ""  # <-- Paste your SendGrid API key here (e.g. "SG.xxxx...")
SMTP_SERVER = "smtp.sendgrid.net"
SMTP_PORT = 587
USE_TLS = 1
# ──────────────────────────────────────────────


def run():
    if not SENDGRID_API_KEY:
        print("ERROR: Set SENDGRID_API_KEY before running this script!")
        return

    # Step 1: Find all Sendgrid-only (outgoing-only) accounts to delete
    sendgrid_accounts = frappe.get_all(
        "Email Account",
        filters={"enable_outgoing": 1, "enable_incoming": 0, "smtp_server": "smtp.sendgrid.net"},
        pluck="name",
    )

    print(f"\n=== Step 1: Deleting {len(sendgrid_accounts)} Sendgrid-only accounts ===")
    for name in sendgrid_accounts:
        print(f"  Deleting: {name}")
        frappe.delete_doc("Email Account", name, force=True)
    frappe.db.commit()
    print("  Done.\n")

    # Step 2: Update remaining Gmail/incoming accounts to add outgoing via SendGrid
    gmail_accounts = frappe.get_all(
        "Email Account",
        filters={"enable_incoming": 1},
        fields=["name", "email_id", "smtp_server"],
    )

    print(f"=== Step 2: Updating {len(gmail_accounts)} incoming accounts with SendGrid outgoing ===")
    for account in gmail_accounts:
        doc = frappe.get_doc("Email Account", account.name)

        # Set SMTP server details
        doc.smtp_server = SMTP_SERVER
        doc.smtp_port = SMTP_PORT
        doc.use_tls = USE_TLS
        doc.use_ssl_for_outgoing = 0

        # Enable outgoing
        doc.enable_outgoing = 1

        # Enable separate SMTP credentials (our custom fields)
        doc.use_separate_smtp_credentials = 1
        doc.smtp_login = "apikey"
        doc.smtp_password = SENDGRID_API_KEY

        # Clear the "awaiting_password" flag if IMAP password is already set
        # (users will still need to set their Gmail App Passwords individually)

        doc.flags.ignore_permissions = True
        doc.flags.ignore_mandatory = True
        doc.save()

        print(f"  Updated: {account.name} ({account.email_id})")

    frappe.db.commit()
    print(f"\n=== Migration complete! ===")
    print(f"  Deleted: {len(sendgrid_accounts)} Sendgrid-only accounts")
    print(f"  Updated: {len(gmail_accounts)} accounts with SendGrid outgoing")
    print(f"\n  NEXT STEPS:")
    print(f"  1. Each user needs to set their Gmail App Password via the Email Account form")
    print(f"     (the main 'Password' field - used for IMAP incoming)")
    print(f"  2. To generate a Gmail App Password:")
    print(f"     - Go to https://myaccount.google.com/apppasswords")
    print(f"     - Sign in with the user's Google account")
    print(f"     - Create a new App Password for 'Mail'")
    print(f"     - Copy the 16-character password into the Email Account's Password field")
