# Conception EDA — {NomEvenement}

> Généré par le skill `eda-event-designer` — conforme aux bonnes pratiques `eda_good_practice.md`

---

## 1. Identification de l'événement

| Propriété        | Valeur |
|-----------------|--------|
| **Nom complet** | `{com.domaine.sous-domaine.events.NomEvenement}` |
| **Entité**      | `{Entité concernée}` |
| **Action**      | `{Ce qui s'est passé, au passé}` |
| **Description** | {En une phrase : que signifie cet événement dans le domaine métier ?} |
| **Émetteur**    | `{nom-du-service-emetteur}` |

---

## 2. Enveloppe standard

Champs obligatoires présents dans **tous** les événements du domaine (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                              | Valeur / Exemple |
|----------------|--------------------------------------------------------|-----------------|
| `eventId`       | `{"type":"string","logicalType":"uuid"}`               | UUID v4 généré à l'émission |
| `occurredAt`    | `{"type":"long","logicalType":"timestamp-millis"}`     | Epoch ms UTC au moment de l'occurrence |
| `source`        | `string`                                               | `//{nom-du-service}` |
| `type`          | `string`                                               | `{com.domaine.events.NomEvenement}` |
| `correlationId` | `{"type":"string","logicalType":"uuid"}`               | Propagé depuis la requête entrante |
| `causationId`   | `["null", {"type":"string","logicalType":"uuid"}]`     | ID de l'événement ou commande déclencheur |
| `traceId`       | `["null","string"]`                                    | Span OpenTelemetry propagé |

---

## 3. Stratégie de payload — Événement de notification vs Événement métier

**Choix retenu :** {Événement de notification / Événement métier}

**Justification :** {Expliquer pourquoi. Événement de notification = consommateur peut rappeler l'API. Événement métier = données complètes nécessaires car ...}

### Champs du payload

| Champ | Type sémantique | Type Avro | Obligatoire | Valeur par défaut | Description |
|-------|----------------|-----------|:-----------:|:-----------------:|-------------|
| `{nomChamp}` | {date / timestamp / uuid / montant / texte / enum / ...} | `{type avro}` | ✅ / ❌ | {valeur ou `null`} | {description métier} |

---

## 4. Schéma Avro complet

```json
{
  "type": "record",
  "name": "{NomEvenement}",
  "namespace": "{com.domaine.sous-domaine.events}",
  "doc": "{Description de l'événement}",
  "fields": [

    // ── Enveloppe ──────────────────────────────────────────────────────────
    {
      "name": "eventId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant unique de l'événement (UUID v4)"
    },
    {
      "name": "occurredAt",
      "type": {"type": "long", "logicalType": "timestamp-millis"},
      "doc": "Horodatage de l'événement en ms depuis 1970-01-01T00:00:00Z (UTC)"
    },
    {
      "name": "source",
      "type": "string",
      "doc": "Service émetteur au format URI, ex: //formation-service"
    },
    {
      "name": "type",
      "type": "string",
      "doc": "Type sémantique de l'événement"
    },
    {
      "name": "correlationId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "ID de corrélation pour relier les événements d'une même chaîne"
    },
    {
      "name": "causationId",
      "type": ["null", {"type": "string", "logicalType": "uuid"}],
      "default": null,
      "doc": "ID de l'événement ou commande qui a causé celui-ci (nullable)"
    },
    {
      "name": "traceId",
      "type": ["null", "string"],
      "default": null,
      "doc": "ID de trace distribué OpenTelemetry (nullable)"
    },

    // ── Payload métier ─────────────────────────────────────────────────────
    {
      "name": "{champMetier1}",
      "type": "{type avro}",
      "doc": "{Description}"
    }

  ]
}
```

---

## 5. Topic Kafka

| Propriété             | Valeur |
|----------------------|--------|
| **Nom du topic**      | `{env}.{visibility}.event.{domain}.{entity}-by-{key}` |
| **Exemple prod**      | `prod.{visibility}.event.{domain}.{entity}-by-{key}` |
| **Exemple dev**       | `dev.internal.event.{domain}.{entity}-by-{key}` |
| **Topic DLQ**         | `{nom-du-topic}.dlq` |
| **Clé de partition**  | `{champCle}` — {justification : pourquoi cet identifiant garantit l'ordre} |
| **Risque hot partition** | {Oui / Non} — {si oui, description du risque et mitigation} |

### Justification de la clé de partition

{Expliquer pourquoi cette clé a été choisie. Ex: "Tous les événements d'une même formation
doivent être traités en ordre → clé = `formationId`"}

---

## 6. Stratégie Schema Registry

| Propriété                   | Valeur |
|----------------------------|--------|
| **Subject Naming Strategy** | `{RecordNameStrategy / TopicNameStrategy / TopicRecordNameStrategy}` |
| **Subject name**            | `{valeur du subject}` |
| **Mode de compatibilité**   | `{FULL / BACKWARD / FULL_TRANSITIVE}` |
| **Auto-registration prod**  | Désactivé — enregistrement via CI/CD uniquement |

**Justification de la stratégie :**
{Pourquoi cette stratégie ? Ex: "RecordNameStrategy car le schéma FormationCreee peut être
réutilisé indépendamment du topic dans d'autres contextes."}

---

## 7. Patterns EDA appliqués

### Outbox Pattern + CDC

- **Applicable :** {Oui / Non}
- **Justification :** {Pourquoi ? Le service écrit en DB ET publie sur Kafka → double-write risqué ?}
- **Implémentation :** {Si oui : table `outbox` + Debezium CDC → Kafka}

### Dead Letter Queue (DLQ)

- **Topic DLQ :** `{nom-topic}.dlq`
- **Déclenchement :** Après {N} tentatives échouées
- **Enrichissement DLQ :** cause d'erreur, nombre de tentatives, timestamp de rejet

### Idempotence des consommateurs

- **Stratégie :** Vérification de `eventId` avant traitement
- **Stockage du registre d'`eventId`traités :** {table `inbox` / cache Redis / autre}
- **Mutations métier idempotentes :** {upsert, opérations à effet fixe, etc.}

---

## 8. Observabilité

| Mécanisme           | Détail |
|--------------------|--------|
| **Tracing distribué** | `traceId` propagé dans le payload ET dans les headers Kafka |
| **Corrélation**       | `correlationId` propagé dans toute la chaîne causale |
| **Instrumentation**   | OpenTelemetry — un span par message produit et consommé |
| **Consumer lag**      | Alerte si lag > {seuil à définir} messages |
| **Catalogue**         | Référencer dans AsyncAPI / Confluent Schema Registry UI |

---

## 9. Anti-patterns — Vérification

| Anti-pattern              | Statut | Commentaire |
|--------------------------|:------:|-------------|
| Événement mutable         | ✅ OK  | L'événement est immuable — corrections via nouvel événement |
| God Event                 | ✅ OK / ⚠️ | {Commentaire si détecté} |
| Anemic Event              | ✅ OK / ⚠️ | {Commentaire si détecté} |
| Chatty Events             | ✅ OK / ⚠️ | {Commentaire si détecté} |
| Event Chaining profond    | ✅ OK / ⚠️ | {Commentaire si détecté} |
| Schema sans version       | ✅ OK  | Compatibilité FULL configurée dans Schema Registry |
| Clé de partition instable | ✅ OK / ⚠️ | {Commentaire si détecté} |
| Absence de tracing        | ✅ OK  | `correlationId` + `traceId` présents dans l'enveloppe |
| Topic fourre-tout         | ✅ OK / ⚠️ | {Commentaire si détecté} |

---

## 10. Stratégie de versioning

| Scénario de changement       | Stratégie retenue |
|-----------------------------|-------------------|
| Ajout d'un champ optionnel   | Évolution Avro avec `default` — pas de nouveau type |
| Suppression d'un champ       | Évolution Avro avec `default` existant — pas de nouveau type |
| Restructuration du payload   | Nouveau type `{NomEvenement}V2` + dépréciation progressive sur 90 jours |
| Changement de sémantique     | Nouveau type avec nom distinct |

---

## 11. Checklist de validation finale

- [ ] Nom de l'événement au **passé**, **PascalCase**, format `[Domaine].[Entité].[Action]`
- [ ] Les **7 champs d'enveloppe** sont présents
- [ ] `occurredAt` utilise `timestamp-millis` (UTC absolu, jamais `local-timestamp-*`)
- [ ] `causationId` et `traceId` sont en union `["null", ...]` avec `null` en premier
- [ ] Choix **(Événement de notification / Événement métier) documenté** et justifié
- [ ] Nom du topic conforme : `[env].[visibility].[topic-type].[domain].[entity]-by-[key]`
- [ ] **Clé de partition immuable** identifiée et justifiée
- [ ] **Topic DLQ** nommé
- [ ] Patterns EDA évalués (Outbox, DLQ, idempotence)
- [ ] Anti-patterns vérifiés
- [ ] Chaque champ du payload a un attribut `"doc"`
- [ ] Aucun `float`/`double` pour des valeurs monétaires ou décimales
- [ ] Mode de compatibilité Schema Registry configuré (`FULL` ou `BACKWARD`)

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
