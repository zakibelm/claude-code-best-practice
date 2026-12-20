---
name: vps-deploy
description: Accès SSH générique à un VPS. Configure la clé SSH depuis une variable d'env base64 et exécute des commandes de déploiement. Invoke pour tout déploiement, git pull, restart de services, ou diagnostic serveur sur n'importe quel projet VPS.
allowed-tools: Bash, Read, Write
user-invocable: true
---

# VPS Deploy Skill — Générique

Skill réutilisable pour tout projet hébergé sur VPS. Toutes les valeurs sensibles viennent de variables d'environnement — aucune IP ou clé n'est codée en dur ici.

## Variables d'environnement

| Variable | Obligatoire | Description |
|----------|-------------|-------------|
| `VPS_SSH_KEY_B64` | Oui | Clé privée SSH encodée en base64 |
| `VPS_HOST` | Oui | IP ou hostname du VPS |
| `VPS_USER` | Non | Utilisateur SSH (défaut: `root`) |
| `VPS_REPO_PATH` | Non | Chemin du repo sur le VPS |
| `VPS_KEY_NAME` | Non | Nom du fichier clé local (défaut: `vps_key`) |

> **Projets spécifiques** : chaque projet définit ses propres variables préfixées, ex. `MOS_VPS_SSH_KEY_B64`, `Z12_VPS_HOST`, etc. Le skill les mappe vers les variables génériques au début.

## Phase 0 — Setup de la clé SSH

```bash
# Mapping : accepter les variables préfixées par projet OU les variables génériques
VPS_SSH_KEY_B64="${VPS_SSH_KEY_B64:-$MOS_VPS_SSH_KEY_B64}"
VPS_HOST="${VPS_HOST:-$MOS_VPS_HOST}"
VPS_USER="${VPS_USER:-${MOS_VPS_SSH_USER:-root}}"
VPS_REPO_PATH="${VPS_REPO_PATH:-$MOS_REPO_PATH}"
VPS_KEY_NAME="${VPS_KEY_NAME:-vps_key}"

mkdir -p ~/.ssh && chmod 700 ~/.ssh

KEY_FILE="$HOME/.ssh/$VPS_KEY_NAME"
if [ ! -f "$KEY_FILE" ]; then
  if [ -z "$VPS_SSH_KEY_B64" ]; then
    echo "ERREUR : Variable VPS_SSH_KEY_B64 (ou préfixe projet) non définie."
    echo "→ Encoder la clé : base64 -w0 ~/.ssh/ta_cle_privee"
    echo "→ Coller le résultat dans VPS_SSH_KEY_B64 dans les variables d'environnement."
    exit 1
  fi
  echo "$VPS_SSH_KEY_B64" | base64 -d > "$KEY_FILE"
  chmod 600 "$KEY_FILE"
  echo "✓ Clé SSH configurée : $KEY_FILE"
fi

if [ -z "$VPS_HOST" ]; then
  echo "ERREUR : VPS_HOST non défini."
  exit 1
fi

SSH_CMD="ssh -i $KEY_FILE -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 $VPS_USER@$VPS_HOST"
echo "✓ SSH prêt → $VPS_USER@$VPS_HOST"
```

## Phase 1 — Vérification de la connexion

```bash
$SSH_CMD "echo '✓ Connexion SSH OK — \$(hostname) — \$(date)'"
```

## Phase 2 — Déploiement (git pull)

```bash
if [ -n "$VPS_REPO_PATH" ]; then
  $SSH_CMD "
    set -e
    echo '=== Déploiement ==='
    cd $VPS_REPO_PATH
    git fetch origin
    BRANCH=\$(git rev-parse --abbrev-ref HEAD)
    git pull origin \$BRANCH
    echo \"✓ Code mis à jour (branche : \$BRANCH)\"
    echo '=== Déploiement terminé ==='
  "
else
  echo "INFO : VPS_REPO_PATH non défini — git pull ignoré."
fi
```

## Phase 3 — Statut des services

```bash
$SSH_CMD "
  echo '=== Statut services ==='
  # PM2 (Node.js apps)
  pm2 status 2>/dev/null || echo '(PM2 non disponible)'
  # systemd services courants
  for svc in n8n nginx caddy apache2 docker; do
    systemctl is-active \$svc 2>/dev/null && echo \"✓ \$svc actif\" || true
  done
  # Espace disque
  df -h / 2>/dev/null
"
```

## Phase 4 — Redémarrage de services

```bash
# Redémarrer un service systemd
$SSH_CMD "systemctl restart <SERVICE> && echo '✓ <SERVICE> redémarré'"

# Ou via PM2
$SSH_CMD "pm2 restart all && echo '✓ PM2 redémarré'"

# Ou recharger nginx/caddy après déploiement
$SSH_CMD "nginx -t && systemctl reload nginx && echo '✓ nginx rechargé'"
```

## Commandes utiles

```bash
# Logs d'un service systemd
$SSH_CMD "journalctl -u <SERVICE> --no-pager -n 50"

# Logs PM2
$SSH_CMD "pm2 logs --lines 50"

# Espace disque détaillé
$SSH_CMD "df -h && du -sh /var/log/*"

# Lister les processus
$SSH_CMD "ps aux --sort=-%cpu | head -20"

# Vérifier un endpoint HTTP depuis le serveur
$SSH_CMD "curl -s -o /dev/null -w 'HTTP %{http_code}\n' https://ton-domaine.com/"

# Exécuter une migration SQL
$SSH_CMD "cd $VPS_REPO_PATH && psql \$DATABASE_URL -f migrations/NNN_migration.sql"
```

## Conventions de nommage par projet

Pour multi-projets sur le même VPS ou des VPS différents, définir des variables préfixées :

| Projet | Variable clé | Variable host |
|--------|-------------|---------------|
| MOS | `MOS_VPS_SSH_KEY_B64` | (IP dans env) |
| Z12 Agency | `Z12_VPS_SSH_KEY_B64` | `Z12_VPS_HOST` |
| Client X | `CLIENTX_VPS_SSH_KEY_B64` | `CLIENTX_VPS_HOST` |

Puis au début du skill projet, mapper vers les variables génériques :
```bash
VPS_SSH_KEY_B64="$Z12_VPS_SSH_KEY_B64"
VPS_HOST="$Z12_VPS_HOST"
```

## Sécurité

- Clés SSH jamais commitées dans le repo
- Variables d'env dans l'environnement Hostinger (chiffré au repos)
- Chaque session recrée la clé locale de façon éphémère
- Utiliser des clés dédiées par projet (pas la même clé pour MOS et les autres)
- Rotation après compromission ou changement d'équipe
