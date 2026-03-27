# EDA Good Practices — Référence canonique

Ce fichier fait autorité sur toutes les décisions de conception EDA dans ce projet.
Il est lu par tous les skills du pipeline (domain-context-analyser, eda-event-designer, avro-schema-generator).

---

## §1 — Enveloppe standard des événements

Tout événement doit commencer par les 7 champs d'enveloppe suivants, dans cet ordre, avant tout champ métier :

| Champ         | Type Avro                                              | Obligatoire | Notes |
|---------------|--------------------------------------------------------|-------------|-------|
| `eventId`     | `{"type": "string", "logicalType": "uuid"}`            | Oui         | UUID v4, unique par occurrence d'événement |
| `occurredAt`  | `{"type": "long", "logicalType": "timestamp-millis"}`  | Oui         | Epoch millisecondes UTC — ne jamais utiliser local-timestamp-* |
| `source`      | `"string"`                                             | Oui         | URI du service émetteur, ex: `//paiement-service` |
| `type`        | `"string"`                                             | Oui         | Nom complet de l'événement, ex: `com.paiement.events.PaiementAccepte` |
| `correlationId` | `{"type": "string", "logicalType": "uuid"}`          | Oui         | Relie tous les événements d'une même chaîne de traitement |
| `causationId` | `["null", {"type": "string", "logicalType": "uuid"}]`, default null | Oui | ID de l'événement ou commande déclencheur |
| `traceId`     | `["null", "string"]`, default null                     | Oui         | ID OpenTelemetry pour le tracing distribué |

### Stratégie : Événement de notification vs Événement métier

- **Événement de notification (défaut)** : contient uniquement les identifiants et les données clés. Le consommateur rappelle l'API source pour les détails complets. Favorise le découplage.
- **Événement métier (exception)** : contient toutes les données nécessaires au consommateur, sans rappel API. A utiliser uniquement si :
  - Le consommateur ne peut pas rappeler l'API (event sourcing, synchronisation inter-domaines)
  - Un appel API supplémentaire créerait un couplage fort ou un risque de perte de données

Le choix doit toujours être documenté et justifié dans le document de conception.

---

## §2 — Nommage des événements

### Format obligatoire

```
com.{domaine}.events.{EntiteAction}
```

- `{domaine}` : nom du domaine en minuscules (ex: `paiement`, `commande`, `formation`)
- `{EntiteAction}` : PascalCase, verbe au passé, ex: `PaiementAccepte`, `CommandeValidee`

### Règles

- **Temps passé** : l'événement décrit un fait accompli (`PaiementAccepte`, pas `AccepterPaiement`)
- **PascalCase** pour la partie action
- **Spécifique** : un nom par sémantique métier (refuser les noms génériques comme `PaiementEvent`)
- **Pas de métadonnées techniques** dans le nom (pas de version, partition, consommateur)
- **Pas de redondance** : ne pas répéter le domaine dans l'entité si déjà dans le namespace

### Critères EDA de validation

Un événement candidat est valide si et seulement si :
1. Il représente un **fait passé** (quelque chose qui s'est produit)
2. Il est **pertinent pour un consommateur externe** (autre domaine ou service)
3. Il respecte le principe de **responsabilité unique** (un seul fait métier par événement)
4. Son **nommage est conforme** aux règles ci-dessus

---

## §3 — Enveloppe et payload

### Nullabilité

- Champ optionnel : union `["null", <type>]`, `null` toujours en premier, `"default": null`
- Champ obligatoire : type direct, sans union

### Documentation

- Tout champ Avro doit avoir un attribut `"doc"` non vide
- Le `"doc"` du record doit décrire l'événement en une phrase claire

---

## §4 — Types Avro recommandés

| Type sémantique          | Type Avro recommandé |
|--------------------------|----------------------|
| Identifiant UUID         | `{"type": "string", "logicalType": "uuid"}` |
| Horodatage / instant UTC | `{"type": "long", "logicalType": "timestamp-millis"}` |
| Date calendaire          | `{"type": "int", "logicalType": "date"}` |
| Montant / valeur exacte  | `{"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6}` |
| Identifiant numérique    | `"long"` |
| Texte / code             | `"string"` |
| Booléen / flag           | `"boolean"` |
| Statut / enum            | `enum` avec `"default": "UNKNOWN"` |

### Interdictions absolues

- **Interdire `float` et `double`** pour tout montant ou valeur financière — utiliser `decimal`
- **Interdire `local-timestamp-*`** — utiliser uniquement `timestamp-millis` (UTC)

### Schema Registry

- Stratégie de nommage des subjects : **`RecordNameStrategy`** (schémas réutilisables entre topics)
- Compatibilité : mode **`FULL`**
- Auto-enregistrement : **désactivé en production**
- Validation de compatibilité obligatoire en CI/CD avant tout déploiement

---

## §5 — Enum Avro

- Tout type `enum` doit inclure le symbole `UNKNOWN` comme valeur par défaut (`"default": "UNKNOWN"`)
- Permet la compatibilité forward lors de l'ajout de nouvelles valeurs

---

## §6 — Nommage des topics Kafka

### Convention

```
{env}.{visibility}.{topic-type}.{domain}.{entity}-by-{key}
```

| Composante    | Valeurs possibles                             | Notes |
|---------------|-----------------------------------------------|-------|
| `env`         | `dev`, `qa`, `uat`, `prod`                    | Environnement cible |
| `visibility`  | `private`, `internal`, `shared`, `external`   | Périmètre de consommation |
| `topic-type`  | `event`                                       | Toujours `event` pour les événements de domaine |
| `domain`      | Nom du domaine en minuscules                  | Ex: `paiement`, `commande` |
| `entity`      | Nom de l'entité en minuscules                 | Ex: `paiement`, `commande` |
| `key`         | Identifiant de l'agrégat                      | Clé de partitionnement |

### Règles

- Tout en **minuscules**
- Séparateurs : `.` entre composantes, `-` dans les noms composés
- Ne pas inclure le nom du producteur ou du consommateur
- Toujours proposer un topic **DLQ** associé : `{topic-name}.dlq`

### Visibilité

| Visibilité  | Signification |
|-------------|---------------|
| `private`   | Consommé uniquement par le service émetteur |
| `internal`  | Consommé par d'autres services internes de la plateforme |
| `shared`    | Consommé par des domaines partenaires (accord explicite requis) |
| `external`  | Exposé à des consommateurs extérieurs à la plateforme |

### Clé de partition

- Clé = identifiant de l'agrégat (garantit l'ordre pour une entité donnée)
- Doit être **immuable** — ne jamais changer après mise en production
- Signaler tout risque de hot partition (agrégat très actif)

---

## §7 — Patterns EDA à appliquer

| Pattern                    | Appliquer si... |
|----------------------------|-----------------|
| **Outbox Pattern + CDC**   | Le service fait une écriture DB ET publie sur Kafka — risque de double-write |
| **Dead Letter Queue**      | Des consommateurs peuvent échouer à traiter l'événement |
| **Idempotence consommateur** | Livraison at-least-once — le consommateur doit gérer les doublons via `eventId` |

---

## §8 — Anti-patterns à détecter

| Anti-pattern              | Signal d'alerte |
|---------------------------|-----------------|
| **God Event**             | Payload avec un champ `type` enum + données hétérogènes |
| **Anemic Event**          | Payload vide ou contenant uniquement un ID |
| **Chatty Events**         | Événement décrivant un micro-changement interne non significatif |
| **Event Chaining profond** | Chaîne causale > 3 niveaux de `causationId` |
| **Schema sans version**   | Modification cassante sans plan de dépréciation |
| **Clé de partition instable** | Clé susceptible de changer ou basée sur une donnée métier mutable |
| **Absence de tracing**    | Ni `correlationId` ni `traceId` dans le design |
| **Topic fourre-tout**     | Un topic pour plusieurs domaines ou agrégats non liés |
