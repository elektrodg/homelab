#!/bin/sh
# Maakt een .env met willekeurige secrets op basis van .env.example
set -eu
cd "$(dirname "$0")/.."
[ -f .env ] && { echo ".env bestaat al - niets gedaan."; exit 1; }
cp .env.example .env
for k in POSTGRES_PASSWORD AUTHELIA_JWT_SECRET AUTHELIA_SESSION_SECRET AUTHELIA_STORAGE_KEY RESTIC_PASSWORD; do
  sed -i "s|^$k=.*|$k=$(openssl rand -hex 32)|" .env
done
chmod 600 .env
echo ".env aangemaakt. Vul nog DOMAIN, ACME_EMAIL, APP_IMAGE en de B2-gegevens in."
