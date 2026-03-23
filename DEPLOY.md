# SMTP Separator - Deployment Guide

This guide is specific to the ACPL Group ERPNext deployment at
erp.acplgroupindia.com, which uses `frappe-compose.yml` with the
easy-install script on a DigitalOcean droplet.

## Overview

The `smtp_separator` app adds 3 custom fields to the Email Account doctype:
- **Use Separate SMTP Credentials** (checkbox)
- **SMTP Login** (e.g., "apikey" for SendGrid)
- **SMTP Password** (e.g., your SendGrid API key)

This allows a single Email Account to use Gmail IMAP for incoming and
SendGrid SMTP for outgoing, each with their own credentials.

---

## Step 1: SSH into Your DigitalOcean Droplet

```bash
ssh root@<your-droplet-ip>
cd <directory-containing-frappe-compose.yml>
```

---

## Step 2: Clone the frappe_docker repo (for the Containerfile)

You need the `images/layered/Containerfile` from the frappe_docker repo
to build a custom image:

```bash
git clone --depth 1 https://github.com/frappe/frappe_docker.git /tmp/frappe_docker
```

---

## Step 3: Create `apps.json`

```bash
cat > /tmp/frappe_docker/apps.json <<'EOF'
[
  {
    "url": "https://github.com/frappe/erpnext",
    "branch": "version-15"
  },
  {
    "url": "https://github.com/hemanthkrishna1298/smtp_separator",
    "branch": "master"
  }
]
EOF
```

---

## Step 4: Build the Custom Docker Image

```bash
cd /tmp/frappe_docker

export APPS_JSON_BASE64=$(base64 -w 0 apps.json)

docker build \
  --build-arg=FRAPPE_BRANCH=version-15 \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=APPS_JSON_BASE64=$APPS_JSON_BASE64 \
  --tag=custom-erpnext:v15-smtp \
  --file=images/layered/Containerfile .
```

This takes a few minutes. It builds on top of the official `frappe/build`
and `frappe/base` v15 images, adding ERPNext + smtp_separator.

---

## Step 5: Update `frappe-compose.yml` to Use the Custom Image

Go back to your compose directory and replace ALL occurrences of
`frappe/erpnext:v15.90.1` with `custom-erpnext:v15-smtp`:

```bash
cd <directory-containing-frappe-compose.yml>

# Replace the image in all services (backend, configurator, frontend,
# queue-long, queue-short, scheduler, websocket) and the x- anchors
sed -i 's|frappe/erpnext:v15.90.1|custom-erpnext:v15-smtp|g' frappe-compose.yml
```

Verify the replacement worked:

```bash
grep "image:" frappe-compose.yml
```

Every service should now show `custom-erpnext:v15-smtp`.

---

## Step 6: Restart Services

```bash
docker compose -f frappe-compose.yml down
docker compose -f frappe-compose.yml up -d
```

Wait for all services to come up:

```bash
docker compose -f frappe-compose.yml ps
```

The configurator should complete, and backend/frontend/workers should
all show as "running".

---

## Step 7: Install the App on Your Site

```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com install-app smtp_separator

docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com migrate
```

---

## Step 8: Run the Migration Script

The migration script deletes the 33 Sendgrid-only accounts and updates
the 33 Gmail accounts to also send outgoing via SendGrid.

First, set your SendGrid API key in the script and copy it in:

```bash
# Clone the smtp_separator repo to get the migration script
git clone https://github.com/hemanthkrishna1298/smtp_separator.git /tmp/smtp_separator

# Edit the SENDGRID_API_KEY in the migration script
nano /tmp/smtp_separator/migrate_email_accounts.py
# Change: SENDGRID_API_KEY = ""
# To:     SENDGRID_API_KEY = "SG.your-actual-api-key-here"

# Copy into the container
docker cp /tmp/smtp_separator/migrate_email_accounts.py \
  $(docker compose -f frappe-compose.yml ps -q backend):/home/frappe/frappe-bench/apps/smtp_separator/smtp_separator/

# Also copy the rename script
docker cp /tmp/smtp_separator/rename_accounts.py \
  $(docker compose -f frappe-compose.yml ps -q backend):/home/frappe/frappe-bench/apps/smtp_separator/smtp_separator/
```

Then run it:

```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com execute smtp_separator.migrate_email_accounts.run
```

---

## Step 9: (Optional) Rename Accounts

Remove the "- GMail" suffix from account names:

```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com execute smtp_separator.rename_accounts.run
```

---

## Step 10: Set Gmail App Passwords

Each user needs a Gmail App Password for IMAP access. For each user:

1. Go to https://myaccount.google.com/apppasswords (must have 2FA enabled)
2. Create a new App Password for "Mail"
3. Copy the 16-character password
4. In ERPNext: go to Email Account > [User's Account] > set the **Password** field
5. Uncheck "Awaiting password" if it's checked
6. Save

The account will then use:
- **Password field** -> Gmail App Password -> for IMAP incoming
- **SMTP Password field** -> SendGrid API key -> for SMTP outgoing

---

## Verification

After setup, test by:

1. Go to any Email Account, confirm you see the "Separate SMTP Credentials" section
2. Verify the checkbox is enabled and SMTP Login shows "apikey"
3. Send a test email from a License Request
4. Check that incoming emails are being pulled (may take a few minutes)

To manually trigger email pull:

```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com execute \
  frappe.email.receive.pull_from_email_account \
  --kwargs '{"email_account":"<account-name>"}'
```

---

## Troubleshooting

### Check email queue
```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com execute frappe.email.queue.flush
```

### View error logs
```bash
docker compose -f frappe-compose.yml logs backend --tail 100
docker compose -f frappe-compose.yml logs queue-short --tail 100
```

### Test SMTP connection manually
```bash
docker compose -f frappe-compose.yml exec backend \
  bench --site erp.acplgroupindia.com console
```
Then in the console:
```python
import frappe
ea = frappe.get_doc("Email Account", "<account-name>")
server = ea.get_smtp_server()
print(server.session)  # Should connect without error
```

---

## Cleanup

After everything is working, remove the temp build files:

```bash
rm -rf /tmp/frappe_docker /tmp/smtp_separator
```
