# Homelab - projectopdracht DevOps

Self-hosted omgeving op een thuisserver (Ubuntu Server + Docker Compose), publiek bereikbaar via HTTPS door een kleine VPS en een Tailscale-tunnel.

## Overzicht

| Adres | Dienst | Auth | Opmerking |
|---|---|---|---|
| `info.<domein>` | nginx, statische uitleg | nee | bewuste keuze: documentatie moet leesbaar zijn |
| `auth.<domein>` | Authelia (SSO) | - | loginportaal |
| `deadlines.<domein>` | eigen Flask-app | ja | gebruikt PostgreSQL (intern) |
| `notities.<domein>` | Memos | ja | |
| `status.<domein>` | Uptime Kuma | ja | |
| `logs.<domein>` | Dozzle | ja + 2FA | |

Containers (10): traefik, socket-proxy, authelia, info, status, app, memos, dozzle, postgres, backup.

## Eisen -> oplossing

| Eis | Oplossing |
|---|---|
| Self-hosten | EliteDesk thuis, Ubuntu Server 24.04 |
| Publiek via HTTPS | VPS (`vps/`) + Tailscale; Traefik haalt Let's Encrypt-certificaten op |
| Reverse proxy, 5+ diensten | Traefik, 6 publieke hostnamen |
| Backupstrategie | `backup/`: nachtelijk, restic (versleuteld), lokaal + extern, retentie 7d/4w/6m, `restore-test.sh` |
| Authenticatie | Authelia + Traefik forward-auth middleware, SSO over alle diensten |
| Eigen applicatie | `app/` (Flask) |
| Applicatie met niet-publieke database | `app` + `postgres` op intern netwerk `backend` |
| Hygiëne | vastgepinde images, secrets in `.env`, `no-new-privileges`, non-root app, read-only socket-proxy, gescheiden netwerken, enkel 80/443 open |
| Automatisering | Ansible (`ansible/`) voor de server, GitHub Actions voor build + deploy |
| Versiebeheer | alles in Git; commit per onderdeel (zie onderaan) |

## Eerste opzet

**1. Server voorbereiden** (vanaf je laptop, Ansible geïnstalleerd):
```
cp ansible/inventory.ini.example ansible/inventory.ini    # pas IP en gebruiker aan
ansible-playbook -i ansible/inventory.ini ansible/bootstrap.yml -K \
  -e repo_url=git@github.com:JOUW-GEBRUIKER/JOUW-REPO.git \
  -e "deploy_pubkey='ssh-ed25519 AAAA... pipeline'"
```
Voeg de getoonde publieke sleutel toe als read-only *Deploy key* in GitHub en kloon indien nodig naar `/opt/homelab`.

**2. Tailscale** op de thuisserver én de VPS: `curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`. Noteer `tailscale ip -4` van de thuisserver.

**3. VPS**: domein-DNS: `*.jouwdomein.be` (A-record) -> VPS-IP. Op de VPS: `cp vps/.env.example vps/.env` (vul het Tailscale-IP in), dan `docker compose -f vps/compose.yaml up -d`. Firewall: alleen 22, 80, 443.

**4. Configuratie op de server** (`/opt/homelab`, als gebruiker `deploy`):
```
scripts/gen-secrets.sh                                   # maakt .env met willekeurige secrets
nano .env                                                # DOMAIN, ACME_EMAIL, APP_IMAGE, B2-gegevens
cp authelia/users_database.yml.example authelia/users_database.yml
docker run --rm authelia/authelia:4.38 authelia crypto hash generate argon2 --password 'wachtwoord'
nano authelia/users_database.yml                         # hash + e-mail invullen
docker compose up -d --build
```
Controleer bij de eerste `docker compose pull` of alle image-tags bestaan en pas ze zo nodig aan in `compose.yaml`.

**5. Pipeline**: maak in GitHub deze secrets aan: `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET` (Tailscale OAuth-client met tag `tag:ci`), `DEPLOY_SSH_KEY` (privésleutel), `DEPLOY_KNOWN_HOSTS` (`ssh-keyscan` van de server), `DEPLOY_HOST` (Tailscale-naam of -IP). Zet het GHCR-package van de app op *public*, of doe eenmalig `docker login ghcr.io` op de server. Daarna rolt elke push naar `main` automatisch uit.

**6. Eerste login**: ga naar `https://auth.<domein>`. Voor TOTP-registratie staat de verificatiecode in de notifier-file: `docker compose exec authelia cat /data/notification.txt`.

**7. Uptime Kuma**: voeg monitors toe (via het interne netwerk, bv. `http://app:8000/health`, `http://memos:5230`).

## Backups

- Elke nacht 03:00: `pg_dump` + volumes -> restic -> `/srv/backups/restic` (lokaal) en `RESTIC_REPO_REMOTE` (extern, bv. Backblaze B2).
- Bewaar `RESTIC_PASSWORD` ook buiten de server. Zonder dit wachtwoord zijn de backups onleesbaar.
- Testen: `docker compose exec backup /restore-test.sh` (of met een extern repo als argument).
- Handmatig: `docker compose exec backup /backup.sh`.
- Bekende beperking: de SQLite-bestanden van Memos en Uptime Kuma worden live gekopieerd. Voor strengere consistentie kan je de container kort stoppen tijdens de backup.

## Veelvoorkomende aanpassingen

- **Nieuwe dienst**: service toevoegen in `compose.yaml` met de vier Traefik-labels (router, entrypoint, middlewares, poort). `authelia@file` in de middlewares = login vereist.
- **Dienst zonder login**: `authelia@file` weglaten uit `middlewares`.
- **Ander domein**: `DOMAIN` in `.env` aanpassen en DNS wijzigen; certificaten volgen automatisch.
- **Extra 2FA voor een dienst**: regel toevoegen in `authelia/configuration.yml` onder `access_control` met `policy: two_factor`.
- **Secret roteren**: nieuwe waarde in `.env`, dan `docker compose up -d`. Voor `POSTGRES_PASSWORD` ook het wachtwoord in de database wijzigen.

## Structuur

```
compose.yaml        alle diensten en netwerken
.env.example        sjabloon voor secrets (echte .env staat niet in git)
traefik/dynamic/    middlewares (SSO, headers, TLS)
authelia/           SSO-configuratie
info/html/          statische infopagina
app/                eigen applicatie
backup/             backupcontainer (restic)
ansible/            server-bootstrap
vps/                edge-proxy op de VPS
.github/workflows/  CI/CD
scripts/            hulpscripts
```

## Voorgestelde commit-volgorde (voor een duidelijke historiek)

1. `compose.yaml` met Traefik + socket-proxy + info-pagina
2. Authelia en middlewares
3. Eigen app + PostgreSQL
4. Memos, Uptime Kuma, Dozzle
5. Backupcontainer + restore-test
6. Ansible-bootstrap
7. VPS-edge
8. GitHub Actions-pipeline

CI/CD getest op 2026-12-08.

Firewall: SSH alleen via Tailscale en LAN.

Firewall: SSH alleen via Tailscale en LAN.
