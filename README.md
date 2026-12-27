# BPO Lead Qualifier Agent

[![Python](https://img.shields.io/badge/python-3.12-blue)]()
[![License: MIT](https://img.shields.io/badge/license-MIT-green)]()
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen)]()

Qualification automatique de prospects (FR / AR / DE) avec Groq, planification des rappels, validation humaine via Telegram et suivi dans SQLite.

## Quoi faire ?

Ce bot Telegram qualifie automatiquement des leads entrants en plusieurs langues (français, arabe, allemand), utilise un LLM (Groq) pour la décision de qualification, planifie des rappels, et permet une validation humaine via Telegram. Toutes les données sont stockées dans SQLite.

## Commandes Telegram

| Commande | Description |
|---|---|
| `/start` | Afficher les commandes disponibles |
| `/process` | Qualifier les prospects de `data/sample_leads.csv` |
| `/report` | Afficher le rapport depuis SQLite |

## Stack technique

• Python 3.12, géré avec `uv`
• Groq LLM pour la qualification
• python-telegram-bot pour l'interface Telegram
• SQLite pour le stockage des leads et rapports
• Fichier CSV pour l'import de prospects

## Installation (Windows PowerShell)

```powershell
# Cloner le dépôt
git clone https://github.com/elyess1980/bpo-lead-qualifier-agent.git
cd bpo-lead-qualifier-agent

# Installer uv (si nécessaire)
https://docs.astral.sh/uv/getting-started/installation/

# Installer les dépendances
uv sync

# Configurer l'environnement
Copy-Item .env.example .env
# Éditer .env avec votre clé Groq et votre token Telegram

# Lancer les tests
uv run pytest -q

# Lancer le bot
uv run python -m bot
```

## Variables d'environnement

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Clé API Groq (requise) |
| `TELEGRAM_BOT_TOKEN` | Token du bot Telegram (requis) |
| `TELEGRAM_ADMIN_ID` | ID Telegram de l'administrateur (pour les alertes) |
| `DATABASE_URL` | Chemin vers la base SQLite (défaut: `data/leads.db`) |

## Flux de qualification

1. Import des leads depuis `data/sample_leads.csv`
2. Analyse de chaque lead par le LLM (Groq) : score de qualification, langue détectée, catégorie
3. Stockage dans SQLite avec statut (nouveau, qualifié, refusé, en attente)
4. Planification de rappels pour les leads en attente
5. Validation humaine via les commandes Telegram (`/report`, etc.)

## Roadmap

• Interface web Streamlit pour visualiser les leads
• Intégration CRM (HubSpot, Pipedrive) via webhooks
• Qualification multi-tours (conversation avec le lead)
• Notifications email en plus de Telegram

## License

MIT License. See `LICENSE` for details.