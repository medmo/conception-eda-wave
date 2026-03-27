# Conception EDA — ActiviteCreee

> Généré par le skill `eda-event-designer` — conforme aux bonnes pratiques `eda_good_practice.md`

---

## 1. Identification de l'événement

| Propriété        | Valeur |
|-----------------|--------|
| **Nom complet** | `fr.ft.gaec.events.ActiviteCreee` |
| **Entité**      | `Activite` |
| **Action**      | `Créée — une activité a été enregistrée avec succès dans le système` |
| **Description** | Émis lorsqu'une nouvelle activité a été créée avec son identifiant, sa date de début et sa date de fin. |
| **Émetteur**    | `//gaec-service` |

---

## 2. Enveloppe standard

Champs obligatoires présents dans **tous** les événements du domaine (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                              | Valeur / Exemple |
|----------------|--------------------------------------------------------|-----------------|
| `eventId`       | `{"type":"string","logicalType":"uuid"}`               | UUID v4 généré à l'émission |
| `occurredAt`    | `{"type":"long","logicalType":"timestamp-millis"}`     | Epoch ms UTC au moment de l'occurrence |
| `source`        | `string`                                               | `//gaec-service` |
| `type`          | `string`                                               | `fr.ft.gaec.events.ActiviteCreee` |
| `correlationId` | `{"type":"string","logicalType":"uuid"}`               | Propagé depuis la requête entrante |
| `causationId`   | `["null", {"type":"string","logicalType":"uuid"}]`     | ID de la commande ou requête déclencheuse (nullable) |
| `traceId`       | `["null","string"]`                                    | Span OpenTelemetry propagé (nullable) |

---

## 3. Stratégie de payload — Événement de notification vs Événement métier

**Choix retenu :** Événement métier

**Justification :** Le consommateur principal est le lac de données, un système analytique qui ingère les événements dans des pipelines de traitement en batch ou en streaming. Ce type de consommateur ne peut pas rappeler une API pour récupérer les détails de l'activité — il n'a pas de lien direct avec le service source et fonctionne de manière découplée. Transporter les données complètes de l'activité (identifiant, date de début, date de fin) dans l'événement évite tout couplage opérationnel avec le service émetteur et garantit que le lac de données dispose de toutes les informations nécessaires à l'instant de la consommation, y compris en cas de rejeu. (§1 de `eda_good_practice.md`)

### Champs du payload

| Champ | Type sémantique | Type Avro | Obligatoire | Valeur par défaut | Description |
|-------|----------------|-----------|:-----------:|:-----------------:|-------------|
| `activiteId` | Identifiant UUID | `{"type":"string","logicalType":"uuid"}` | Oui | — | Identifiant unique de l'activité, fourni par le service émetteur |
| `dateDebut` | Date calendaire | `{"type":"int","logicalType":"date"}` | Oui | — | Date de début de l'activité (UTC, format ISO 8601 calendaire) |
| `dateFin` | Date calendaire | `{"type":"int","logicalType":"date"}` | Oui | — | Date de fin de l'activité (UTC, format ISO 8601 calendaire) |

---

## 4. Schéma Avro complet

```json
{
  "type": "record",
  "name": "ActiviteCreee",
  "namespace": "fr.ft.gaec.events",
  "doc": "Émis lorsqu'une nouvelle activité a été créée avec succès dans le domaine gestion des activités.",
  "fields": [

    // ── Enveloppe ──────────────────────────────────────────────────────────
    {
      "name": "eventId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant unique de l'occurrence de cet événement (UUID v4)"
    },
    {
      "name": "occurredAt",
      "type": {"type": "long", "logicalType": "timestamp-millis"},
      "doc": "Horodatage de l'événement en millisecondes depuis 1970-01-01T00:00:00Z (UTC)"
    },
    {
      "name": "source",
      "type": "string",
      "doc": "Service émetteur au format URI, ex: //gaec-service"
    },
    {
      "name": "type",
      "type": "string",
      "doc": "Type sémantique complet de l'événement, ex: fr.ft.gaec.events.ActiviteCreee"
    },
    {
      "name": "correlationId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant de corrélation pour relier tous les événements d'une même chaîne de traitement"
    },
    {
      "name": "causationId",
      "type": ["null", {"type": "string", "logicalType": "uuid"}],
      "default": null,
      "doc": "Identifiant de l'événement ou de la commande qui a causé cet événement (nullable)"
    },
    {
      "name": "traceId",
      "type": ["null", "string"],
      "default": null,
      "doc": "Identifiant de trace distribué OpenTelemetry (nullable)"
    },

    // ── Payload métier ─────────────────────────────────────────────────────
    {
      "name": "activiteId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant unique de l'activité créée, fourni par le service émetteur"
    },
    {
      "name": "dateDebut",
      "type": {"type": "int", "logicalType": "date"},
      "doc": "Date de début de l'activité, exprimée en nombre de jours depuis 1970-01-01 (UTC)"
    },
    {
      "name": "dateFin",
      "type": {"type": "int", "logicalType": "date"},
      "doc": "Date de fin de l'activité, exprimée en nombre de jours depuis 1970-01-01 (UTC)"
    }

  ]
}
```

---

## 5. Topic Kafka

| Propriété             | Valeur |
|----------------------|--------|
| **Nom du topic**      | `{env}.internal.event.gaec.activite-by-activiteId` |
| **Exemple prod**      | `prod.internal.event.gaec.activite-by-activiteId` |
| **Exemple dev**       | `dev.internal.event.gaec.activite-by-activiteId` |
| **Topic DLQ**         | `{env}.internal.event.gaec.activite-by-activiteId.dlq` |
| **Clé de partition**  | `activiteId` — identifiant immuable de l'activité, garantit l'ordre des événements pour une activité donnée |
| **Risque hot partition** | Non — chaque activité possède un identifiant UUID unique ; la distribution est naturellement uniforme |

### Justification de la clé de partition

Tous les événements relatifs à une même activité doivent être traités dans l'ordre d'émission. L'`activiteId` est un UUID v4 fourni à la création — il est immuable et ne changera jamais. Cette clé garantit l'ordre pour une entité donnée tout en assurant une distribution uniforme des partitions grâce à la nature aléatoire des UUID. (§6 de `eda_good_practice.md`)

La visibilité `internal` a été retenue car le lac de données est un consommateur interne à la plateforme. Si d'autres consommateurs externes devaient s'abonner à l'avenir, la visibilité devrait être réévaluée vers `shared`.

---

## 6. Stratégie Schema Registry

| Propriété                   | Valeur |
|----------------------------|--------|
| **Subject Naming Strategy** | `RecordNameStrategy` |
| **Subject name**            | `fr.ft.gaec.events.ActiviteCreee` |
| **Mode de compatibilité**   | `FULL` |
| **Auto-registration prod**  | Désactivé — enregistrement via CI/CD uniquement |

**Justification de la stratégie :**
`RecordNameStrategy` est retenu car le schéma `ActiviteCreee` est identifié par son nom de record pleinement qualifié (`fr.ft.gaec.events.ActiviteCreee`), indépendamment du topic sur lequel il est publié. Cela permet de réutiliser le schéma dans d'autres contextes (replay, migration de topic) sans le lier à un topic spécifique. Le mode `FULL` garantit la compatibilité dans les deux sens (lecture des anciens messages par les nouveaux consommateurs et vice-versa). (§4 de `eda_good_practice.md`)

---

## 7. Patterns EDA appliqués

### Outbox Pattern + CDC

- **Applicable :** Oui
- **Justification :** Le service `gaec-service` persiste l'activité en base de données ET publie l'événement sur Kafka. Sans précaution, une panne entre les deux opérations peut conduire à une perte d'événement (double-write). L'Outbox Pattern élimine ce risque.
- **Implémentation :** À la création de l'activité, le service écrit atomiquement l'entité ET l'événement sérialisé dans une table `outbox`. Un connecteur Debezium (CDC) lit le journal de transaction de la base et publie l'événement sur le topic Kafka de manière garantie. (§7 de `eda_good_practice.md`)

### Dead Letter Queue (DLQ)

- **Topic DLQ :** `{env}.internal.event.gaec.activite-by-activiteId.dlq`
- **Déclenchement :** Après 3 tentatives de traitement échouées côté consommateur (lac de données)
- **Enrichissement DLQ :** cause d'erreur, nombre de tentatives, timestamp de rejet, `eventId` original pour corrélation et rejeu

### Idempotence des consommateurs

- **Stratégie :** Le consommateur (lac de données) vérifie la présence de l'`eventId` dans son registre avant d'insérer l'activité. Si l'`eventId` est déjà connu, le message est ignoré sans erreur.
- **Stockage du registre d'`eventId` traités :** Table `inbox` dans le référentiel analytique, ou cache distribué (Redis) avec TTL adapté à la fenêtre de rejeu.
- **Mutations métier idempotentes :** L'insertion de l'activité dans le lac peut être réalisée via un `UPSERT` sur `activiteId`, ce qui rend l'opération naturellement idempotente même sans registre explicite.

---

## 8. Observabilité

| Mécanisme           | Détail |
|--------------------|--------|
| **Tracing distribué** | `traceId` propagé dans le payload ET dans les headers Kafka (`traceparent` W3C) |
| **Corrélation**       | `correlationId` propagé dans toute la chaîne causale depuis la requête initiale |
| **Instrumentation**   | OpenTelemetry — un span par message produit dans `gaec-service` et par message consommé dans le lac de données |
| **Consumer lag**      | Alerte si lag > 1 000 messages sur le topic `gaec.activite-by-activiteId` |
| **Catalogue**         | Référencer dans AsyncAPI et dans Confluent Schema Registry UI sous le subject `fr.ft.gaec.events.ActiviteCreee` |

---

## 9. Anti-patterns — Vérification

| Anti-pattern              | Statut | Commentaire |
|--------------------------|:------:|-------------|
| Événement mutable         | OK  | L'événement est immuable — toute correction génère un nouvel événement distinct |
| God Event                 | OK  | Payload ciblé sur une seule entité (`Activite`) avec 3 champs métier cohérents |
| Anemic Event              | OK  | Le payload transporte les données complètes de l'activité créée (événement métier justifié) |
| Chatty Events             | OK  | La création d'activité est un fait métier significatif, consommé par le lac de données |
| Event Chaining profond    | OK  | Événement de premier niveau, aucune chaîne causale profonde identifiée |
| Schema sans version       | OK  | Compatibilité FULL configurée dans Schema Registry, versioning documenté en section 10 |
| Clé de partition instable | OK  | `activiteId` est un UUID immuable fourni à la création, jamais modifié |
| Absence de tracing        | OK  | `correlationId` et `traceId` présents dans l'enveloppe standard |
| Topic fourre-tout         | OK  | Topic dédié à l'entité `Activite` du domaine `gaec` uniquement |

---

## 10. Stratégie de versioning

| Scénario de changement       | Stratégie retenue |
|-----------------------------|-------------------|
| Ajout d'un champ optionnel   | Évolution Avro avec `"default": null` — compatibilité FULL préservée, pas de nouveau type |
| Suppression d'un champ       | Ajout d'un `"default"` sur le champ avant suppression — dépréciation sur 2 sprints minimum |
| Restructuration du payload   | Nouveau type `ActiviteCreeeV2` dans le même namespace + dépréciation progressive de `ActiviteCreee` sur 90 jours |
| Changement de sémantique     | Nouveau type avec nom distinct reflétant la nouvelle sémantique métier |

---

## 11. Checklist de validation finale

- [x] Nom de l'événement au **passé**, **PascalCase**, format `fr.ft.gaec.events.ActiviteCreee`
- [x] Les **7 champs d'enveloppe** sont présents
- [x] `occurredAt` utilise `timestamp-millis` (UTC absolu, jamais `local-timestamp-*`)
- [x] `causationId` et `traceId` sont en union `["null", ...]` avec `null` en premier
- [x] Choix **Événement métier documenté** et justifié (consommateur lac de données sans rappel API possible)
- [x] Nom du topic conforme : `{env}.internal.event.gaec.activite-by-activiteId`
- [x] **Clé de partition immuable** identifiée et justifiée (`activiteId` UUID v4)
- [x] **Topic DLQ** nommé : `{env}.internal.event.gaec.activite-by-activiteId.dlq`
- [x] Patterns EDA évalués (Outbox + CDC, DLQ, idempotence consommateur)
- [x] Anti-patterns vérifiés — aucun détecté
- [x] Chaque champ du payload a un attribut `"doc"`
- [x] Aucun `float`/`double` — types `date` (logicalType) utilisés pour les dates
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
