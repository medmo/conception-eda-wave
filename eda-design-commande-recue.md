# Conception EDA — CommandeRecue

> Généré par le skill `eda-event-designer` — conforme aux bonnes pratiques `eda_good_practice.md`

---

## 1. Identification de l'événement

| Propriété        | Valeur |
|-----------------|--------|
| **Nom complet** | `com.commande.events.CommandeRecue` |
| **Entité**      | `Commande` |
| **Action**      | `Recue` — une commande a été réceptionnée par le système |
| **Description** | Un client a soumis une commande via l'API et ORDER-SERVICE l'a enregistrée avec succès. |
| **Émetteur**    | `order-service` |

---

## 2. Enveloppe standard

Champs obligatoires présents dans **tous** les événements du domaine (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                              | Valeur / Exemple |
|----------------|--------------------------------------------------------|-----------------|
| `eventId`       | `{"type":"string","logicalType":"uuid"}`               | UUID v4 généré à l'émission |
| `occurredAt`    | `{"type":"long","logicalType":"timestamp-millis"}`     | Epoch ms UTC au moment de la réception |
| `source`        | `string`                                               | `//order-service` |
| `type`          | `string`                                               | `com.commande.events.CommandeRecue` |
| `correlationId` | `{"type":"string","logicalType":"uuid"}`               | Propagé depuis la requête HTTP entrante |
| `causationId`   | `["null", {"type":"string","logicalType":"uuid"}]`     | `null` — événement racine de la chaîne |
| `traceId`       | `["null","string"]`                                    | Span OpenTelemetry propagé depuis le client |

---

## 3. Stratégie de payload — Événement de notification vs Événement métier

**Choix retenu :** Événement métier

**Justification :** Le contexte impose une communication **exclusivement asynchrone** entre les services (point d'attention #1 du contexte métier). PAYMENT-SERVICE a besoin du montant total, de la devise et de l'identifiant client pour créer une session de paiement chez le PSP. Rappeler l'API d'ORDER-SERVICE introduirait un couplage synchrone contraire à l'architecture choisie et un risque de perte de données si ORDER-SERVICE est temporairement indisponible.

### Champs du payload

| Champ | Type sémantique | Type Avro | Obligatoire | Valeur par défaut | Description |
|-------|----------------|-----------|:-----------:|:-----------------:|-------------|
| `orderId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant unique de la commande |
| `customerId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant du client qui a passé la commande |
| `totalAmount` | Montant | `{"type":"bytes","logicalType":"decimal","precision":18,"scale":6}` | ✅ | — | Montant total de la commande |
| `currency` | Texte (ISO 4217) | `string` | ✅ | — | Code devise ISO 4217 (ex: EUR, USD) |
| `itemCount` | Numérique | `int` | ✅ | — | Nombre de lignes de produit dans la commande |
| `customerEmail` | Texte | `["null","string"]` | ❌ | `null` | Email du client pour les notifications (nullable si non disponible à ce stade) |

---

## 4. Schéma Avro complet

```json
{
  "type": "record",
  "name": "CommandeRecue",
  "namespace": "com.commande.events",
  "doc": "Événement émis lorsqu'un client soumet une commande et qu'ORDER-SERVICE l'enregistre avec succès.",
  "fields": [

    {"name": "eventId", "type": {"type": "string", "logicalType": "uuid"}, "doc": "Identifiant unique de l'événement (UUID v4)"},
    {"name": "occurredAt", "type": {"type": "long", "logicalType": "timestamp-millis"}, "doc": "Horodatage de l'événement en ms depuis 1970-01-01T00:00:00Z (UTC)"},
    {"name": "source", "type": "string", "doc": "Service émetteur au format URI, ex: //order-service"},
    {"name": "type", "type": "string", "doc": "Type sémantique de l'événement: com.commande.events.CommandeRecue"},
    {"name": "correlationId", "type": {"type": "string", "logicalType": "uuid"}, "doc": "ID de corrélation pour relier les événements d'une même chaîne de traitement"},
    {"name": "causationId", "type": ["null", {"type": "string", "logicalType": "uuid"}], "default": null, "doc": "ID de l'événement ou commande qui a causé celui-ci (nullable)"},
    {"name": "traceId", "type": ["null", "string"], "default": null, "doc": "ID de trace distribué OpenTelemetry (nullable)"},

    {"name": "orderId", "type": {"type": "string", "logicalType": "uuid"}, "doc": "Identifiant unique de la commande"},
    {"name": "customerId", "type": {"type": "string", "logicalType": "uuid"}, "doc": "Identifiant du client qui a passé la commande"},
    {"name": "totalAmount", "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6}, "doc": "Montant total de la commande"},
    {"name": "currency", "type": "string", "doc": "Code devise ISO 4217 (ex: EUR, USD)"},
    {"name": "itemCount", "type": "int", "doc": "Nombre de lignes de produit dans la commande"},
    {"name": "customerEmail", "type": ["null", "string"], "default": null, "doc": "Email du client pour les notifications (nullable si non disponible à ce stade)"}
  ]
}
```

---

## 5. Topic Kafka

| Propriété             | Valeur |
|----------------------|--------|
| **Nom du topic**      | `{env}.internal.event.commande.commande-by-orderId` |
| **Exemple prod**      | `prod.internal.event.commande.commande-by-orderId` |
| **Exemple dev**       | `dev.internal.event.commande.commande-by-orderId` |
| **Topic DLQ**         | `{env}.internal.event.commande.commande-by-orderId.dlq` |
| **Clé de partition**  | `orderId` — identifiant de l'agrégat Commande |
| **Risque hot partition** | Non — chaque commande a un UUID unique, distribution uniforme garantie |

### Justification de la clé de partition

`orderId` est l'identifiant de l'agrégat Commande. Tous les événements relatifs à une même commande (reçue, confirmée, annulée, expirée) doivent être traités dans l'ordre → la clé de partition doit être `orderId`. Étant un UUID v4, la distribution est naturellement uniforme et le risque de hot partition est inexistant.

### Justification de la visibilité `internal`

L'événement est consommé par PAYMENT-SERVICE et NOTIFICATION-SERVICE, qui sont des services internes à la plateforme. Pas d'exposition à des consommateurs externes.

---

## 6. Stratégie Schema Registry

| Propriété                   | Valeur |
|----------------------------|--------|
| **Subject Naming Strategy** | `RecordNameStrategy` |
| **Subject name**            | `com.commande.events.CommandeRecue` |
| **Mode de compatibilité**   | `FULL` |
| **Auto-registration prod**  | Désactivé — enregistrement via CI/CD uniquement |

**Justification de la stratégie :**
`RecordNameStrategy` car le schéma `CommandeRecue` est identifié par son nom complet (`com.commande.events.CommandeRecue`) indépendamment du topic. Cela permet la réutilisation du schéma si l'événement devait être publié sur un autre topic à l'avenir (§4 de `eda_good_practice.md`).

---

## 7. Patterns EDA appliqués

### Outbox Pattern + CDC

- **Applicable :** Oui
- **Justification :** ORDER-SERVICE persiste la commande en base de données ET publie l'événement sur Kafka. Sans Outbox Pattern, un crash entre les deux opérations causerait une incohérence (commande enregistrée mais événement non publié, ou inversement).
- **Implémentation :** Table `outbox` dans la DB d'ORDER-SERVICE → Debezium CDC → topic Kafka. La transaction DB inclut l'écriture de la commande ET l'insertion dans la table outbox.

### Dead Letter Queue (DLQ)

- **Topic DLQ :** `{env}.internal.event.commande.commande-by-orderId.dlq`
- **Déclenchement :** Après 3 tentatives échouées avec backoff exponentiel
- **Enrichissement DLQ :** cause d'erreur, nombre de tentatives, timestamp de rejet, `orderId` en clé pour corrélation

### Idempotence des consommateurs

- **Stratégie :** Vérification de `eventId` avant traitement
- **PAYMENT-SERVICE :** Table `inbox` en base de données — avant de créer une session de paiement, vérifie que `eventId` n'a pas déjà été traité. Cohérent avec la clé d'idempotence déjà imposée par la règle métier du paiement.
- **NOTIFICATION-SERVICE :** Cache Redis avec TTL de 7 jours sur `eventId` — évite l'envoi de doublons au client.

---

## 8. Observabilité

| Mécanisme           | Détail |
|--------------------|--------|
| **Tracing distribué** | `traceId` propagé dans le payload ET dans les headers Kafka (`traceparent`) |
| **Corrélation**       | `correlationId` propagé dans toute la chaîne causale (commande → paiement → notification) |
| **Instrumentation**   | OpenTelemetry — un span par message produit (ORDER-SERVICE) et consommé (PAYMENT-SERVICE, NOTIFICATION-SERVICE) |
| **Consumer lag**      | Alerte si lag > 1000 messages (à ajuster selon le volume attendu) |
| **Catalogue**         | Référencer dans AsyncAPI / Confluent Schema Registry UI |

---

## 9. Anti-patterns — Vérification

| Anti-pattern              | Statut | Commentaire |
|--------------------------|:------:|-------------|
| Événement mutable         | ✅ OK  | L'événement est immuable — corrections via nouvel événement |
| God Event                 | ✅ OK  | Un seul fait métier (réception de commande), payload ciblé |
| Anemic Event              | ✅ OK  | Payload contient 6 champs métier exploitables par les consommateurs |
| Chatty Events             | ✅ OK  | La réception d'une commande est un fait métier significatif qui déclenche le flux de paiement |
| Event Chaining profond    | ✅ OK  | `CommandeRecue` est l'événement racine (causationId = null), chaîne attendue : CommandeRecue → PaiementInitie → NotificationEnvoyee (3 niveaux max) |
| Schema sans version       | ✅ OK  | Compatibilité FULL configurée dans Schema Registry |
| Clé de partition instable | ✅ OK  | `orderId` est un UUID immuable assigné à la création |
| Absence de tracing        | ✅ OK  | `correlationId` + `traceId` présents dans l'enveloppe |
| Topic fourre-tout         | ✅ OK  | Topic dédié au domaine `commande`, agrégat `Commande` uniquement |

---

## 10. Stratégie de versioning

| Scénario de changement       | Stratégie retenue |
|-----------------------------|-------------------|
| Ajout d'un champ optionnel   | Évolution Avro avec `default` — pas de nouveau type |
| Suppression d'un champ       | Évolution Avro avec `default` existant — pas de nouveau type |
| Restructuration du payload   | Nouveau type `CommandeRecueV2` + dépréciation progressive sur 90 jours |
| Changement de sémantique     | Nouveau type avec nom distinct |

---

## 11. Checklist de validation finale

- [x] Nom de l'événement au **passé**, **PascalCase**, format `com.commande.events.CommandeRecue`
- [x] Les **7 champs d'enveloppe** sont présents
- [x] `occurredAt` utilise `timestamp-millis` (UTC absolu, jamais `local-timestamp-*`)
- [x] `causationId` et `traceId` sont en union `["null", ...]` avec `null` en premier
- [x] Choix **Événement métier documenté** et justifié (architecture full async)
- [x] Nom du topic conforme : `{env}.internal.event.commande.commande-by-orderId`
- [x] **Clé de partition immuable** : `orderId` (UUID v4)
- [x] **Topic DLQ** nommé : `{env}.internal.event.commande.commande-by-orderId.dlq`
- [x] Patterns EDA évalués : Outbox ✅, DLQ ✅, Idempotence ✅
- [x] Anti-patterns vérifiés : aucun détecté
- [x] Chaque champ du payload a un attribut `"doc"`
- [x] Aucun `float`/`double` pour des valeurs monétaires — `decimal` utilisé pour `totalAmount`
- [x] Mode de compatibilité Schema Registry configuré : `FULL`

---

## Sources appliquées

- §1 Structure d'un événement — `eda_good_practice.md`
- §2 Nomenclature — `eda_good_practice.md`
- §3 Schémas Avro — `eda_good_practice.md`
- §4 Schema Registry — `eda_good_practice.md`
- §5 Versioning — `eda_good_practice.md`
- §6 Topics Kafka — `eda_good_practice.md`
- §7 Patterns EDA — `eda_good_practice.md`
- §8 Anti-patterns — `eda_good_practice.md`
- §9 Observabilité — `eda_good_practice.md`
