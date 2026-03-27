---
name: eda-event-designer
description: >
  Conçoit et documente un événement EDA complet en appliquant les bonnes pratiques
  du fichier `eda_good_practice.md` : enveloppe standard, nomenclature, nommage du topic
  Kafka, stratégie de partition, choix Événement de notification / Événement métier, patterns (Outbox, DLQ, idempotence),
  détection d'anti-patterns et checklist de validation.

  Utilise ce skill dès que l'utilisateur demande : concevoir un événement EDA, définir
  un topic Kafka, valider la structure d'un événement, nommer un topic, choisir une
  partition key, appliquer les bonnes pratiques EDA, documenter un événement Kafka,
  vérifier qu'un design EDA est correct, ou générer un document de conception EDA.
---

# EDA Event Designer

## Modes d'exécution

Ce skill opère dans **deux modes distincts**. Le mode est **toujours précisé explicitement** dans l'instruction qui déclenche le skill. En l'absence d'instruction explicite, applique le mode CONCEPTION.

---

### Mode IDENTIFICATION

**Quand** : l'agent orchestrateur fournit une liste d'événements candidats à valider, **sans demander la génération d'un document**.

**Ce que fait ce mode :**
1. Applique les règles de nommage §2 de `eda_good_practice.md` sur chaque événement candidat
2. Applique les critères EDA (fait passé, pertinent externe, responsabilité unique)
3. Corrige ou rejette les noms non conformes avec explication
4. Retourne la **liste validée** des événements avec leur nom corrigé si besoin

**Ce que ce mode NE fait PAS :**
- Ne pose pas de questions sur le payload, le topic, la partition, la visibilité
- Ne construit pas d'enveloppe
- Ne génère aucun document de conception
- S'arrête dès que la liste est validée

**Format de sortie attendu :**

```
✅ Événements validés — Domaine [NomDomaine]

1. **[NomEvenement]** (`[com.domaine.events.NomEvenement]`)
   → [Description courte du fait métier]
   → Critères EDA : ✅ fait passé | ✅ pertinent externe | ✅ responsabilité unique | ✅ nommage conforme

2. **[NomEvenement]** (⚠️ renommé depuis `[NomOriginal]`)
   → [Justification de la correction]
```

---

### Mode CONCEPTION

**Quand** : l'agent fournit un événement unique, déjà validé, à concevoir entièrement.

**Ce que fait ce mode :** workflow complet Étapes 1 à 11 — collecte, enveloppe, payload, topic Kafka, partition, Schema Registry, patterns EDA, anti-patterns, génération du document `eda-design-{nom-event}.md`.

---

## Référence

Lis **obligatoirement** le fichier `eda_good_practice.md` à la racine du projet avant
toute génération. Il fait autorité sur toutes les décisions de conception.
Lis également `context-{nom-du-projet}.md` s'il existe — il contient le contexte métier
du domaine et enrichit les décisions de conception.

---

## Workflow (Mode CONCEPTION)

### Étape 1 — Collecte des informations

Si l'utilisateur n'a pas fourni toutes les informations, demande-lui en une seule fois :

1. **Nom de l'événement** — que s'est-il passé ? (passé, PascalCase, ex: `FormationCreee`)
2. **Domaine / namespace** — ex: `com.entreprise.formation.events`
3. **Entité concernée** — ex: `Formation`, `Commande`, `Utilisateur`
4. **Clé d'agrégat** — identifiant de l'entité qui servira de clé de partition Kafka
5. **Environnement cible** — `dev`, `qa`, `uat`, `prod`
6. **Visibilité du topic** — `private`, `internal`, `shared`, `external`
7. **Champs du payload** — liste des données métier à transporter (nom, type sémantique, obligatoire/optionnel)
8. **Stratégie Événement métier vs Événement de notification** — le consommateur a-t-il besoin des données complètes ou juste des identifiants ?

Si l'utilisateur a déjà fourni un contexte (fichier `context-*.md`, description libre),
extrais directement les informations disponibles. Pose uniquement des questions ciblées
pour combler les lacunes.

---

### Étape 2 — Validation du nom de l'événement

Applique les règles §2 de `eda_good_practice.md` :

- **Format obligatoire :** `[Domaine].[Entité].[Action]` — ex: `com.formation.events.FormationCreee`
- **Temps passé** — l'action décrit un fait accompli (`FormationCreee`, pas `CreerFormation`)
- **PascalCase** pour la partie `[Action]`
- **Spécifique** — un nom par sémantique métier (refuser les noms génériques comme `FormationEvent`)
- **Pas de métadonnées techniques** dans le nom (version, partition, consommateur)

Si le nom fourni ne respecte pas ces règles, proposer une correction avec explication.

---

### Étape 3 — Construction de l'enveloppe standard

Toujours inclure les champs obligatoires de l'enveloppe (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                            | Obligatoire | Notes |
|----------------|------------------------------------------------------|-------------|-------|
| `eventId`       | `{"type": "string", "logicalType": "uuid"}`          | ✅          | UUID v4, unique par occurrence |
| `occurredAt`    | `{"type": "long", "logicalType": "timestamp-millis"}`| ✅          | Epoch ms UTC — jamais local-timestamp |
| `source`        | `string`                                             | ✅          | URI du service émetteur, ex: `//formation-service` |
| `type`          | `string`                                             | ✅          | Nom complet de l'événement, ex: `com.formation.events.FormationCreee` |
| `correlationId` | `{"type": "string", "logicalType": "uuid"}`          | ✅          | Relie les événements d'une même chaîne |
| `causationId`   | `["null", {"type": "string", "logicalType": "uuid"}]`, default null | ✅ | ID de l'événement/commande déclencheur |
| `traceId`       | `["null", "string"]`, default null                   | ✅          | ID OpenTelemetry pour le tracing distribué |

Placer ces champs **en premier** dans le schéma Avro, avant les champs métier.

---

### Étape 4 — Conception du payload

#### Choix Événement de notification vs Événement métier (§1)

Appliquer la règle : **Événement de notification par défaut**. Basculer en Événement métier uniquement si :
- Le consommateur ne peut pas rappeler l'API (event sourcing, synchronisation inter-domaines)
- Un appel API supplémentaire créerait un couplage fort ou un risque de perte de données

Documenter explicitement ce choix et sa justification dans le document de conception.

#### Mapping des champs métier

Pour chaque champ du payload, appliquer le guide des types logiques (§4 de `eda_good_practice.md`) :

| Type sémantique         | Type Avro recommandé |
|------------------------|---------------------|
| Date calendaire         | `{"type": "int", "logicalType": "date"}` |
| Horodatage / instant    | `{"type": "long", "logicalType": "timestamp-millis"}` |
| Identifiant UUID        | `{"type": "string", "logicalType": "uuid"}` |
| Montant / valeur exacte | `{"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6}` |
| Identifiant numérique   | `"long"` |
| Texte / code alphanumérique | `"string"` |
| Booléen / flag          | `"boolean"` |
| Statut / enum           | `enum` avec `"default": "UNKNOWN"` |

Rappel des règles de nullabilité :
- Champ optionnel → union `["null", <type>]`, `null` **toujours en premier**, `"default": null`
- Champ obligatoire → type direct, sans union

---

### Étape 5 — Nommage du topic Kafka

Appliquer la convention §6 de `eda_good_practice.md` :

```
[env].[visibility].[topic-type].[domain].[entity]-by-[key]
```

**Règles de construction :**
- Tout en **minuscules**
- Séparateurs : `.` entre composantes, `-` dans les noms composés
- `topic-type` = `event` pour les événements de domaine standard
- `key` = identifiant de l'agrégat (clé de partitionnement)
- Ne pas inclure le nom du producteur ou consommateur

**Exemples générés :**
```
dev.internal.event.formation.formation-by-formationId
prod.shared.event.formation.formation-by-formationId
```

Proposer aussi le nom du topic **DLQ** associé :
```
{topic-name}.dlq
```

---

### Étape 6 — Clé de partition

Appliquer les règles §6 :
- Clé = **identifiant de l'agrégat** (garantit l'ordre pour une entité donnée)
- **Immuable** — ne jamais changer après mise en production
- Identifier et signaler tout risque de **hot partition** (agrégat très actif)

---

### Étape 7 — Stratégie Schema Registry

Recommander la stratégie de nommage des subjects (§4) :
- **`RecordNameStrategy`** si les schémas sont réutilisables entre topics
- **`TopicNameStrategy`** si un topic = un seul type d'événement
- **`TopicRecordNameStrategy`** si un topic contient plusieurs types d'événements

Rappeler : validation de compatibilité obligatoire en CI/CD, jamais d'auto-enregistrement en production.

---

### Étape 8 — Patterns EDA à appliquer (§7)

Évaluer si les patterns suivants s'appliquent au cas :

| Pattern | Appliquer si... |
|---------|----------------|
| **Outbox Pattern + CDC** | Le service fait une écriture DB ET publie sur Kafka → risque de double-write |
| **Dead Letter Queue** | Des consommateurs peuvent échouer à traiter l'événement → topic DLQ obligatoire |
| **Idempotence consommateur** | Livraison at-least-once → le consommateur doit gérer les doublons via `eventId` |

Pour chaque pattern applicable, décrire brièvement comment l'implémenter dans ce contexte.

---

### Étape 9 — Détection d'anti-patterns (§8)

Analyser le design proposé et signaler tout anti-pattern détecté :

| Anti-pattern à détecter | Signal d'alerte |
|------------------------|-----------------|
| **God Event** | Payload avec un champ `type` enum + données hétérogènes |
| **Anemic Event** | Payload vide ou avec uniquement un ID |
| **Chatty Events** | Événement décrivant un micro-changement interne non significatif |
| **Event Chaining profond** | Chaîne causale > 3 niveaux de `causationId` |
| **Schema sans version** | Modification cassante sans plan de dépréciation |
| **Clé de partition instable** | Clé susceptible de changer ou basée sur une donnée métier mutable |
| **Absence de tracing** | Ni `correlationId` ni `traceId` dans le design |
| **Topic fourre-tout** | Un topic pour plusieurs domaines ou agrégats non liés |

---

### Étape 10 — Génération du document de conception

1. Lis le template : `.claude/skills/eda-event-designer/assets/eda-design-template.md`
2. Remplis toutes les sections avec les décisions prises aux étapes précédentes
3. Nomme le fichier : `eda-design-{nom-event-kebab-case}.md`
4. Sauvegarde à la racine du projet

**Checklist finale avant sauvegarde :**
- [ ] Nom de l'événement au passé, PascalCase, format `[Domaine].[Entité].[Action]`
- [ ] Les 7 champs d'enveloppe sont présents
- [ ] `occurredAt` utilise `timestamp-millis` (pas `local-timestamp-*`)
- [ ] `causationId` et `traceId` sont en union nullable avec `null` en premier
- [ ] Choix Événement de notification / Événement métier documenté et justifié
- [ ] Nom du topic conforme à la convention `[env].[visibility].[topic-type].[domain].[entity]-by-[key]`
- [ ] Clé de partition identifiée et immuable
- [ ] Topic DLQ nommé
- [ ] Au moins un pattern EDA évalué
- [ ] Anti-patterns vérifiés
- [ ] Aucun anti-pattern silencieux dans le design

---

### Étape 11 — Présentation du résultat

Après génération, présente :
- Chemin du fichier généré
- Nom complet de l'événement validé
- Nom du topic Kafka (et DLQ)
- Choix Événement de notification / Événement métier et sa justification
- Patterns activés
- Anti-patterns détectés (le cas échéant)
- Sections `[À compléter]` restantes

Proposer de lancer le skill `avro-schema-generator` pour générer le fichier `.avsc`
correspondant si l'utilisateur le souhaite.

---

## Qualité attendue

- Chaque décision doit référencer explicitement la section de `eda_good_practice.md` qui la justifie
- Aucun champ de l'enveloppe ne doit être omis
- Le choix Événement de notification / Événement métier doit toujours être documenté, jamais implicite
- Un topic DLQ est toujours proposé
- Les anti-patterns sont vérifiés systématiquement, même si aucun n'est détecté
