# Bonnes pratiques — Écriture de schémas Apache Avro

> Sources : Apache Avro 1.12.0 Specification, Confluent Schema Registry Docs, Expedia Group Tech, Cloudurable 2025.

---

## 1. Types primitifs

| Type      | Description                                      | Taille            |
|-----------|--------------------------------------------------|-------------------|
| `null`    | Absence de valeur                                | 0 octet           |
| `boolean` | Valeur binaire                                   | 1 octet           |
| `int`     | Entier signé 32 bits                             | variable (zigzag) |
| `long`    | Entier signé 64 bits                             | variable (zigzag) |
| `float`   | IEEE 754 simple précision (32 bits)              | 4 octets          |
| `double`  | IEEE 754 double précision (64 bits)              | 8 octets          |
| `bytes`   | Séquence d'octets non signés 8 bits              | variable          |
| `string`  | Séquence de caractères Unicode (UTF-8)           | variable          |

**Règles clés :**
- Préférer `long` à `int` pour les identifiants et les timestamps (capacité 64 bits)
- **Ne jamais utiliser `float` ou `double` pour des montants monétaires** → utiliser le type logique `decimal`
- Préférer `string` à `bytes` pour du texte lisible (`bytes` = données binaires opaques)
- Le type `null` seul est rarement utile : il s'utilise presque toujours en union : `["null", "string"]`

---

## 2. Types logiques

Un type logique augmente un type primitif ou complexe d'un attribut `"logicalType"` qui précise la sémantique. **La sérialisation reste celle du type sous-jacent.**

> Règle fondamentale : `"logicalType"` est toujours une chaîne de caractères et doit toujours être présent.

### 2.1 `date` — date calendaire

- **Type sous-jacent :** `int`
- **Valeur :** nombre de jours depuis l'epoch Unix (1970-01-01, calendrier ISO)
- Représente uniquement une date, **sans heure ni fuseau horaire**

```json
{
  "name": "birthDate",
  "type": {
    "type": "int",
    "logicalType": "date"
  },
  "doc": "Date de naissance (jours depuis 1970-01-01)"
}
```

---

### 2.2 Types temporels — `time-millis` / `time-micros`

| Type logique   | Sous-type | Unité                                |
|----------------|-----------|--------------------------------------|
| `time-millis`  | `int`     | millisecondes depuis minuit          |
| `time-micros`  | `long`    | microsecondes depuis minuit          |

- Représente une **heure du jour uniquement**, sans date ni fuseau horaire
- Choisir `time-micros` si la précision microseconde est requise (ex: trading haute fréquence)

```json
{
  "name": "openingTime",
  "type": {
    "type": "int",
    "logicalType": "time-millis"
  },
  "doc": "Heure d'ouverture (ms depuis minuit, sans date ni fuseau)"
}
```

---

### 2.3 Types timestamp

| Type logique               | Sous-type | Unité | Fuseau horaire         |
|---------------------------|-----------|-------|------------------------|
| `timestamp-millis`         | `long`    | ms    | UTC (absolu)           |
| `timestamp-micros`         | `long`    | µs    | UTC (absolu)           |
| `timestamp-nanos`          | `long`    | ns    | UTC (absolu) — Avro 1.12 |
| `local-timestamp-millis`   | `long`    | ms    | Local (sans TZ)        |
| `local-timestamp-micros`   | `long`    | µs    | Local (sans TZ)        |
| `local-timestamp-nanos`    | `long`    | ns    | Local (sans TZ) — Avro 1.12 |

**Règles de choix :**
- **`timestamp-millis` : recommandé par défaut** pour tout événement Kafka (instant UTC absolu)
- `timestamp-micros` : si précision sous-milliseconde requise
- `local-timestamp-*` : **à éviter** sauf cas métier explicite — l'info de fuseau horaire est irrémédiablement perdue

> **Piège courant :** `timestamp-millis` (UTC absolu) ≠ `local-timestamp-millis` (sans fuseau). Les deux se sérialisent en `long` mais leur interprétation est radicalement différente.

```json
{
  "name": "createdAt",
  "type": {
    "type": "long",
    "logicalType": "timestamp-millis"
  },
  "doc": "Horodatage de création en ms depuis 1970-01-01T00:00:00Z (UTC)"
}
```

---

### 2.4 `decimal` — nombres à précision arbitraire

- **Type sous-jacent :** `bytes` (recommandé) ou `fixed`
- **Attributs :** `precision` (obligatoire), `scale` (optionnel, défaut = 0)
- **Usage :** montants monétaires, taux, mesures nécessitant une précision exacte

```json
{
  "name": "price",
  "type": {
    "type": "bytes",
    "logicalType": "decimal",
    "precision": 18,
    "scale": 6
  },
  "doc": "Prix unitaire en EUR, 6 décimales (ex: 1000.000000 = 1 000 EUR)"
}
```

> Dimensionner largement la `precision` — la réduire est un changement incompatible.

---

### 2.5 `uuid` — identifiant unique universel

- **Type sous-jacent :** `string`
- **Format :** conforme RFC-4122

```json
{
  "name": "correlationId",
  "type": {
    "type": "string",
    "logicalType": "uuid"
  },
  "doc": "UUID v4 conforme RFC-4122"
}
```

---

### 2.6 `duration` — durée

- **Type sous-jacent :** `fixed` de **exactement 12 octets**
- **Structure :** 3 entiers non signés 32 bits little-endian : `mois | jours | millisecondes`

```json
{
  "name": "contractDuration",
  "type": {
    "type": "fixed",
    "name": "Duration",
    "size": 12,
    "logicalType": "duration"
  },
  "doc": "Durée du contrat (mois, jours, ms en little-endian)"
}
```

> Pour une durée simple en secondes, préférer un `long` documenté — `duration` est utile uniquement si vous devez distinguer les mois des jours.

---

### Exemple complet — tous les types logiques

```json
{
  "type": "record",
  "name": "FinancialEvent",
  "namespace": "com.example.finance",
  "fields": [
    { "name": "id",        "type": {"type": "string", "logicalType": "uuid"} },
    { "name": "eventDate", "type": {"type": "int",    "logicalType": "date"} },
    { "name": "eventTime", "type": {"type": "int",    "logicalType": "time-millis"} },
    { "name": "createdAt", "type": {"type": "long",   "logicalType": "timestamp-millis"} },
    { "name": "amount",    "type": {"type": "bytes",  "logicalType": "decimal", "precision": 18, "scale": 6} }
  ]
}
```

---

## 3. Conventions de nommage

### Namespace

- Syntaxe : segments séparés par des points, style DNS inverse
- **Toujours en minuscules**
- Refléter l'architecture métier : `com.mycompany.domain.subdomain`

```json
{
  "type": "record",
  "name": "OrderCreated",
  "namespace": "com.mycompany.orders.events"
}
```

**Résolution du fullname :**
1. Si `name` contient un point → fullname complet (le `namespace` est ignoré)
2. Si `name` simple + `namespace` → fullname = `namespace.name`
3. Si `name` simple sans `namespace` → hérite du namespace du schema englobant

### Name (record, enum, fixed)

- Convention : **PascalCase**
- Regex obligatoire : `[A-Za-z_][A-Za-z0-9_]*`

```
OrderCreated ✓    customer_order ✗    customerOrder ✗
```

### Champs (fields)

- Convention : **camelCase**
- Noms descriptifs, orientés métier

```
firstName ✓    first_name ✗    FirstName ✗
```

### Symboles d'enum

- Convention : **SCREAMING_SNAKE_CASE**

```
ORDER_PENDING ✓    order_pending ✗    OrderPending ✗
```

### Attribut `doc`

Documenter **tous les champs** de façon systématique. Les frameworks de documentation (Confluent Control Center, générateurs IDL) s'appuient dessus.

```json
{
  "name": "amount",
  "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6},
  "doc": "Montant en EUR, precision=18 scale=6. Exemple: 1000.000000 = 1 000 EUR"
}
```

---

## 4. Nullabilité et valeurs par défaut

### Union nullable

```json
// Correct : null en premier, default null
{
  "name": "middleName",
  "type": ["null", "string"],
  "default": null,
  "doc": "Deuxième prénom (optionnel)"
}

// FAUX : default null mais string en premier
{
  "name": "middleName",
  "type": ["string", "null"],
  "default": null  // ERREUR : le default doit correspondre au premier type
}
```

> **Règle critique :** la valeur par défaut doit correspondre au **premier type** de l'union.

### Champ avec valeur par défaut non nulle

```json
{
  "name": "currency",
  "type": ["string", "null"],
  "default": "EUR",
  "doc": "Code devise ISO-4217 (EUR par défaut)"
}
```

### Tableau des valeurs par défaut

| Type Avro        | Format JSON du default      | Exemple               |
|------------------|-----------------------------|-----------------------|
| `null`           | `null`                      | `null`                |
| `boolean`        | booléen JSON                | `true`                |
| `int` / `long`   | entier JSON                 | `42`                  |
| `float` / `double` | nombre JSON               | `3.14`                |
| `string`         | chaîne JSON                 | `"EUR"`               |
| `bytes`          | chaîne JSON (code points)   | `"\u00FF"`            |
| `record`         | objet JSON                  | `{"name": "unknown"}` |
| `enum`           | chaîne JSON (symbole)       | `"PENDING"`           |
| `array`          | tableau JSON                | `[]`                  |
| `map`            | objet JSON                  | `{}`                  |
| union            | valeur du **1er type**      | `null` si `["null",...]` |

---

## 5. Évolution de schéma — compatibilité

### Modes de compatibilité Confluent Schema Registry

| Mode                    | Définition                                                        | Ordre d'upgrade conseillé       |
|-------------------------|-------------------------------------------------------------------|---------------------------------|
| `BACKWARD` (défaut)     | Nouveau schema lit les données de la version précédente (v-1)     | Consumers d'abord, puis producers |
| `BACKWARD_TRANSITIVE`   | Nouveau schema lit toutes les versions précédentes               | Consumers d'abord, puis producers |
| `FORWARD`               | Ancien schema lit les données du nouveau schema                   | Producers d'abord, puis consumers |
| `FORWARD_TRANSITIVE`    | Toutes les anciennes versions lisent le nouveau schema            | Producers d'abord, puis consumers |
| `FULL`                  | Backward ET Forward avec la version précédente                    | Ordre libre                     |
| `FULL_TRANSITIVE`       | Backward ET Forward avec toutes les versions                      | Ordre libre                     |
| `NONE`                  | Pas de vérification                                               | Upgrade simultané requis        |

**Recommandation :** `BACKWARD` au minimum, `FULL_TRANSITIVE` pour les schémas partagés entre équipes.

### Tableau des changements autorisés

| Changement                              | BACKWARD | FORWARD | FULL |
|-----------------------------------------|:--------:|:-------:|:----:|
| Ajouter un champ optionnel (avec default) | ✓       | ✓       | ✓    |
| Supprimer un champ optionnel (avec default) | ✓     | ✓       | ✓    |
| Ajouter un champ obligatoire (sans default) |        | ✓       |      |
| Supprimer un champ obligatoire (sans default) | ✓    |         |      |
| Élargir un type scalaire (int→long)     | ✓        | ✓       | ✓    |
| Renommer un champ (via alias)           | ✓        | ✓       | ✓    |

### Pattern d'évolution correct

```json
// Schema v1
{
  "type": "record",
  "name": "User",
  "fields": [
    {"name": "id",    "type": "long"},
    {"name": "email", "type": "string"}
  ]
}

// Schema v2 : ajout backward-compatible
{
  "type": "record",
  "name": "User",
  "fields": [
    {"name": "id",    "type": "long"},
    {"name": "email", "type": "string"},
    {"name": "phone", "type": ["null", "string"], "default": null,
     "doc": "Numéro de téléphone (optionnel, ajouté en v2)"}
  ]
}
```

### Renommage via aliases

```json
// Renommer un champ : ajouter un alias sur le nouveau nom
{
  "name": "phoneNumber",
  "type": ["null", "string"],
  "default": null,
  "aliases": ["phone"],
  "doc": "Numéro de téléphone (renommé depuis 'phone' en v2)"
}

// Renommer un record
{
  "type": "record",
  "name": "UserProfile",
  "aliases": ["User"],
  "namespace": "com.example.users"
}
```

---

## 6. Types complexes

### `record`

```json
{
  "type": "record",
  "name": "Address",
  "namespace": "com.example.common",
  "doc": "Adresse postale normalisée",
  "fields": [
    {"name": "street",     "type": "string",                    "doc": "Rue et numéro"},
    {"name": "city",       "type": "string",                    "doc": "Ville"},
    {"name": "postalCode", "type": "string",                    "doc": "Code postal"},
    {"name": "country",    "type": "string", "default": "FR",   "doc": "Code pays ISO 3166-1 alpha-2"}
  ]
}
```

Ne pas dupliquer la définition — référencer par fullname après la première déclaration :

```json
{
  "name": "shippingAddress",
  "type": "com.example.common.Address",
  "doc": "Adresse de livraison"
}
```

### `array`

```json
{
  "name": "tags",
  "type": {"type": "array", "items": "string"},
  "default": [],
  "doc": "Liste de tags associés à l'entité"
}
```

### `map`

Les clés sont **toujours des strings** en Avro.

```json
{
  "name": "metadata",
  "type": {"type": "map", "values": "string"},
  "default": {},
  "doc": "Métadonnées libres (clés string, valeurs string)"
}
```

> Utiliser **map** pour des paires clé/valeur dynamiques, **record** quand la structure est fixe.

### `enum`

```json
{
  "type": "enum",
  "name": "OrderStatus",
  "namespace": "com.example.orders",
  "doc": "Statuts possibles d'une commande",
  "symbols": ["PENDING", "CONFIRMED", "SHIPPED", "DELIVERED", "CANCELLED", "UNKNOWN"],
  "default": "UNKNOWN"
}
```

> **Toujours ajouter un `default` de symbole (Avro >= 1.9)** — protège les consommateurs face à un nouveau symbole inconnu.

### `union`

```json
// Nullable standard
{"name": "middleName", "type": ["null", "string"], "default": null}

// Union polymorphe (Event Sourcing)
{
  "name": "payload",
  "type": [
    "com.example.events.OrderCreated",
    "com.example.events.OrderShipped",
    "com.example.events.OrderCancelled"
  ]
}
```

Contraintes :
- Pas deux schemas du même type primitif dans une union
- Pas d'union imbriquée dans une union

---

## 7. Pièges courants à éviter

| Piège | Problème | Solution |
|-------|----------|----------|
| `float`/`double` pour des montants | Perte de précision en virgule flottante | Utiliser `decimal` (`bytes` + `logicalType`) |
| `enum` sans `default` de symbole | Erreur chez le consommateur si un nouveau symbole arrive | Ajouter un symbole catch-all + `"default": "UNKNOWN"` |
| `["string", "null"]` avec `default: null` | Le default ne correspond pas au premier type → erreur | Toujours mettre `null` en premier : `["null", "string"]` |
| Supprimer un champ sans default | Rupture backward compatibility | Ajouter un default avant de supprimer |
| Renommer sans alias | Incompatibilité totale avec Schema Registry | Toujours passer par `"aliases"` |
| `timestamp-millis` vs `local-timestamp-millis` | Même type de base (`long`), sémantique radicalement différente | Toujours `timestamp-millis` pour les events Kafka |
| `precision` sous-dimensionnée sur `decimal` | Perte silencieuse de données | Dimensionner large (ex: `precision: 36, scale: 18`) |
| Plugin Maven qui injecte `avro.java.string` | Schema Registry le traite comme différent | Configurer `avro.remove.java.properties=true` |
| Map avec clés non-string | Non supporté par Avro | Convertir les clés en string ou utiliser un record |

---

## 8. Recommandations Kafka + Confluent Schema Registry

### Format wire Confluent

Chaque message Kafka est encodé :
```
[0x00 magic byte] [4 octets big-endian : schema ID] [données Avro binaires]
```

Le schema n'est pas inclus dans le message — seul l'ID est transmis. Le consommateur récupère le schema depuis le registre.

### Stratégies de nommage des subjects

| Stratégie                | Format                        | Avantage                      | Inconvénient                       |
|--------------------------|-------------------------------|-------------------------------|-------------------------------------|
| `TopicNameStrategy` (défaut) | `{topic}-key` / `{topic}-value` | Simple, 1 type par topic  | 1 seul type logique par topic       |
| `RecordNameStrategy`     | `{namespace}.{name}`          | Multi-types par topic possible | Incompatible ksqlDB/Flink          |
| `TopicRecordNameStrategy`| `{topic}-{namespace}.{name}`  | Multi-types + isolation topic  | Governance complexe                |

**Recommandation :** `TopicNameStrategy` (défaut) + **schema references** pour les patterns multi-types.

### Ne jamais auto-enregistrer en production

```java
// PRODUCTION : désactiver l'auto-registration
props.put("auto.register.schemas", "false");
props.put("use.latest.version", "true");
```

Les schémas sont versionnés dans Git, validés par CI/CD, puis enregistrés par le pipeline de déploiement — **jamais par l'application elle-même**.

### Validation CI/CD

```bash
# Vérifier la compatibilité avant de pousser un nouveau schema
curl -X POST -H "Content-Type: application/vnd.schemaregistry.v1+json" \
  --data '{"schema": "<schema_json_escape>"}' \
  http://schema-registry:8081/compatibility/subjects/my-topic-value/versions/latest

# Réponse attendue si compatible :
{"is_compatible": true}
```

### Structure minimale recommandée pour un événement Kafka

```json
{
  "type": "record",
  "name": "OrderCreated",
  "namespace": "com.example.orders.events",
  "doc": "Événement émis lors de la création d'une commande",
  "fields": [
    {
      "name": "eventId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant unique de l'événement (UUID v4)"
    },
    {
      "name": "occurredAt",
      "type": {"type": "long", "logicalType": "timestamp-millis"},
      "doc": "Horodatage de l'événement en ms UTC"
    },
    {
      "name": "version",
      "type": "int",
      "default": 1,
      "doc": "Version du schéma de l'événement"
    },
    {
      "name": "orderId",
      "type": "string",
      "doc": "Identifiant de la commande"
    },
    {
      "name": "totalAmount",
      "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6},
      "doc": "Montant total en EUR (decimal precision=18, scale=6)"
    },
    {
      "name": "currency",
      "type": ["string", "null"],
      "default": "EUR",
      "doc": "Code devise ISO-4217 (défaut EUR)"
    }
  ]
}
```

---

## Synthèse — Les 10 règles d'or

1. **Nullable = union avec `null` en premier + `"default": null` explicite**
2. **Toujours un `default` pour tout champ susceptible d'évoluer**
3. **Jamais `float`/`double` pour des montants → utiliser `decimal`**
4. **Toujours un `default` de symbole sur les enums (Avro >= 1.9)**
5. **Namespace en minuscules (DNS inverse) ; Name en PascalCase ; fields en camelCase ; enums en SCREAMING_SNAKE_CASE**
6. **Ne jamais supprimer un champ obligatoire sans passer par une version intermédiaire avec default**
7. **Renommer = alias, jamais un changement brutal de `name`**
8. **En production avec Schema Registry : `auto.register.schemas=false`**
9. **Privilégier `BACKWARD` ou `FULL_TRANSITIVE` comme mode de compatibilité**
10. **Documenter chaque champ avec `doc` — c'est un contrat inter-équipes**

---

## Sources

- [Apache Avro 1.12.0 Specification](https://avro.apache.org/docs/1.12.0/specification/)
- [Apache Avro 1.11.1 Specification](https://avro.apache.org/docs/1.11.1/specification/)
- [Confluent Schema Registry Best Practices](https://www.confluent.io/blog/best-practices-for-confluent-schema-registry/)
- [Confluent Schema Evolution & Compatibility](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html)
- [Confluent Avro SerDes Documentation](https://docs.confluent.io/platform/current/schema-registry/fundamentals/serdes-develop/serdes-avro.html)
- [Safety Considerations for Avro Enums — Expedia Group Tech](https://medium.com/expedia-group-tech/safety-considerations-when-using-enums-in-avro-schemas-82e18baaa081)
- [Apache Avro 2025 Guide — Cloudurable](https://cloudurable.com/blog/avro-2025/)
