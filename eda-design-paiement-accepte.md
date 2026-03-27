# Conception EDA — PaiementAccepte

> Généré par le skill `eda-event-designer` — conforme aux bonnes pratiques `eda_good_practice.md`

---

## 1. Identification de l'événement

| Propriété        | Valeur |
|-----------------|--------|
| **Nom complet** | `com.paiement.events.PaiementAccepte` |
| **Entité**      | `Paiement` |
| **Action**      | Paiement accepté par la passerelle de paiement |
| **Description** | Émis lorsque la passerelle de paiement confirme l'autorisation d'une transaction financière liée à une commande. |
| **Émetteur**    | `paiement-service` |

---

## 2. Enveloppe standard

Champs obligatoires présents dans **tous** les événements du domaine (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                              | Valeur / Exemple |
|----------------|--------------------------------------------------------|-----------------|
| `eventId`       | `{"type":"string","logicalType":"uuid"}`               | UUID v4 généré à l'émission |
| `occurredAt`    | `{"type":"long","logicalType":"timestamp-millis"}`     | Epoch ms UTC au moment de l'occurrence |
| `source`        | `string`                                               | `//paiement-service` |
| `type`          | `string`                                               | `com.paiement.events.PaiementAccepte` |
| `correlationId` | `{"type":"string","logicalType":"uuid"}`               | Propagé depuis la requête entrante (ex: session de paiement) |
| `causationId`   | `["null", {"type":"string","logicalType":"uuid"}]`     | ID de la commande ou du message déclencheur |
| `traceId`       | `["null","string"]`                                    | Span OpenTelemetry propagé depuis le service Commande |

---

## 3. Stratégie de payload — Événement de notification vs Événement métier

**Choix retenu :** Événement métier

**Justification :** Les consommateurs de cet événement (domaine Commande, service Notification, service Comptabilité, service Fraude) ont besoin des données clés du paiement (montant, devise, référence PSP, identifiants client et marchand) pour agir sans rappel API. Un rappel API créerait :
- Un couplage fort entre les consommateurs et l'API du service Paiement
- Un risque de perte de données si la transaction PSP n'est plus disponible au moment du rappel
- Une latence supplémentaire inacceptable pour le service Notification (alerter le client en temps réel)

Conforme à l'exception §1 de `eda_good_practice.md` : "Basculer en Événement métier uniquement si le consommateur ne peut pas rappeler l'API ou si un appel API supplémentaire créerait un couplage fort."

### Champs du payload

| Champ | Type sémantique | Type Avro | Obligatoire | Valeur par défaut | Description |
|-------|----------------|-----------|:-----------:|:-----------------:|-------------|
| `paiementId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant unique du paiement |
| `commandeId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant de la commande associée au paiement |
| `clientId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant du client ayant effectué le paiement |
| `marchandId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant du marchand destinataire du paiement |
| `montant` | Montant / valeur exacte | `{"type":"bytes","logicalType":"decimal","precision":18,"scale":6}` | ✅ | — | Montant du paiement avec précision décimale haute (jamais float/double) |
| `devise` | Texte / code | `"string"` | ✅ | — | Code devise ISO 4217 (ex: EUR, USD) |
| `gatewayReference` | Texte / code | `"string"` | ✅ | — | Référence unique de la transaction générée par le PSP |
| `gatewayId` | Texte / code | `"string"` | ✅ | — | Identifiant du prestataire de paiement (PSP) ayant traité la transaction |

---

## 4. Schéma Avro complet

```json
{
  "type": "record",
  "name": "PaiementAccepte",
  "namespace": "com.paiement.events",
  "doc": "Émis lorsque la passerelle de paiement confirme l'autorisation d'une transaction financière liée à une commande.",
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
      "doc": "Service émetteur au format URI, ex: //paiement-service"
    },
    {
      "name": "type",
      "type": "string",
      "doc": "Type sémantique de l'événement, ex: com.paiement.events.PaiementAccepte"
    },
    {
      "name": "correlationId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "ID de corrélation pour relier les événements d'une même chaîne de traitement"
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
      "name": "paiementId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant unique du paiement"
    },
    {
      "name": "commandeId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant de la commande associée à ce paiement"
    },
    {
      "name": "clientId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant du client ayant effectué le paiement"
    },
    {
      "name": "marchandId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant du marchand destinataire du paiement"
    },
    {
      "name": "montant",
      "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6},
      "doc": "Montant du paiement avec précision décimale haute (precision=18, scale=6). Ne jamais utiliser float ou double pour des valeurs monétaires."
    },
    {
      "name": "devise",
      "type": "string",
      "doc": "Code devise ISO 4217 du paiement (ex: EUR, USD, GBP)"
    },
    {
      "name": "gatewayReference",
      "type": "string",
      "doc": "Référence unique de la transaction générée par le prestataire de paiement (PSP)"
    },
    {
      "name": "gatewayId",
      "type": "string",
      "doc": "Identifiant du prestataire de paiement (PSP) ayant autorisé la transaction (ex: stripe, adyen)"
    }

  ]
}
```

---

## 5. Topic Kafka

| Propriété             | Valeur |
|----------------------|--------|
| **Nom du topic**      | `{env}.shared.event.paiement.paiement-by-paiementId` |
| **Exemple prod**      | `prod.shared.event.paiement.paiement-by-paiementId` |
| **Exemple dev**       | `dev.shared.event.paiement.paiement-by-paiementId` |
| **Topic DLQ**         | `prod.shared.event.paiement.paiement-by-paiementId.dlq` |
| **Clé de partition**  | `paiementId` — garantit que tous les événements d'un même paiement sont traités dans l'ordre sur la même partition |
| **Risque hot partition** | Non — chaque paiement a un UUID unique, la distribution est naturellement uniforme |

### Justification de la clé de partition

`paiementId` est choisi comme clé de partition car :
- Il est l'identifiant de l'agrégat Paiement — immuable par définition (§6 `eda_good_practice.md`)
- Il garantit l'ordre des événements pour un même paiement (utile si d'autres événements du même agrégat sont publiés : PaiementInitie, PaiementAccepte, etc.)
- Un UUID v4 assure une distribution uniforme sur toutes les partitions — aucun risque de hot partition

Note : `commandeId` aurait pu être utilisé, mais il introduirait un couplage inter-domaines dans la structure du topic. `paiementId` respecte mieux le principe de souveraineté du domaine Paiement.

---

## 6. Stratégie Schema Registry

| Propriété                   | Valeur |
|----------------------------|--------|
| **Subject Naming Strategy** | `RecordNameStrategy` |
| **Subject name**            | `com.paiement.events.PaiementAccepte` |
| **Mode de compatibilité**   | `FULL` |
| **Auto-registration prod**  | Désactivé — enregistrement via CI/CD uniquement |

**Justification de la stratégie :**
`RecordNameStrategy` est retenue car le schéma `PaiementAccepte` peut être consommé par plusieurs topics ou réutilisé dans d'autres contextes (ex: topic d'audit, topic de comptabilité). Le subject name correspond au nom complet du record Avro, indépendamment du topic. Conforme à §4 de `eda_good_practice.md`.

---

## 7. Patterns EDA appliqués

### Outbox Pattern + CDC

- **Applicable :** Oui
- **Justification :** Le `paiement-service` effectue une écriture en base de données (persistance du paiement accepté) ET publie sur Kafka. Sans Outbox Pattern, il existe un risque de double-write : la transaction DB peut réussir et la publication Kafka échouer (ou l'inverse), créant une incohérence entre l'état persisté et les événements publiés.
- **Implémentation :** Table `outbox` dans la base du `paiement-service` → Debezium CDC capte les insertions → publie sur le topic Kafka. L'atomicité est garantie par la transaction DB incluant l'écriture dans l'outbox.

### Dead Letter Queue (DLQ)

- **Topic DLQ :** `prod.shared.event.paiement.paiement-by-paiementId.dlq`
- **Déclenchement :** Après 3 tentatives échouées de traitement côté consommateur
- **Enrichissement DLQ :** cause d'erreur, nombre de tentatives, timestamp de rejet, `eventId` original

### Idempotence des consommateurs

- **Stratégie :** Vérification de `eventId` avant traitement — chaque consommateur maintient un registre des `eventId` déjà traités
- **Stockage du registre d'`eventId` traités :** Table `inbox` dédiée par consommateur (ex: `paiement_accepte_inbox`) ou cache Redis avec TTL adapté à la fenêtre de relivraison Kafka
- **Mutations métier idempotentes :** Utiliser des `upsert` sur l'état de la commande dans le domaine Commande — une deuxième livraison de `PaiementAccepte` pour le même `paiementId` ne doit pas créer de doublon de comptabilité

---

## 8. Observabilité

| Mécanisme           | Détail |
|--------------------|--------|
| **Tracing distribué** | `traceId` propagé dans le payload ET dans les headers Kafka (`traceparent` W3C) |
| **Corrélation**       | `correlationId` propagé depuis la session de paiement initiale jusqu'aux consommateurs |
| **Instrumentation**   | OpenTelemetry — un span par message produit (`paiement-service`) et par message consommé (Commande, Notification, Comptabilité) |
| **Consumer lag**      | Alerte si lag > 1 000 messages sur `prod.shared.event.paiement.paiement-by-paiementId` |
| **Catalogue**         | Référencer dans AsyncAPI et Confluent Schema Registry UI sous le subject `com.paiement.events.PaiementAccepte` |

---

## 9. Anti-patterns — Vérification

| Anti-pattern              | Statut | Commentaire |
|--------------------------|:------:|-------------|
| Événement mutable         | ✅ OK  | L'événement est immuable — corrections via nouvel événement |
| God Event                 | ✅ OK  | Payload ciblé sur le fait "paiement accepté" — pas de données hétérogènes |
| Anemic Event              | ✅ OK  | Payload riche avec 8 champs métier pertinents |
| Chatty Events             | ✅ OK  | Fait métier significatif (acceptation PSP) — pas un micro-changement interne |
| Event Chaining profond    | ✅ OK  | `causationId` sur un seul niveau (commande → paiement) — pas de chaîne > 3 |
| Schema sans version       | ✅ OK  | Compatibilité FULL configurée dans Schema Registry — évolutions gérées via `default` |
| Clé de partition instable | ✅ OK  | `paiementId` UUID immuable — jamais modifié après création |
| Absence de tracing        | ✅ OK  | `correlationId` + `traceId` présents dans l'enveloppe |
| Topic fourre-tout         | ✅ OK  | Topic dédié à l'entité `paiement` du domaine `paiement` — un seul agrégat |

---

## 10. Stratégie de versioning

| Scénario de changement       | Stratégie retenue |
|-----------------------------|-------------------|
| Ajout d'un champ optionnel   | Évolution Avro avec `default: null` — pas de nouveau type, compatibilité FULL maintenue |
| Suppression d'un champ       | Marquer le champ comme déprécié avec `"doc"` mis à jour + `default` ajouté — pas de suppression immédiate |
| Ajout d'un champ obligatoire | Nouveau type `PaiementAccepteV2` + dépréciation progressive de `PaiementAccepte` sur 90 jours |
| Restructuration du payload   | Nouveau type `PaiementAccepteV2` + dépréciation progressive sur 90 jours |
| Changement de sémantique     | Nouveau type avec nom distinct (ex: `PaiementAutorise` si la sémantique change) |

---

## 11. Checklist de validation finale

- [x] Nom de l'événement au **passé**, **PascalCase**, format `com.paiement.events.PaiementAccepte`
- [x] Les **7 champs d'enveloppe** sont présents (`eventId`, `occurredAt`, `source`, `type`, `correlationId`, `causationId`, `traceId`)
- [x] `occurredAt` utilise `timestamp-millis` (UTC absolu, jamais `local-timestamp-*`)
- [x] `causationId` et `traceId` sont en union `["null", ...]` avec `null` en premier
- [x] Choix **Événement métier documenté** et justifié (consommateurs ne peuvent pas rappeler l'API sans couplage fort)
- [x] Nom du topic conforme : `prod.shared.event.paiement.paiement-by-paiementId`
- [x] **Clé de partition immuable** identifiée : `paiementId` (UUID v4)
- [x] **Topic DLQ** nommé : `prod.shared.event.paiement.paiement-by-paiementId.dlq`
- [x] Patterns EDA évalués : Outbox Pattern (applicable), DLQ (applicable), Idempotence consommateur (applicable)
- [x] Anti-patterns vérifiés — aucun détecté
- [x] Chaque champ du payload a un attribut `"doc"`
- [x] Aucun `float`/`double` pour les valeurs monétaires — `decimal` avec precision=18, scale=6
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
