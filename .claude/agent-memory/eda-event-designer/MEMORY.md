# Mémoire de l'orchestrateur EDA Designer

## Domaines traités

- **Paiement** — contexte validé, 2 événements conçus et schématisés dans cette session (2026-03-03) : `PaiementAccepte`, `PaiementRefuse`

## Conventions confirmées

- Namespace : `com.{domaine}.events` (ex: `com.paiement.events`)
- Nom de fichier contexte : `context-{domaine}.md` à la racine du projet
- Nom de fichier conception : `eda-design-{nom-event-kebab-case}.md` à la racine
- Nom de fichier schéma : `schemas/{domaine}/{nom-event-kebab-case}.avsc`

## Patterns de conception validés (domaine Paiement)

- Les 3 événements d'un même cycle de vie (Initie / Accepte / Refuse) partagent le même topic et la même clé de partition (`paiementId`) pour garantir l'ordre total.
- `PaiementInitialise` = événement **métier** (données complètes incluses pour permettre la réconciliation et le timeout sans couplage API).
- `PaiementAccepte` et `PaiementRefuse` = événements **métier** (données complètes, fait irrévocable).
- L'enum `MotifRefus` doit toujours inclure `UNKNOWN` en `default` pour absorber les nouveaux codes PSP.
- `pspReference` est optionnel sur `PaiementRefuse` car certains PSP ne la retournent pas en cas de refus.

## Préférences utilisateur

- Aucune génération de schéma Avro sans validation préalable du document de conception.
- Les événements sont traités un par un à l'étape 4 avant de passer aux schémas.
- Le schéma Avro est proposé séparément après chaque document de conception — jamais en même temps.
