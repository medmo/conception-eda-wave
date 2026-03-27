---
name: avro-schema-generator
description: >
  Génère un fichier de schéma Apache Avro (`.avsc`) conforme aux bonnes pratiques
  documentées dans `avro-best-practices.md`. Applique automatiquement les types logiques
  corrects (date, timestamp, uuid, decimal…), les conventions de nommage, l'enveloppe
  standard des événements Kafka, et la nullabilité.

  Utilise ce skill dès que l'utilisateur demande : générer un schéma Avro, créer un
  fichier .avsc, modéliser un événement Avro/Kafka, définir les champs d'un événement
  EDA, ou valider les types d'un schéma existant.
---

# Avro Schema Generator

Ce skill produit un fichier `.avsc` valide et conforme aux bonnes pratiques Avro,
en s'appuyant sur le guide de référence `avro-best-practices.md` du projet.

## Référence

Lis **obligatoirement** le fichier `avro-best-practices.md` à la racine du projet
avant de générer quoi que ce soit. Il fait autorité sur tous les choix de types.

---

## Workflow

### Étape 1 — Lecture du document de conception

Le document de conception généré par le skill `eda-event-designer` est la **source de vérité principale**. Il contient toutes les informations nécessaires à la génération du schéma.

#### Cas A — Document de conception disponible (chemin fourni ou fichier `eda-design-*.md` présent)

1. **Lis le document de conception** (`eda-design-{nom-event}.md`) fourni par le skill `eda-event-designer`.
2. Extrais les informations suivantes depuis le document :

| Information | Section du document |
|-------------|-------------------|
| Nom de l'événement (PascalCase) | §1 — Identification de l'événement, ligne **Nom complet** |
| Namespace | §1 — Nom complet, partie avant le dernier `.` |
| Description | §1 — Description |
| Champs de l'enveloppe + types Avro | §2 — Enveloppe standard |
| Champs du payload + types Avro + obligatoire/optionnel | §3 — Champs du payload |
| Draft du schéma Avro (référence) | §4 — Schéma Avro complet |

3. **Ne pose aucune question** si toutes les informations sont présentes dans le document. Passe directement à l'étape 2.
4. Pose des questions **uniquement** pour les informations absentes ou ambiguës dans le document.

#### Cas B — Pas de document de conception

Demande à l'utilisateur en une seule fois :

1. **Nom de l'événement** — ex: `FormationCreée`, `CommandeExpédiée` (sera converti en PascalCase)
2. **Namespace** — ex: `com.monentreprise.formation.events`
3. **Description de l'événement** — que signifie cet événement métier ?
4. **Liste des champs métier** — pour chaque champ : nom, type sémantique, obligatoire/optionnel, valeur par défaut
5. **Enveloppe standard ?** (eventId, occurredAt, source, type, correlationId, causationId, traceId) — oui par défaut pour les événements Kafka

---

### Étape 2 — Validation et mapping des types Avro

Applique **systématiquement** la table de correspondance suivante :

| Type sémantique | Type Avro à utiliser | Règle tirée des best practices |
|----------------|---------------------|-------------------------------|
| Date calendaire (sans heure) | `{"type": "int", "logicalType": "date"}` | §2.1 — jours depuis epoch |
| Heure du jour (sans date) | `{"type": "int", "logicalType": "time-millis"}` | §2.2 |
| Instant / timestamp / créé le / modifié le | `{"type": "long", "logicalType": "timestamp-millis"}` | §2.3 — UTC absolu, défaut pour Kafka |
| Identifiant UUID | `{"type": "string", "logicalType": "uuid"}` | §2.5 — RFC-4122 |
| Montant / prix / taux / valeur décimale | `{"type": "bytes", "logicalType": "decimal", "precision": 18, "scale": 6}` | §2.4 — jamais float/double |
| Durée (mois + jours + ms) | `{"type": "fixed", "name": "Duration", "size": 12, "logicalType": "duration"}` | §2.6 — uniquement si distinction mois/jours nécessaire |
| Identifiant numérique | `"long"` | §1 — préférer long à int |
| Identifiant alphanumérique / code | `"string"` | §1 |
| Texte libre / nom / description | `"string"` | §1 |
| Booléen / flag / actif | `"boolean"` | §1 |
| Entier (compteur, version) | `"int"` | §1 — long si risque de dépassement |
| Statut / type à valeurs finies | `enum` avec `"default": "UNKNOWN"` | §6 — toujours un symbole catch-all |
| Liste / tableau | `{"type": "array", "items": <type>}` avec `"default": []` | §6 |
| Dictionnaire clé/valeur dynamique | `{"type": "map", "values": <type>}` avec `"default": {}` | §6 — clés toujours string |

**Règles de nullabilité :**
- Champ **obligatoire** → type direct, pas de null
- Champ **optionnel** → union `["null", <type>]` avec `"default": null` — null TOUJOURS en premier
- Champ optionnel avec **valeur par défaut non nulle** → union `[<type>, "null"]` avec `"default": <valeur>`

---

### Étape 3 — Construction de l'enveloppe standard (événements Kafka)

**Si le document de conception est disponible (Cas A)** : utilise les champs de l'enveloppe tels que définis dans la section §2 du document — ils font déjà autorité. Reproduis-les fidèlement dans le schéma `.avsc` en **premier**, avant les champs métier.

**Si pas de document de conception (Cas B)** : ajoute ces champs en premier :

```json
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
  "doc": "Service émetteur au format URI, ex: //nom-service"
},
{
  "name": "type",
  "type": "string",
  "doc": "Nom complet et qualifié de l'événement"
},
{
  "name": "correlationId",
  "type": {"type": "string", "logicalType": "uuid"},
  "doc": "ID de corrélation propagé depuis la requête entrante"
},
{
  "name": "causationId",
  "type": ["null", {"type": "string", "logicalType": "uuid"}],
  "default": null,
  "doc": "ID de l'événement ou commande déclencheur (nullable)"
},
{
  "name": "traceId",
  "type": ["null", "string"],
  "default": null,
  "doc": "ID de trace distribué OpenTelemetry (nullable)"
}
```

---

### Étape 4 — Application des conventions de nommage

Applique **sans exception** :
- `name` du record → **PascalCase** (ex: `FormationCreee`)
- `namespace` → **minuscules**, DNS inverse (ex: `com.entreprise.formation.events`)
- Noms des `fields` → **camelCase** (ex: `dateDebut`, `idRci`)
- Symboles d'`enum` → **SCREAMING_SNAKE_CASE** (ex: `EN_COURS`, `TERMINE`)
- Chaque champ → attribut `"doc"` obligatoire

---

### Étape 5 — Génération du fichier `.avsc`

1. Construis le schéma JSON complet et valide
2. Nomme le fichier : `{nom-event-kebab-case}.avsc` (ex: `formation-creee.avsc`)
3. Sauvegarde dans le répertoire courant du projet (ou `schemas/` s'il existe)
4. Vérifie mentalement les points suivants avant de sauvegarder :

**Checklist de validation :**
- [ ] Aucun `float`/`double` pour des valeurs monétaires ou décimales précises
- [ ] Tous les champs optionnels ont `null` en premier dans l'union
- [ ] Tous les enums ont un `"default"` de symbole (catch-all)
- [ ] Tous les champs ont un attribut `"doc"`
- [ ] Le `namespace` est en minuscules
- [ ] Le `name` du record est en PascalCase
- [ ] Les noms de champs sont en camelCase
- [ ] Les champs `timestamp` utilisent `timestamp-millis` (pas `local-timestamp-*`)
- [ ] Les identifiants UUID utilisent le type logique `uuid`
- [ ] Les dates pures utilisent le type logique `date` (pas `timestamp`)

---

### Étape 6 — Présentation du résultat

Après génération, présente :
- Chemin du fichier généré
- Tableau récapitulatif des champs avec leur type Avro final
- Décisions de type notables (pourquoi ce type pour ce champ)
- Points d'attention si des ambiguïtés ont été détectées

Propose de raffiner si l'utilisateur veut ajuster un champ ou ajouter des éléments.

---

## Qualité attendue

- Le JSON généré doit être syntaxiquement valide
- Chaque décision de type doit pouvoir être justifiée par une règle de `avro-best-practices.md`
- Aucun champ sans `"doc"`
- L'enveloppe standard est incluse par défaut pour tout événement Kafka
- Les types logiques sont utilisés partout où ils sont applicables (ne pas utiliser `string` pour une date)
