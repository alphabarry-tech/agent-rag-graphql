# agent-rag-graphql

**Base de connaissances e-commerce + agent RAG de service client.**

Une API FastAPI gère une base de documents (FAQ, retours, livraison, paiement,
garantie). À la publication, chaque document est découpé et vectorisé ; un
assistant de service client répond ensuite aux questions des clients **à partir
de ces documents uniquement**, en citant ses sources.

> 🚧 Projet en cours — l'exposition **GraphQL** (Strawberry) est la prochaine étape.

---

## Fonctionnement du RAG

```
Document Markdown ──► découpage ──► embeddings ──► PostgreSQL + pgvector
                     (titres puis      (Voyage AI)
                      taille fixe)

Question client ──► embedding ──► 5 passages les plus proches ──► LLM ──► réponse + sources
```

- **Découpage structuré** : d'abord par titres Markdown (`#`, `##`, `###`), puis
  en blocs de ~800 caractères avec recouvrement — chaque passage garde le
  chemin de titres dont il vient.
- **Recherche vectorielle** dans PostgreSQL avec **pgvector** (1024 dimensions).
- **Génération** via LiteLLM (modèle `gpt-oss-120b` servi par Groq par défaut,
  interchangeable).
- **Garde-fous** : réponse uniquement à partir des extraits, aveu explicite
  quand l'information manque, et protection contre l'**injection de prompt**
  (les extraits sont traités comme des données, jamais comme des instructions).
- Prise en compte de l'**historique** de la conversation.

## Cycle de vie des documents

Brouillon → Publié → Archivé, avec des règles métier portées par le domaine
(un document publié ne peut pas être vidé, un document archivé ne revient
pas, etc.). Seuls les documents publiés sont indexés.

## Architecture

Architecture **hexagonale** : le domaine et les services applicatifs ne
dépendent que de ports ; les technologies sont des adaptateurs interchangeables.

```
src/app/
├── domain/          # entités et règles métier (document, chunk, chat)
├── application/
│   ├── ports/       # interfaces : ChatModel, Embedder, VectorStore, TextChunker…
│   └── services/    # base de connaissances, indexation, chat support
└── adapter/
    ├── rest/        # API FastAPI  (/documents, /chat)
    ├── postgres/    # SQLAlchemy async, pgvector, unit of work
    ├── voyage/      # embeddings
    ├── litellm/     # LLM
    ├── langchain/   # découpage du texte
    └── web/         # pages /admin et /assistant
```

**Stack** : Python 3.14 · FastAPI · SQLAlchemy async · PostgreSQL + pgvector ·
Voyage AI · LiteLLM / Groq · LangChain text splitters · pytest · uv · Docker.

---

## API

| Méthode | Route | Rôle |
|---|---|---|
| `POST` | `/documents` | créer un document (brouillon) |
| `GET` | `/documents` | lister les documents |
| `GET` | `/documents/{id}` | lire un document |
| `PUT` | `/documents/{id}/content` | modifier le contenu |
| `POST` | `/documents/{id}/publish` | publier → découpage + embeddings |
| `POST` | `/documents/{id}/archive` | archiver |
| `POST` | `/chat` | poser une question à l'assistant |

Interfaces web : `/admin/` (gestion des documents) et `/assistant/` (chat).

---

## Lancer en local

```bash
cp .env.example .env        # renseigner VOYAGE_API_KEY et GROQ_API_KEY
docker compose up -d        # PostgreSQL + pgvector
uv sync
uv run uvicorn app.main:app --reload

# Charger les documents d'exemple (data/documents)
uv run python scripts/seed_documents.py
```

Tests : `uv run pytest`

Des questions de test avec les réponses attendues sont dans
[`data/questions_test.md`](data/questions_test.md).

---

## Feuille de route

- [ ] API **GraphQL** (Strawberry) en plus du REST
- [ ] Migrations Alembic
- [ ] Évaluation automatique des réponses à partir de `questions_test.md`

---

**Auteur** : Alpha Barry — élève ingénieur à l'INSA Rouen Normandie ·
[alphabarry.idixus.com](https://alphabarry.idixus.com)
