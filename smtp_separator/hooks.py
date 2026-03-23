app_name = "smtp_separator"
app_title = "SMTP Separator"
app_publisher = "ACPL Group"
app_description = "Separate SMTP credentials from IMAP credentials on Email Account"
app_email = "info@acplgroupindia.co.in"
app_license = "MIT"

# Override the Email Account class to use separate SMTP credentials
override_doctype_class = {
    "Email Account": "smtp_separator.overrides.email_account.CustomEmailAccount"
}

# Custom fields added to Email Account for separate SMTP authentication
custom_fields = {
    "Email Account": [
        {
            "fieldname": "smtp_credentials_section",
            "label": "Separate SMTP Credentials",
            "fieldtype": "Section Break",
            "insert_after": "no_smtp_authentication",
            "depends_on": "eval:doc.enable_outgoing",
            "collapsible": 1,
            "description": "Use different login/password for SMTP (outgoing) vs IMAP (incoming). Useful when using Gmail for incoming and SendGrid/other relay for outgoing.",
        },
        {
            "fieldname": "use_separate_smtp_credentials",
            "label": "Use Separate SMTP Credentials",
            "fieldtype": "Check",
            "insert_after": "smtp_credentials_section",
            "default": "0",
        },
        {
            "fieldname": "smtp_login",
            "label": "SMTP Login",
            "fieldtype": "Data",
            "insert_after": "use_separate_smtp_credentials",
            "depends_on": "eval:doc.use_separate_smtp_credentials",
            "description": "Login for SMTP server (e.g. 'apikey' for SendGrid)",
        },
        {
            "fieldname": "smtp_password",
            "label": "SMTP Password",
            "fieldtype": "Password",
            "insert_after": "smtp_login",
            "depends_on": "eval:doc.use_separate_smtp_credentials",
            "description": "Password/API key for SMTP server",
        },
    ]
}
