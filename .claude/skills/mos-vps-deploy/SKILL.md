---
name: mos-vps-deploy
description: Accès SSH au VPS de production MOS. Configure la clé SSH et exécute les commandes de déploiement MOS Pipeline. Invoke pour tout déploiement, git pull, restart de services, ou diagnostic serveur MOS.
allowed-tools: Bash, Read, Write
user-invocable: true
---

# MOS VPS Deploy Skill

Skill spécialisé MOS — s'appuie sur le pattern générique `vps-deploy`.

## Variables d'environnement MOS

| Variable | Obligatoire | Description |
|----------|-------------|-------------|
| `MOS_VPS_SSH_KEY_B64` | Oui | Clé privée SSH MOS encodée en base64 |
| `MOS_VPS_SSH_USER` | Non | Utilisateur SSH (défaut: `root`) |
| `MOS_REPO_PATH` | Non | Chemin du repo sur le VPS (défaut: `/root/claude-code-best-practice`) |

> L'IP du VPS est définie dans l'environnement et ne figure pas dans ce fichier.

## Phase 0 — Setup SSH (MOS)

```bash
# Mapper les variables MOS → variables génériques vps-deploy
VPS_SSH_KEY_B64="$MOS_VPS_SSH_KEY_B64"
VPS_HOST="${MOS_VPS_HOST:-147.93.40.124}"
VPS_USER="${MOS_VPS_SSH_USER:-root}"
VPS_REPO_PATH="${MOS_REPO_PATH:-/root/claude-code-best-practice}"
VPS_KEY_NAME="mos_vps_key"

mkdir -p ~/.ssh && chmod 700 ~/.ssh

KEY_FILE="$HOME/.ssh/$VPS_KEY_NAME"
if [ ! -f "$KEY_FILE" ]; then
  if [ -z "$VPS_SSH_KEY_B64" ]; then
    echo "ERREUR : MOS_VPS_SSH_KEY_B64 non définie dans l'environnement."
    echo "→ Ajouter la clé privée SSH encodée en base64 dans les variables d'environnement Hostinger."
    echo "→ Commande pour encoder depuis le VPS : base64 -w0 ~/.ssh/mos_vps_key"
    exit 1
  fi
  echo "$VPS_SSH_KEY_B64" | base64 -d > "$KEY_FILE"
  chmod 600 "$KEY_FILE"
  echo "✓ Clé SSH MOS configurée."
fi

SSH_CMD="ssh -i $KEY_FILE -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 $VPS_USER@$VPS_HOST"
echo "✓ SSH MOS prêt → $VPS_USER@$VPS_HOST"
```

## Phase 1 — Vérification de la connexion

```bash
$SSH_CMD "echo '✓ Connexion SSH OK — \$(hostname) — \$(date)'"
```

## Phase 2 — Déploiement MOS Pipeline

```bash
$SSH_CMD "
  set -e
  echo '=== Déploiement MOS Pipeline ==='
  cd $VPS_REPO_PATH
  git fetch origin
  git pull origin main
  echo '✓ Code mis à jour'
  echo '=== Déploiement terminé ==='
"
```

## Phase 3 — Statut des services MOS

```bash
$SSH_CMD "
  echo '=== Statut services MOS ==='
  systemctl is-active n8n 2>/dev/null && echo '✓ n8n actif' || echo '✗ n8n inactif'
  pm2 status 2>/dev/null || true
  curl -s -o /dev/null -w 'HTTP %{http_code}\n' https://mos.z12.agency/ 2>/dev/null || echo 'Impossible de joindre mos.z12.agency'
"
```

## Phase 4 — Redémarrage de services

```bash
$SSH_CMD "systemctl restart n8n && echo '✓ n8n redémarré'"
$SSH_CMD "pm2 restart all && echo '✓ PM2 redémarré'"
```

## Commandes utiles MOS

```bash
# Logs n8n
$SSH_CMD "journalctl -u n8n --no-pager -n 50"

# Logs PM2
$SSH_CMD "pm2 logs --lines 50"

# Espace disque
$SSH_CMD "df -h / /var/log"

# Migration Supabase
$SSH_CMD "cd $VPS_REPO_PATH && psql \$DATABASE_URL -f mos-pipeline/migrations/NNN_nouvelle.sql"
```

## Sécurité

- Clé SSH jamais commitée
- Variables dans l'environnement Hostinger (chiffrées)
- Clé éphémère recrée à chaque session
- Voir le skill générique `vps-deploy` pour les autres projets
