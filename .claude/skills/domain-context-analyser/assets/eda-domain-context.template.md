# EDA Domain Context — {Nom du Bounded Context}

> **Usage** : Ce document est un artefact interne au pipeline EDA Designer.  
> Il est généré automatiquement à partir de la description métier fournie,  
> validé par l'humain, puis consommé par les agents suivants pour identifier  
> les événements et générer les schémas Avro.

---

## Métadonnées

| Champ               | Valeur                          |
|---------------------|---------------------------------|
| **Bounded Context** |                                 |
| **Domaine métier**  |                                 |
| **Version**         | 1.0.0                           |
| **Statut**          | Draft / Validé                  |
| **Généré le**       |                                 |
| **Validé par**      |                                 |

---

## 1. Périmètre du Bounded Context

### 1.1 Responsabilité principale
Description concise en 2-3 phrases de ce que ce bounded context fait
et pourquoi il existe dans le SI.

### 1.2 Ce qu'il ne fait PAS
Liste explicite des responsabilités exclues pour éviter toute ambiguïté
avec les autres bounded contexts.

- ...
- ...

### 1.3 Ubiquitous Language
Glossaire des termes métier propres à ce contexte.
Ces termes DOIVENT être utilisés tels quels dans les noms d'événements et de schémas.

| Terme métier       | Définition dans ce contexte                        |
|--------------------|----------------------------------------------------|
|                    |                                                    |
|                    |                                                    |

---

## 2. Modèle du domaine

### 2.1 Agrégats

> Un agrégat est une unité de cohérence transactionnelle.
> C'est lui qui émet les domain events.

| Agrégat            | Responsabilité                  | Invariants clés                        |
|--------------------|---------------------------------|----------------------------------------|
|                    |                                 |                                        |
|                    |                                 |                                        |

### 2.2 Entités

| Entité             | Agrégat parent                  | Identifiant                            |
|--------------------|---------------------------------|----------------------------------------|
|                    |                                 |                                        |

### 2.3 Value Objects

| Value Object       | Description                     | Règles de validation                   |
|--------------------|---------------------------------|----------------------------------------|
|                    |                                 |                                        |

### 2.4 Services du domaine
Opérations métier qui n'appartiennent naturellement à aucun agrégat.

- ...

---

## 3. Commandes

> Les commandes expriment une intention de modifier l'état du domaine.
> Chaque commande réussie est susceptible de produire un ou plusieurs événements.

| Commande           | Agrégat cible   | Préconditions                | Événement(s) produit(s)      |
|--------------------|-----------------|------------------------------|------------------------------|
|                    |                 |                              |                              |
|                    |                 |                              |                              |

---

## 4. Événements candidats

> Cette section est la sortie principale du contexte.
> Elle alimente directement l'agent event-identifier.

### Convention de nommage
- Format : `{Aggregate}{PastTenseVerb}` — ex: `OrderPlaced`, `PaymentRefunded`
- Toujours au passé
- Toujours dans l'ubiquitous language du bounded context

### Liste des événements identifiés

| Événement              | Agrégat source  | Commande déclenchante   | Type                        | Criticité        |
|------------------------|-----------------|-------------------------|-----------------------------|------------------|
|                        |                 |                         | Domain / Integration        | Haute / Moyenne / Faible |
|                        |                 |                         |                             |                  |

> **Type Domain Event** : reste interne au bounded context  
> **Type Integration Event** : exposé à d'autres bounded contexts via le bus

---

## 5. Dépendances contextuelles

### 5.1 Événements consommés (upstream)
Ce bounded context réagit aux événements suivants produits par d'autres domaines.

| Événement source        | Bounded Context source  | Réaction dans ce contexte              |
|-------------------------|-------------------------|----------------------------------------|
|                         |                         |                                        |

### 5.2 Contextes en relation

| Bounded Context         | Type de relation                        | Pattern d'intégration               |
|-------------------------|-----------------------------------------|-------------------------------------|
|                         | Upstream / Downstream / Partnership     | ACL / Shared Kernel / Open Host     |

---

## 6. Règles métier et invariants

Règles qui doivent être respectées dans la génération des schémas
et dans la définition du payload des événements.

- ...
- ...

---

## 7. Contraintes techniques

| Contrainte              | Valeur / Décision                                  | ADR associé    |
|-------------------------|----------------------------------------------------|----------------|
| Format de sérialisation |                                                    |                |
| Schema Registry         |                                                    |                |
| Compatibilité Avro      |                                                    |                |
| Ordering garanti        | Oui / Non — clé de partitionnement :               |                |
| Idempotence             | Responsabilité consommateur / producteur           |                |
| Rétention               |                                                    |                |

---

## 8. ADR appliqués à ce contexte

| ADR                     | Titre                           | Impact concret dans ce contexte        |
|-------------------------|---------------------------------|----------------------------------------|
|                         |                                 |                                        |

---

## 9. Questions ouvertes

Points non résolus à trancher avant de passer à la génération des schémas.

| #  | Question                        | Responsable                 | Échéance         |
|----|---------------------------------|-----------------------------|------------------|
| 1  |                                 |                             |                  |

---

## 10. Historique des validations

| Version | Date       | Auteur        | Modifications                          |
|---------|------------|---------------|----------------------------------------|
| 1.0.0   |            |               | Génération initiale                    |

---

> **Note pipeline** : Ce document est considéré comme validé lorsque le champ  
> `Statut` passe à `Validé` et qu'un responsable est renseigné dans les métadonnées.  
> L'orchestrateur bloque la progression vers l'étape suivante tant que ce statut n'est pas atteint.
