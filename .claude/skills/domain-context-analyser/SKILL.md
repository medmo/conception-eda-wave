---
name: domain-context-analyser
description: >
  Génère un fichier de contexte métier complet (`context-{nom_du_projet}.md`) à partir
  d'une description fournie par l'utilisateur, en suivant le template structuré
  disponible dans assets/context-metier.template.md (Vue d'ensemble, Acteurs, Règles
  métier, Faits métier, Points d'attention).

  Utilise ce skill dès que l'utilisateur mentionne : EDA, Event-Driven Architecture,
  bounded context, domaine métier à modéliser, événements Kafka/Avro, domain events,
  schémas d'événements, pipeline EDA Designer, ou demande de générer/remplir un contexte
  de domaine. Même si la demande est vague ("crée-moi le contexte pour mon projet X"),
  utilise ce skill pour guider et produire le fichier.
---

# Domain Context Analyser

Ce skill transforme une description métier (même partielle ou informelle) en un fichier
`context-{nom_du_projet}.md` complet, lisible par n'importe qui — technique ou non —
et exploitable par les agents downstream du pipeline EDA Designer.

## Template de référence

Le template est dans `assets/eda-domain-context.md`. **Lis-le avant de commencer**
pour connaître la structure exacte, les sections attendues et le niveau de langage visé
(accessible, sans jargon technique).

---

## Workflow

### Étape 1 — Collecte du contexte

Si l'utilisateur n'a pas déjà fourni les informations, demande-lui en une seule fois :

1. **Nom du projet / domaine** — servira dans le nom de fichier
2. **Description libre** — ce que fait ce domaine, à qui il s'adresse, quel problème il résout
3. **Les acteurs** — qui interagit avec ce domaine ? (humains, systèmes, services)
4. **Les actions clés** — ce qui peut se passer dans ce domaine (commandes, événements, flux)
5. **Les règles importantes** — contraintes, validations, limites métier
6. **Nom(s) de composant(s) applicatif(s)** *(optionnel)* — si le domaine s'appuie sur des
   services ou modules existants, demander le ou les noms (ex: `ORDER-SERVICE`, `PAYMENT-SERVICE`)
   pour enrichir le contexte automatiquement

Si l'utilisateur a déjà tout fourni dans son prompt, extrais directement sans redemander.
Complète uniquement les lacunes avec des questions ciblées.

### Étape 1b — Enrichissement via le script composant (si applicable)

Si l'utilisateur a fourni un ou plusieurs **noms de composants applicatifs**, exécute le script
`gxx.py` pour récupérer les détails de chaque composant :

```bash
python3 .claude/skills/domain-context-analyser/script/gxx.py <NOM_COMPOSANT>
```

Le script retourne une description complète du composant applicatif : domaine, bounded context,
APIs exposées, événements produits/consommés, entités de données, règles métier, dépendances,
infrastructure et SLA.

**Intègre ces informations dans le contexte métier** :
- Les **événements produits** et **événements consommés** alimentent la section "Faits métier"
- Les **APIs exposées** enrichissent les actions des acteurs
- Les **règles métier** du composant sont reprises dans la section "Règles métier"
- Les **entités de données** nourrissent la modélisation du domaine
- Les **dépendances** et **l'infrastructure** sont mentionnées dans les points d'attention

Si le code composant n'est pas reconnu par le script, signale-le à l'utilisateur
et continue avec les informations disponibles.

---

### Étape 2 — Inférence et enrichissement

À partir du contexte collecté, **infère intelligemment** les éléments non fournis :

**Acteurs** : identifie qui initie des actions et qui subit des effets. Chaque acteur doit avoir :
- Un rôle clair dans le domaine
- Un identifiant naturel (ex: `userId`, `orderId`, `email`)
- Une liste concrète de ce qu'il peut faire

**Règles métier** : regroupe les règles par sujet (ex: "Commande", "Paiement", "Accès").
Formule chaque règle de façon compréhensible par un non-technique.

**Faits métier** (la section "Ce qui se passe") : liste les événements importants du domaine.
Pour chaque fait, précise :
- Quand est-ce que ça arrive ?
- Qui en est à l'origine ?

**Points d'attention** : identifie les décisions de conception, ambiguïtés ou choix
structurants. Explique pourquoi c'est important et quelle décision a été prise.

---

### Étape 3 — Génération du fichier

1. Lis le template : `assets/eda-domain-context.md`
2. Génère le fichier `context-{nom_du_projet}.md` (nom en kebab-case, minuscules)
   en remplissant **toutes** les sections :
   - Remplace `{Nom du domaine}` dans le titre
   - Remplis chaque section avec le contenu inféré
   - Pour les sections sans information suffisante, indique `[À compléter]`
     avec une note explicative entre parenthèses
3. Sauvegarde dans `/mnt/user-data/outputs/context-{nom_du_projet}.md`

---

### Étape 4 — Présentation

Après génération, présente brièvement :
- Nombre d'acteurs identifiés
- Nombre de faits métier listés
- Points d'attention soulevés
- Sections `[À compléter]` à finaliser

Propose de raffiner n'importe quelle section si l'utilisateur veut des ajustements.

---

## Qualité attendue

- Le texte doit être compréhensible par quelqu'un qui découvre le domaine
- Pas de jargon DDD, pas d'acronymes techniques non expliqués
- Chaque acteur a au moins 2 actions concrètes listées
- Au moins 4 faits métier identifiés pour un domaine non trivial
- Les règles métier sont formulées sous forme de phrases claires, pas de pseudocode
- Aucune section entièrement vide sans note explicative
