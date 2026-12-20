---
name: mos-vps-deploy
description: Accès SSH au VPS de production MOS (147.93.40.124). Configure la clé SSH et exécute les commandes de déploiement. Invoke pour tout déploiement, git pull, restart de services, ou diagnostic serveur.
allowed-tools: Bash, Read, Write
user-invocable: true
---

# MOS VPS Deploy Skill

## Connexion SSH

| Paramètre | Valeur |
|-----------|--------|
| IP | `147.93.40.124` |
| User | `root` (défaut) ou `$MOS_VPS_SSH_USER` |
| Port | 22 |
| Clé | `~/.ssh/mos_vps_key` (décodée depuis `MOS_VPS_SSH_KEY_B64`) |

## Phase 0 — Setup de la clé SSH

Avant toute connexion, vérifier et configurer la clé SSH :

```bash
# 1. Créer ~/.ssh si absent
mkdir -p ~/.ssh && chmod 700 ~/.ssh

# 2. Décoder la clé depuis la variable d'environnement
if [ ! -f ~/.ssh/mos_vps_key ]; then
  if [ -z "$MOS_VPS_SSH_KEY_B64" ]; then
    echo "ERREUR : Variable MOS_VPS_SSH_KEY_B64 non définie."
    echo "→ Ajouter la clé privée SSH encodée en base64 dans l'environnement Hostinger (variables d'environnement)."
    echo "→ Commande pour encoder : base64 -w0 ~/.ssh/votre_cle_privee"
    exit 1
  fi
  echo "$MOS_VPS_SSH_KEY_B64" | base64 -d > ~/.ssh/mos_vps_key
  chmod 600 ~/.ssh/mos_vps_key
  echo "✓ Clé SSH configurée."
fi

# 3. Définir l'utilisateur SSH
VPS_USER="${MOS_VPS_SSH_USER:-root}"
VPS_HOST="147.93.40.124"
SSH_CMD="ssh -i ~/.ssh/mos_vps_key -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 $VPS_USER@$VPS_HOST"
```

## Phase 1 — Vérification de la connexion

```bash
$SSH_CMD "echo '✓ Connexion SSH OK — $(hostname) — $(date)'"
```

## Phase 2 — Déploiement MOS Pipeline

```bash
# Trouver le répertoire du repo (adapter si chemin différent)
REPO_PATH="${MOS_REPO_PATH:-/root/claude-code-best-practice}"

$SSH_CMD "
  set -e
  echo '=== Déploiement MOS Pipeline ==='
  cd $REPO_PATH
  git fetch origin
  git pull origin main
  echo '✓ Code mis à jour'

  # Vérifier que les fichiers fal.ai ont disparu
  if ls mos-pipeline/n8n/MOS-v4.1-Fal-*.json 2>/dev/null; then
    echo 'AVERTISSEMENT : fichiers fal.ai encore présents — supprimer manuellement dans n8n UI'
  else
    echo '✓ Pas de fichiers fal.ai (OK)'
  fi

  # Vérifier .env
  if grep -q FAL .env 2>/dev/null; then
    echo 'AVERTISSEMENT : FAL_API_KEY encore dans .env — retirer manuellement'
  else
    echo '✓ .env propre (pas de FAL_API_KEY)'
  fi

  echo '=== Déploiement terminé ==='
"
```

## Phase 3 — Statut des services

```bash
$SSH_CMD "
  echo '=== Statut services MOS ==='
  # n8n
  systemctl is-active n8n 2>/dev/null && echo '✓ n8n actif' || echo '✗ n8n inactif'
  # PM2 (si utilisé)
  pm2 status 2>/dev/null || true
  # Vérifier l'accès web
  curl -s -o /dev/null -w 'mos.z12.agency : HTTP %{http_code}\n' https://mos.z12.agency/ 2>/dev/null || echo 'Impossible de joindre mos.z12.agency'
"
```

## Phase 4 — Redémarrage de services (si nécessaire)

```bash
# Redémarrer n8n après mise à jour
$SSH_CMD "systemctl restart n8n && echo '✓ n8n redémarré'"

# Ou via PM2
$SSH_CMD "pm2 restart all && echo '✓ PM2 redémarré'"
```

## Commandes utiles

```bash
# Logs n8n en temps réel
$SSH_CMD "journalctl -u n8n -f --no-pager -n 50"

# Logs PM2
$SSH_CMD "pm2 logs --lines 50"

# Espace disque
$SSH_CMD "df -h / /var/log"

# Migrations Supabase (si SQL à appliquer)
$SSH_CMD "cd $REPO_PATH && psql \$DATABASE_URL -f mos-pipeline/migrations/NNN_nouvelle.sql"
```

## Variables d'environnement requises

| Variable | Obligatoire | Description |
|----------|-------------|-------------|
| `MOS_VPS_SSH_KEY_B64` | Oui | Clé privée SSH encodée en base64 |
| `MOS_VPS_SSH_USER` | Non | Utilisateur SSH (défaut: `root`) |
| `MOS_REPO_PATH` | Non | Chemin du repo sur le VPS (défaut: `/root/claude-code-best-practice`) |

### Comment encoder ta clé SSH

```bash
# Sur ton machine locale, encoder la clé privée :
base64 -w0 ~/.ssh/ta_cle_privee_vps
# Copier le résultat → le coller dans MOS_VPS_SSH_KEY_B64 dans l'environnement Hostinger
```

## Sécurité

- La clé SSH n'est jamais commitée dans le repo
- Elle vit uniquement dans la variable d'environnement de l'environnement Claude Code
- Chaque session recrée `~/.ssh/mos_vps_key` depuis la variable (éphémère)
- Rotation recommandée : créer une paire de clés dédiée Claude-MOS, ajouter la publique dans `~/.ssh/authorized_keys` sur le VPS
