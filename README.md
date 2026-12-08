# Milka Live

Self-hosted VPN control panel project.

## Current stage

The first release provides a protected control-panel API and a browser dashboard for managing client records. Protocol provisioning and server-side integration are planned as separate, testable modules.

## Requirements

- Linux server with Docker Engine and Docker Compose plugin
- A domain name pointed at the server for production HTTPS

## Quick start

1. Copy `.env.example` to `.env` and set a long random `ADMIN_TOKEN`.
2. Start the service: `docker compose up -d --build`.
3. For public use, put it behind a reverse proxy with HTTPS and restrict direct access to port 8080.

The database is stored in the `milka_data` Docker volume.

## Security

- Never commit `.env`, credentials, private keys, or client configuration files.
- Use HTTPS in production.
- Back up the database volume securely.
- This initial version stores client inventory only; it does not yet configure a VPN daemon or create working tunnel credentials.

## Roadmap

- [x] Protected dashboard and client inventory
- [ ] Hysteria 2 provisioning adapter
- [ ] VLESS provisioning adapter
- [ ] WireGuard provisioning adapter
- [ ] Per-user usage and expiry enforcement
- [ ] One-command installer and upgrade/backup workflow
