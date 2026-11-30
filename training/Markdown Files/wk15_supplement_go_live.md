# Week 15 Supplement — Go Live: Linux, Linode, systemd

Companion to deck 15. **Sections 1 and 2 must be done before class.** Lab: Operation Go Live.

**Data this week:** no new downloads. The server rebuilds `data/` by running your own scripts. Your API tokens travel to the server in a `.env` you create there by hand, never through git.

---

## 1. Before class: Linode account (one per squad)

1. One detective creates the account at https://www.linode.com (Akamai). A credit card is required. New accounts usually get a trial credit; check https://www.linode.com/promo or the education programs page. The server costs about $5/month. Budget: wk15 through finals, one month, one Nanode.
2. In Cloud Manager → Account → Users, add the other three detectives as users with full access, or share the single login inside the squad. Document which you did.

## 2. Before class: SSH keys (every detective)

On your laptop:

```bash
ssh-keygen -t ed25519 -C "yourname-squadN"
# accept the default path, set a passphrase if you want
cat ~/.ssh/id_ed25519.pub         # Mac/Linux
type $env:USERPROFILE\.ssh\id_ed25519.pub   # Windows PowerShell
```

Windows 10/11 ships OpenSSH. If `ssh-keygen` is not found: Settings → Apps → Optional features → add "OpenSSH Client."

Paste each public key into Linode Cloud Manager → Profile → SSH Keys. All four, before class.

## 3. Provision (in class, Deployer leads, all four watch the screen)

Cloud Manager → **Create** → **Linode**:

| Field | Value |
|---|---|
| Image | Ubuntu 24.04 LTS |
| Region | Dallas, TX (us-central) |
| Plan | Shared CPU → Nanode 1 GB |
| Label | `squad-N-clearance` |
| Root password | strong, saved in the squad's password manager |
| SSH Keys | tick all four detectives |

Wait for the status to read Running. Copy the public IPv4 address. Call it `IP` below.

## 4. First login and hardening (10 minutes)

```bash
ssh root@IP
```

Type `yes` at the fingerprint prompt. Then, on the server:

```bash
adduser squad                         # set a password, skip the questions
usermod -aG sudo squad
rsync --archive --chown=squad:squad ~/.ssh /home/squad   # copies your keys to the new user
apt update && apt upgrade -y
apt install -y python3-venv python3-pip git ufw
ufw allow OpenSSH
ufw allow 8501/tcp
ufw --force enable
exit
```

The deck's slide omits the firewall step. Without `ufw allow 8501/tcp` the app runs but nobody can reach it.

Log back in as the new user:

```bash
ssh squad@IP
```

From now on, never work as root.

## 5. Deploy: clone, venv, install, data, run

```bash
git clone https://github.com/CLASS-ORG/squad-N.git app && cd app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

If the repo is private, create a GitHub fine-grained personal access token (read-only, this repo) and use it as the password when `git clone` prompts, or add the server's own key (`ssh-keygen` on the server, paste the public key as a Deploy Key on the repo).

**Secrets.** Create the server's `.env` by hand:

```bash
nano .env
# DALLAS_APP_TOKEN=...
# FRED_API_KEY=...        (only if your app fetches live)
```

Ctrl+O, Enter, Ctrl+X.

**Rebuild `data/` and `reports/`** so the app has what it reads:

```bash
python -m src.get_data
python -m src.series
python -m src.casemap
python -m src.fetch_city      # only if the app reads case.db
```

**Test run, in the foreground:**

```bash
streamlit run src/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
```

From your phone, off wifi: `http://IP:8501`. If it loads, Ctrl+C and continue. If not, see section 8.

## 6. systemd: alive after you log out

```bash
sudo nano /etc/systemd/system/clearance.service
```

Paste, replacing nothing (the paths assume user `squad` and folder `app`):

```ini
[Unit]
Description=Dallas Clearance dashboard
After=network.target

[Service]
User=squad
WorkingDirectory=/home/squad/app
EnvironmentFile=/home/squad/app/.env
ExecStart=/home/squad/app/.venv/bin/streamlit run src/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now clearance
sudo systemctl status clearance          # look for "active (running)"
journalctl -u clearance -f               # live logs; Ctrl+C to leave
```

Close your laptop. Open the URL from your phone. It still loads. That is the point.

## 7. Updating the live app (from now through finals)

```bash
ssh squad@IP
cd app && git pull
source .venv/bin/activate && pip install -r requirements.txt
sudo systemctl restart clearance
```

Cut a release branch first, as the deck says: `git checkout -b release/finals` on your laptop, push it, and `git checkout release/finals` on the server. Main keeps moving; the server does not.

## 8. If the URL does not load

Work down the list. Each line is one check.

```bash
sudo systemctl status clearance        # running? if not: journalctl -u clearance -n 50
sudo ss -ltnp | grep 8501              # is streamlit listening on 0.0.0.0:8501, not 127.0.0.1?
sudo ufw status                        # is 8501/tcp ALLOW?
curl -I http://localhost:8501          # works on the server itself?
```

Also check Cloud Manager → your Linode → Network → Firewalls. If a Linode Cloud Firewall is attached, it needs an inbound rule for TCP 8501 too.

Most common cause of a crash loop: a package missing from `requirements.txt`. Second most common: a file in `reports/` the app reads that was never generated on the server.

## 9. Results checklist

- [ ] One Nanode per squad, Ubuntu 24.04, Dallas region
- [ ] Non-root sudo user; all four detectives can `ssh squad@IP`
- [ ] `ufw` allows OpenSSH and 8501
- [ ] `.env` created on the server by hand; nothing secret in git
- [ ] `data/` and `reports/` rebuilt on the server from your own scripts
- [ ] `systemctl status clearance` green; survives logout and `sudo reboot`
- [ ] README gains the live URL and a phone screenshot; reviewer loads the URL from their own phone
- [ ] Merged via reviewed PR

## 10. Cost and cleanup

A Nanode bills hourly, about $5 for a full month. Leave it running through finals. After grades post, Cloud Manager → Linode → Delete, or the card keeps being charged.
