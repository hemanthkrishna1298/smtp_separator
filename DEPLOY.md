# SMTP Separator - Deployment Guide

This guide walks you through deploying the `smtp_separator` custom app to your
ERPNext instance running on DigitalOcean via Docker.

## Overview

The `smtp_separator` app adds 3 custom fields to the Email Account doctype:
- **Use Separate SMTP Credentials** (checkbox)
- **SMTP Login** (e.g., "apikey" for SendGrid)
- **SMTP Password** (e.g., your SendGrid API key)

This allows a single Email Account to use Gmail IMAP for incoming and
SendGrid SMTP for outgoing, each with their own credentials.

---

## Step 1: Push the App to GitHub

Create a new GitHub repository (public or private):

```bash
cd smtp_separator
git init
git add .
git commit -m "Initial commit: smtp_separator app"
git branch -M main
git remote add origin https://github.com/<your-org>/smtp_separator.git
git push -u origin main
```

If using a **private repo**, create a GitHub Personal Access Token (PAT) with
`repo` scope and note it down. You'll need it for the Docker build.

---

## Step 2: SSH into Your DigitalOcean Droplet

```bash
ssh root@<your-droplet-ip>
```

---

## Step 3: Create `apps.json`

On the droplet, create the apps.json file that tells Docker which apps to install:

```bash
cd /path/to/frappe_docker   # wherever your docker-compose setup lives

# For a PUBLIC repo:
cat > apps.json <<'EOF'
[
  {
    "url": "https://github.com/frappe/erpnext",
    "branch": "version-15"
  },
  {
    "url": "https://github.com/<your-org>/smtp_separator",
    "branch": "main"
  }
]
EOF

# For a PRIVATE repo (replace ghp_XXXX with your PAT):
cat > apps.json <<'EOF'
[
  {
    "url": "https://github.com/frappe/erpnext",
    "branch": "version-15"
  },
  {
    "url": "https://<your-github-pat>@github.com/<your-org>/smtp_separator",
    "branch": "main"
  }
]
EOF
```

---

## Step 4: Build the Custom Docker Image

```bash
# Encode apps.json to base64
export APPS_JSON_BASE64=$(base64 -w 0 apps.json)

# Build using the layered approach (faster, uses pre-built frappe base images)
docker build \
  --build-arg=FRAPPE_BRANCH=version-15 \
  --build-arg=FRAPPE_PATH=https://github.com/frappe/frappe \
  --build-arg=APPS_JSON_BASE64=$APPS_JSON_BASE64 \
  --tag=custom-erpnext:v15-smtp \
  --file=images/layered/Containerfile .
```

This will take a few minutes. It pulls the official frappe/build and frappe/base
images for version-15, then installs ERPNext and smtp_separator on top.

---

## Step 5: Update Docker Compose to Use the Custom Image

Edit your `.env` file (or `env` file) to point to the custom image:

```bash
# In your .env or environment file, set:
CUSTOM_IMAGE=custom-erpnext
CUSTOM_TAG=v15-smtp
```

Or, if your compose file references the image directly, update it:

```yaml
# In your docker-compose override or compose.yaml
x-customizable-image: &customizable_image
  image: custom-erpnext:v15-smtp
```

---

## Step 6: Restart Services

```bash
docker compose down
docker compose up -d
```

Wait for all services to be healthy:

```bash
docker compose ps
```

---

## Step 7: Install the App on Your Site

```bash
# Install the app
docker compose exec backend bench --site erp.acplgroupindia.com install-app smtp_separator

# Run migrations to create the custom fields
docker compose exec backend bench --site erp.acplgroupindia.com migrate
```

---

## Step 8: Run the Migration Script

First, edit the migration script to add your SendGrid API key:

```bash
# Copy the migration script into the container
docker cp migrate_email_accounts.py $(docker compose ps -q backend):/home/frappe/frappe-bench/apps/smtp_separator/

# Edit the SENDGRID_API_KEY in the script
docker compose exec backend nano /home/frappe/frappe-bench/apps/smtp_separator/migrate_email_accounts.py
```

Then run it:

```bash
docker compose exec backend bench --site erp.acplgroupindia.com execute smtp_separator.migrate_email_accounts.run
```

This will:
1. Delete the 33 Sendgrid-only email accounts
2. Update the 33 Gmail email accounts to also send via SendGrid using separate SMTP credentials

---

## Step 9: (Optional) Rename Accounts

Remove the "- GMail" suffix from account names:

```bash
docker compose exec backend bench --site erp.acplgroupindia.com execute smtp_separator.rename_accounts.run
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
- **Password field** → Gmail App Password → for IMAP incoming
- **SMTP Password field** → SendGrid API key → for SMTP outgoing

---

## Verification

After setup, test by:

1. Go to any Email Account, confirm you see the "Separate SMTP Credentials" section
2. Verify the checkbox is enabled and SMTP Login shows "apikey"
3. Send a test email from a License Request
4. Check that incoming emails are being pulled (may take a few minutes for the scheduler to run)

To manually trigger email pull:

```bash
docker compose exec backend bench --site erp.acplgroupindia.com execute frappe.email.receive.pull_from_email_account --kwargs '{"email_account":"<account-name>"}'
```

---

## Troubleshooting

### Check email queue
```bash
docker compose exec backend bench --site erp.acplgroupindia.com execute frappe.email.queue.flush
```

### View error logs
```bash
docker compose exec backend bench --site erp.acplgroupindia.com show-pending-jobs
docker compose logs backend --tail 100
docker compose logs queue-short --tail 100
```

### Test SMTP connection manually
In bench console:
```python
import frappe
ea = frappe.get_doc("Email Account", "<account-name>")
server = ea.get_smtp_server()
print(server.session)  # Should connect without error
```
