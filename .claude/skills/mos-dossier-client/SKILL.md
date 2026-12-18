---
name: mos-dossier-client
description: Connaissance du système de dossiers clients MOS — structure à deux niveaux (Dossier RAC client + Dossier projet), API endpoints, et protocole Agent Reach. Chargé comme contexte de fond dans tous les agents MOS.
user-invocable: false
allowed-tools: Bash
---

# Dossier Client MOS — Structure et API

## Architecture à deux niveaux

### Niveau 1 — Dossier RAC Client (persistant, réutilisé entre projets)
Données fondamentales et durables du client. Mis à jour à chaque nouvelle découverte.

**Identité** : `nom`, `secteur`, `contact_email`, `contact_tel`
**Site** : `site_url`, `reseaux` (JSON: plateformes + handles)
**Activité** : `objectif`, `clientele`, `positionnement`, `concurrents`
**Marque** : `marque_nom`, `marque_ton`, `marque_valeurs`, `marque_charte`
**Produits/Services** : `produits` (JSON: liste avec nom, description, prix)
**Recherche** : via la table `research_entries` (sources, dates, tags)

### Niveau 2 — Dossier Projet (spécifique à chaque mandat)
Données de mission. Créé pour chaque nouveau projet.

**Mandat** : `mandat` (description de la mission)
**Type** : `type` (vidéo / article / campagne / stratégie / image)
**Validation** : `validation_mode` (manuel / semi_automatique / automatique)
**Livrables** : stockés comme commentaires ou fichiers liés au projet
**Statut** : `statut` (actif / en_pause / terminé)

---

## API Endpoints

Base URL : `https://mos.z12.agency`
Auth : Header `Authorization: Bearer ${MOS_TOKEN}`

### Clients (Dossier RAC)

```bash
# Lister tous les clients
curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients"

# Lire un client complet
curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}"

# Créer un client
curl -s -X POST \
  -H "Authorization: Bearer ${MOS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"nom": "Nom Client", "secteur": "Secteur", "email": "email@client.com"}' \
  "https://mos.z12.agency/api/mos/clients"

# Mettre à jour un client
curl -s -X PUT \
  -H "Authorization: Bearer ${MOS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"positionnement": "...", "concurrents": "..."}' \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}"
```

### Projets (Dossier Projet)

```bash
# Lister les projets d'un client
curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/projects"

# Créer un projet
curl -s -X POST \
  -H "Authorization: Bearer ${MOS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "nom": "Campagne Été 2026",
    "type": "vidéo",
    "mandat": "Produire 3 Reels pour lancement produit",
    "validation_mode": "semi_automatique"
  }' \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/projects"
```

### Recherche (Agent Reach)

```bash
# Lire les entrées de recherche d'un client
curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/research"

# Ajouter une entrée de recherche
curl -s -X POST \
  -H "Authorization: Bearer ${MOS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "agent": "chercheur",
    "source": "https://exemple.com/article",
    "contenu": "Résumé de ce qui a été trouvé",
    "tags": ["concurrent", "tendance", "marché"]
  }' \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/research"
```

---

## Protocole de lecture (tous les agents)

**Règle fondamentale** : Toujours lire le dossier avant d'agir.

```bash
# Lecture complète recommandée en début de tâche
CLIENT_ID="uuid-du-client"

# 1. Données RAC client
DOSSIER=$(curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}")

# 2. Projet actif
PROJET=$(curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/projects" | \
  jq '[.[] | select(.statut == "actif")] | .[0]')

# 3. Recherche antérieure (pour Agent Reach)
RECHERCHE=$(curl -s -H "Authorization: Bearer ${MOS_TOKEN}" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/research")
```

---

## Protocole d'écriture (Agent Reach uniquement)

Après chaque recherche web, enregistrer systématiquement :

```bash
curl -s -X POST \
  -H "Authorization: Bearer ${MOS_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "$(jq -n \
    --arg agent "chercheur" \
    --arg source "${SOURCE}" \
    --arg contenu "${CONTENU}" \
    '{agent: $agent, source: $source, contenu: $contenu, tags: ["auto"]}' \
  )" \
  "https://mos.z12.agency/api/mos/clients/${CLIENT_ID}/research"
```

---

## Checklist avant action

Avant tout travail sur un client, vérifier :
- [ ] `CLIENT_ID` est connu et valide
- [ ] `MOS_TOKEN` est disponible en env var
- [ ] Dossier RAC client lu (identité + marque + activité)
- [ ] Dossier projet actif lu (mandat + type + validation_mode)
- [ ] Recherche antérieure consultée (ne pas dupliquer)

Si `CLIENT_ID` ou `MOS_TOKEN` sont absents, interrompre et signaler à l'orchestrateur.
