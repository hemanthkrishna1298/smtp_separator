import frappe
from frappe.email.doctype.email_account.email_account import EmailAccount


class CustomEmailAccount(EmailAccount):
    """Extends EmailAccount to support separate SMTP credentials.

    When 'use_separate_smtp_credentials' is checked, the SMTP login and
    password are read from the custom 'smtp_login' and 'smtp_password'
    fields instead of the standard 'login_id'/'password' fields.

    This allows a single Email Account to use Gmail IMAP (with an App
    Password) for incoming mail and SendGrid SMTP (with an API key) for
    outgoing mail.
    """

    def sendmail_config(self):
        config = super().sendmail_config()

        if self.use_separate_smtp_credentials:
            if self.smtp_login:
                config["login"] = self.smtp_login

            smtp_password = self.get_password(
                fieldname="smtp_password", raise_exception=False
            )
            if smtp_password:
                config["password"] = smtp_password

        return config
