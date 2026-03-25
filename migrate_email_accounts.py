"""
Migration script: Add SendGrid outgoing to existing Gmail Email Accounts.

The 33 Sendgrid-only accounts have already been deleted via the UI.
This script updates the remaining 33 Gmail (incoming-only) accounts to
also handle outgoing via SendGrid using the separate SMTP credentials
feature from the smtp_separator app.

Run via:
    docker compose -f frappe-compose.yml exec backend \
      bench --site erp.acplgroupindia.com execute smtp_separator.migrate_email_accounts.run

IMPORTANT: Before running, set your SendGrid API key below.
"""

import frappe


# ──────────────────────────────────────────────
# CONFIGURATION - SET THESE BEFORE RUNNING
# ──────────────────────────────────────────────
SENDGRID_API_KEY = ""  # <-- Paste your SendGrid API key here (e.g. "SG.xxxx...")
SMTP_SERVER = "smtp.sendgrid.net"
SMTP_PORT = 2525
USE_TLS = 1
# ──────────────────────────────────────────────


def run():
    if not SENDGRID_API_KEY:
        print("ERROR: Set SENDGRID_API_KEY before running this script!")
        return

    # Find all incoming-only accounts to update
    gmail_accounts = frappe.get_all(
        "Email Account",
        filters={"enable_incoming": 1},
        fields=["name", "email_id"],
    )

    print(f"\n=== Updating {len(gmail_accounts)} accounts with SendGrid outgoing ===")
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

        doc.flags.ignore_permissions = True
        doc.flags.ignore_mandatory = True
        doc.save()

        print(f"  Updated: {account.name} ({account.email_id})")

    frappe.db.commit()
    print(f"\n=== Migration complete! ===")
    print(f"  Updated: {len(gmail_accounts)} accounts with SendGrid outgoing")
    print(f"\n  NEXT STEPS:")
    print(f"  1. Each user needs to set their Gmail App Password via the Email Account form")
    print(f"     (the main 'Password' field - used for IMAP incoming)")
    print(f"  2. To generate a Gmail App Password:")
    print(f"     - Go to https://myaccount.google.com/apppasswords")
    print(f"     - Sign in with the user's Google account")
    print(f"     - Create a new App Password for 'Mail'")
    print(f"     - Copy the 16-character password into the Email Account's Password field")
