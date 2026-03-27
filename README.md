# Conception EDA Wave

Workspace de conception d'evenements Kafka/Avro assiste par Claude Code. Ce projet ne contient pas de code applicatif : il produit des **documents de conception** et des **schemas Avro** (`.avsc`).

## Pipeline de conception

Le workflow s'appuie sur trois skills Claude Code enchaines par un agent orchestrateur :

```
Description du domaine
        |
        v
  domain-context-analyser  -->  context-{domaine}.md
        |
        v
  eda-event-designer       -->  eda-design-{event}.md
        |
        v
  avro-schema-generator    -->  schemas/{domaine}/{event}.avsc
```

### Skills disponibles

| Skill | Commande | Entree | Sortie |
|-------|----------|--------|--------|
| **domain-context-analyser** | `/domain-context-analyser` | Description metier du domaine | `context-{domaine}.md` |
| **eda-event-designer** | `/eda-event-designer` | Evenement a concevoir ou liste a valider | `eda-design-{event}.md` |
| **avro-schema-generator** | `/avro-schema-generator` | Chemin vers un fichier `eda-design-*.md` | `schemas/{domaine}/{event}.avsc` |

L'agent orchestrateur `@event-designer-agent` enchaine automatiquement les trois skills avec une etape de validation interactive.

## Structure du projet

```
.
├── context-*.md                 # Contextes metier par domaine
├── eda-design-*.md              # Documents de conception d'evenements
├── eda_good_practice.md         # Conventions EDA de reference
├── schemas/
│   ├── commande/                # Schemas du domaine Commande
│   ├── formations/              # Schemas du domaine Formations
│   ├── gaec/                    # Schemas du domaine GAEC
│   ├── groupe/                  # Schemas du domaine Groupe
│   ├── livraison/               # Schemas du domaine Livraison
│   └── paiement/                # Schemas du domaine Paiement
└── .claude/
    ├── skills/                  # Definitions des skills
    └── agents/                  # Agent orchestrateur
```

## Domaines couverts

| Domaine | Evenements | Schemas |
|---------|-----------|---------|
| **Commande** | Commande recue | 1 |
| **Formations** | Formation creee | 1 |
| **GAEC** | Activite creee | 1 |
| **Groupe** | Groupe cree, publie, depublie, supprime, Etablissement ajoute/supprime | 6 |
| **Livraison** | Livraison effectuee | 1 |
| **Paiement** | Paiement accepte, Paiement refuse | 2 |

## Conventions EDA

- **Nommage des evenements :** `com.{domaine}.events.{EntiteAction}` (PascalCase, passe compose)
- **Nommage des topics :** `{env}.{visibilite}.event.{domaine}.{entite}-by-{partitionKey}`
- **Enveloppe standard :** `eventId`, `occurredAt`, `source`, `type`, `correlationId`, `causationId`, `traceId`
- **Schema Registry :** `RecordNameStrategy`, compatibilite `FULL`, auto-registration desactivee en production

### Regles Avro

- Valeurs monetaires : `decimal` (bytes) — jamais `float`/`double`
- Horodatage : `timestamp-millis` (UTC) — jamais `local-timestamp-*`
- Champs nullables : `["null", <type>]` avec `"default": null`
- Enums : toujours inclure un symbole `UNKNOWN` par defaut
- Chaque champ doit avoir un attribut `"doc"`

## Prerequis

- [Claude Code](https://claude.ai/code) installe et configure
- Acces aux skills du repertoire `.claude/skills/`

## Utilisation

1. **Lancer Claude Code** dans ce repertoire
2. **Decrire un domaine metier** pour generer le contexte : `/domain-context-analyser`
3. **Concevoir les evenements** du domaine : `/eda-event-designer`
4. **Generer les schemas Avro** : `/avro-schema-generator`

Ou utiliser l'agent orchestrateur pour enchainer toutes les etapes automatiquement.
