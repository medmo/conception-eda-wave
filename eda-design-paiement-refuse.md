# Conception EDA — PaiementRefuse

> Généré par le skill `eda-event-designer` — conforme aux bonnes pratiques `eda_good_practice.md`

---

## 1. Identification de l'événement

| Propriété        | Valeur |
|-----------------|--------|
| **Nom complet** | `com.paiement.events.PaiementRefuse` |
| **Entité**      | `Paiement` |
| **Action**      | Paiement refusé par la passerelle de paiement |
| **Description** | Émis lorsque la passerelle de paiement rejette une transaction financière (fonds insuffisants, carte expirée, fraude détectée, etc.), empêchant le règlement de la commande associée. |
| **Émetteur**    | `paiement-service` |

---

## 2. Enveloppe standard

Champs obligatoires présents dans **tous** les événements du domaine (§1 de `eda_good_practice.md`) :

| Champ           | Type Avro                                              | Valeur / Exemple |
|----------------|--------------------------------------------------------|-----------------|
| `eventId`       | `{"type":"string","logicalType":"uuid"}`               | UUID v4 généré à l'émission |
| `occurredAt`    | `{"type":"long","logicalType":"timestamp-millis"}`     | Epoch ms UTC au moment du refus PSP |
| `source`        | `string`                                               | `//paiement-service` |
| `type`          | `string`                                               | `com.paiement.events.PaiementRefuse` |
| `correlationId` | `{"type":"string","logicalType":"uuid"}`               | Propagé depuis la requête entrante (ex: session de paiement) |
| `causationId`   | `["null", {"type":"string","logicalType":"uuid"}]`     | ID de la commande ou du message déclencheur |
| `traceId`       | `["null","string"]`                                    | Span OpenTelemetry propagé depuis le service Commande |

---

## 3. Stratégie de payload — Événement de notification vs Événement métier

**Choix retenu :** Événement métier

**Justification :** Les consommateurs de cet événement (domaine Commande, service Notification, service Fraude) ont besoin des données clés du refus pour agir sans rappel API :
- Le **domaine Commande** doit remettre la commande dans un état "paiement échoué" en connaissant le motif, sans avoir à interroger l'API Paiement.
- Le **service Notification** doit alerter le client avec un message contextualisé (ex: "Votre carte est expirée") — il ne peut pas attendre un rappel API.
- Le **service Fraude** doit enregistrer le code de refus PSP pour analyse en temps réel — un rappel API introduirait une latence inacceptable.

Un rappel API créerait un couplage fort et un risque de perte du motif de refus si la réponse PSP n'est plus disponible. Conforme à l'exception §1 de `eda_good_practice.md`.

### Champs du payload

| Champ | Type sémantique | Type Avro | Obligatoire | Valeur par défaut | Description |
|-------|----------------|-----------|:-----------:|:-----------------:|-------------|
| `paiementId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant unique du paiement refusé |
| `commandeId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant de la commande dont le paiement a été refusé |
| `clientId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant du client dont le paiement a été refusé |
| `marchandId` | UUID | `{"type":"string","logicalType":"uuid"}` | ✅ | — | Identifiant du marchand concerné par le refus |
| `montant` | Montant / valeur exacte | `{"type":"bytes","logicalType":"decimal","precision":18,"scale":6}` | ✅ | — | Montant du paiement refusé (jamais float/double) |
| `devise` | Texte / code | `"string"` | ✅ | — | Code devise ISO 4217 (ex: EUR, USD) |
| `motifRefus` | Enum | `{"type":"enum","name":"MotifRefus","symbols":["FONDS_INSUFFISANTS","CARTE_EXPIREE","FRAUDE_DETECTEE","CARTE_INVALIDE","PLAFOND_DEPASSE","UNKNOWN"],"default":"UNKNOWN"}` | ✅ | `UNKNOWN` | Motif métier du refus — catégorie normalisée |
| `codeRefusPSP` | Texte / code | `["null","string"]` | ❌ | `null` | Code technique brut retourné par le PSP (optionnel — peut être absent selon le PSP) |
| `gatewayId` | Texte / code | `"string"` | ✅ | — | Identifiant du prestataire de paiement (PSP) ayant refusé la transaction |

---

## 4. Schéma Avro complet

```json
{
  "type": "record",
  "name": "PaiementRefuse",
  "namespace": "com.paiement.events",
  "doc": "Émis lorsque la passerelle de paiement rejette une transaction financière, empêchant le règlement de la commande associée.",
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
      "doc": "Type sémantique de l'événement, ex: com.paiement.events.PaiementRefuse"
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
      "doc": "Identifiant unique du paiement refusé"
    },
    {
      "name": "commandeId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant de la commande dont le paiement a été refusé"
    },
    {
      "name": "clientId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant du client dont le paiement a été refusé"
    },
    {
      "name": "marchandId",
      "type": {"type": "string", "logicalType": "uuid"},
      "doc": "Identifiant du marchand concerné par le refus de paiement"
    },
    {
      "name": "montant",
      "type": {"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6},
      "doc": "Montant du paiement refusé avec précision décimale haute (precision=18, scale=6). Ne jamais utiliser float ou double pour des valeurs monétaires."
    },
    {
      "name": "devise",
      "type": "string",
      "doc": "Code devise ISO 4217 du paiement refusé (ex: EUR, USD, GBP)"
    },
    {
      "name": "motifRefus",
      "type": {
        "type": "enum",
        "name": "MotifRefus",
        "namespace": "com.paiement.events",
        "doc": "Catégorie normalisée du motif de refus du paiement. UNKNOWN est la valeur par défaut pour la compatibilité forward.",
        "symbols": [
          "FONDS_INSUFFISANTS",
          "CARTE_EXPIREE",
          "FRAUDE_DETECTEE",
          "CARTE_INVALIDE",
          "PLAFOND_DEPASSE",
          "UNKNOWN"
        ],
        "default": "UNKNOWN"
      },
      "default": "UNKNOWN",
      "doc": "Motif métier normalisé du refus — catégorie lisible par les consommateurs (Notification, Fraude, Commande)"
    },
    {
      "name": "codeRefusPSP",
      "type": ["null", "string"],
      "default": null,
      "doc": "Code technique brut retourné par le PSP (optionnel — peut être absent selon le prestataire). Ex: 'insufficient_funds', 'card_expired'."
    },
    {
      "name": "gatewayId",
      "type": "string",
      "doc": "Identifiant du prestataire de paiement (PSP) ayant refusé la transaction (ex: stripe, adyen)"
    }

  ]
}
```

---

## 5. Topic Kafka

| Propriété             | Valeur |
|----------------------|--------|
| **Nom du topic**      | `{env}.shared.event.paiement.paiement-by-paiementid` |
| **Exemple prod**      | `prod.shared.event.paiement.paiement-by-paiementid` |
| **Exemple dev**       | `dev.shared.event.paiement.paiement-by-paiementid` |
| **Topic DLQ**         | `prod.shared.event.paiement.paiement-by-paiementid.dlq` |
| **Clé de partition**  | `paiementId` — garantit que tous les événements d'un même paiement sont traités dans l'ordre sur la même partition |
| **Risque hot partition** | Non — chaque paiement a un UUID unique, la distribution est naturellement uniforme |

### Justification de la clé de partition

`paiementId` est choisi comme clé de partition car :
- Il est l'identifiant de l'agrégat Paiement — immuable par définition (§6 `eda_good_practice.md`)
- Il garantit l'ordre des événements pour un même paiement sur la même partition
- Un UUID v4 assure une distribution uniforme sur toutes les partitions — aucun risque de hot partition

Note de cohérence : `PaiementRefuse` partage le même topic que `PaiementAccepte` (`paiement-by-paiementid`). Les deux événements concernent le même agrégat (`Paiement`) et la même clé de partition. Cette cohérence est intentionnelle : un consommateur souhaitant suivre le cycle de vie complet d'un paiement consomme un seul topic.

---

## 6. Stratégie Schema Registry

| Propriété                   | Valeur |
|----------------------------|--------|
| **Subject Naming Strategy** | `RecordNameStrategy` |
| **Subject name**            | `com.paiement.events.PaiementRefuse` |
| **Mode de compatibilité**   | `FULL` |
| **Auto-registration prod**  | Désactivé — enregistrement via CI/CD uniquement |

**Justification de la stratégie :**
`RecordNameStrategy` est retenue pour la même raison que `PaiementAccepte` : le schéma `PaiementRefuse` peut être consommé depuis plusieurs topics ou contextes (audit, fraude, reporting). Le subject name correspond au nom complet du record Avro. L'enum `MotifRefus` est défini dans le même namespace `com.paiement.events` — son subject sera automatiquement géré par la stratégie `RecordNameStrategy`. Conforme à §4 de `eda_good_practice.md`.

---

## 7. Patterns EDA appliqués

### Outbox Pattern + CDC

- **Applicable :** Oui
- **Justification :** Le `paiement-service` effectue une écriture en base de données (persistance du refus avec son motif) ET publie sur Kafka. Sans Outbox Pattern, la persistance peut réussir et la publication échouer, perdant définitivement le motif de refus PSP — qui n'est disponible qu'au moment de la réponse PSP et ne peut pas être re-interrogé ultérieurement.
- **Implémentation :** Table `outbox` dans la base du `paiement-service` → Debezium CDC capte les insertions → publie sur le topic Kafka. L'atomicité est garantie par la transaction DB incluant l'écriture dans l'outbox.

### Dead Letter Queue (DLQ)

- **Topic DLQ :** `prod.shared.event.paiement.paiement-by-paiementid.dlq`
- **Déclenchement :** Après 3 tentatives échouées de traitement côté consommateur
- **Enrichissement DLQ :** cause d'erreur, nombre de tentatives, timestamp de rejet, `eventId` original, `motifRefus` pour faciliter le diagnostic

### Idempotence des consommateurs

- **Stratégie :** Vérification de `eventId` avant traitement — chaque consommateur maintient un registre des `eventId` déjà traités
- **Stockage du registre d'`eventId` traités :** Table `inbox` dédiée par consommateur ou cache Redis avec TTL adapté
- **Mutations métier idempotentes :** Le domaine Commande doit utiliser un `upsert` sur l'état de la commande — une deuxième livraison de `PaiementRefuse` pour le même `paiementId` ne doit pas déclencher une double notification au client

---

## 8. Observabilité

| Mécanisme           | Détail |
|--------------------|--------|
| **Tracing distribué** | `traceId` propagé dans le payload ET dans les headers Kafka (`traceparent` W3C) |
| **Corrélation**       | `correlationId` propagé depuis la session de paiement initiale jusqu'aux consommateurs |
| **Instrumentation**   | OpenTelemetry — un span par message produit (`paiement-service`) et par message consommé (Commande, Notification, Fraude) |
| **Consumer lag**      | Alerte si lag > 1 000 messages sur `prod.shared.event.paiement.paiement-by-paiementid` |
| **Métriques métier**  | Compteur de refus par `motifRefus` — alerte si taux de `FRAUDE_DETECTEE` dépasse un seuil |
| **Catalogue**         | Référencer dans AsyncAPI et Confluent Schema Registry UI sous le subject `com.paiement.events.PaiementRefuse` |

---

## 9. Anti-patterns — Vérification

| Anti-pattern              | Statut | Commentaire |
|--------------------------|:------:|-------------|
| Événement mutable         | ✅ OK  | L'événement est immuable — corrections via nouvel événement |
| God Event                 | ✅ OK  | L'enum `motifRefus` est un champ de payload légitime, pas un discriminant d'événements hétérogènes |
| Anemic Event              | ✅ OK  | Payload riche avec 9 champs métier pertinents incluant motif et code PSP |
| Chatty Events             | ✅ OK  | Fait métier significatif (refus PSP) — déclenche des actions chez plusieurs consommateurs |
| Event Chaining profond    | ✅ OK  | `causationId` sur un seul niveau (commande → paiement) — pas de chaîne > 3 |
| Schema sans version       | ✅ OK  | Compatibilité FULL + enum avec `UNKNOWN` pour compatibilité forward lors d'ajout de motifs |
| Clé de partition instable | ✅ OK  | `paiementId` UUID immuable — jamais modifié après création |
| Absence de tracing        | ✅ OK  | `correlationId` + `traceId` présents dans l'enveloppe |
| Topic fourre-tout         | ✅ OK  | Topic dédié à l'entité `paiement` du domaine `paiement` — partagé avec `PaiementAccepte` de manière cohérente (même agrégat) |

**Note sur l'enum `motifRefus` :** La présence d'un enum dans le payload pourrait être interprétée comme un signal de God Event. Ce n'est pas le cas ici : `motifRefus` est un attribut du fait "refus de paiement", pas un discriminant qui différencie des événements de natures différentes. Chaque valeur de l'enum décrit la même sémantique (un refus PSP), avec des causes différentes. Conforme §8 de `eda_good_practice.md`.

---

## 10. Stratégie de versioning

| Scénario de changement       | Stratégie retenue |
|-----------------------------|-------------------|
| Ajout d'un motif de refus dans l'enum | Ajout du symbole dans `MotifRefus` — compatibilité FULL maintenue grâce à `"default": "UNKNOWN"` |
| Ajout d'un champ optionnel   | Évolution Avro avec `default: null` — pas de nouveau type |
| Suppression d'un champ       | Marquer le champ comme déprécié dans `"doc"` + `default` ajouté — pas de suppression immédiate |
| Ajout d'un champ obligatoire | Nouveau type `PaiementRefuseV2` + dépréciation progressive sur 90 jours |
| Restructuration du payload   | Nouveau type `PaiementRefuseV2` + dépréciation progressive sur 90 jours |
| Changement de sémantique     | Nouveau type avec nom distinct |

---

## 11. Checklist de validation finale

- [x] Nom de l'événement au **passé**, **PascalCase**, format `com.paiement.events.PaiementRefuse`
- [x] Les **7 champs d'enveloppe** sont présents (`eventId`, `occurredAt`, `source`, `type`, `correlationId`, `causationId`, `traceId`)
- [x] `occurredAt` utilise `timestamp-millis` (UTC absolu, jamais `local-timestamp-*`)
- [x] `causationId` et `traceId` sont en union `["null", ...]` avec `null` en premier
- [x] Choix **Événement métier documenté** et justifié (consommateurs Commande, Notification, Fraude ne peuvent pas rappeler l'API)
- [x] Nom du topic conforme : `prod.shared.event.paiement.paiement-by-paiementid`
- [x] **Clé de partition immuable** identifiée : `paiementId` (UUID v4)
- [x] **Topic DLQ** nommé : `prod.shared.event.paiement.paiement-by-paiementid.dlq`
- [x] Patterns EDA évalués : Outbox Pattern (applicable), DLQ (applicable), Idempotence consommateur (applicable)
- [x] Anti-patterns vérifiés — aucun détecté (enum `motifRefus` justifié)
- [x] Chaque champ du payload a un attribut `"doc"`
- [x] Aucun `float`/`double` pour les valeurs monétaires — `decimal` avec precision=18, scale=6
- [x] Enum `MotifRefus` inclut `UNKNOWN` comme valeur par défaut (§5 `eda_good_practice.md`)
- [x] Mode de compatibilité Schema Registry configuré : `FULL`

---

## Sources appliquées

- §1 Structure d'un événement — `eda_good_practice.md`
- §2 Nomenclature — `eda_good_practice.md`
- §3 Schémas Avro — `eda_good_practice.md`
- §4 Schema Registry — `eda_good_practice.md`
- §5 Enum Avro — `eda_good_practice.md`
- §6 Topics Kafka — `eda_good_practice.md`
- §7 Patterns EDA — `eda_good_practice.md`
- §8 Anti-patterns — `eda_good_practice.md`
- §9 Observabilité — `eda_good_practice.md`
