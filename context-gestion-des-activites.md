# Contexte métier — Gestion des activités

## Vue d'ensemble

Le domaine "gestion des activités" permet de créer et de suivre des activités dans le système. Chaque activité représente une période de travail ou une tâche planifiée, définie par une date de début et une date de fin. Ce domaine s'adresse aux services internes qui orchestrent la planification et aux systèmes analytiques (lac de données) qui ont besoin d'un historique des activités pour produire des rapports et des analyses.

---

## Acteurs

### Utilisateur ou service initiateur

Entité — humaine ou système — qui déclenche la création d'une activité. Il peut s'agir d'un utilisateur final via une interface, ou d'un service applicatif qui crée des activités de façon automatisée.

- Identifié par : **`sourceSystem`** (nom du service ou de l'application émettrice)

**Ce qu'il peut faire :**
- Créer une nouvelle activité en renseignant son identifiant, sa date de début et sa date de fin
- Fournir les métadonnées nécessaires à la traçabilité de l'action

### Lac de données (Data Lake)

Système analytique consommateur des événements émis par ce domaine. Il reçoit les notifications d'activités créées pour les stocker, les indexer et les exploiter dans des rapports ou des pipelines d'analyse.

- Identifié par : **`dataLakeConsumer`** (identifiant du connecteur ou du topic consommé)

**Ce qu'il peut faire :**
- Consommer l'événement de création d'activité
- Stocker les données de l'activité dans son référentiel analytique
- Alimenter des tableaux de bord ou des pipelines de traitement en aval

---

## Règles métier

### Activité

| Règle | Description |
|-------|-------------|
| Identifiant obligatoire | Toute activité doit avoir un identifiant unique fourni à la création. Deux activités ne peuvent pas partager le même identifiant. |
| Dates obligatoires | Une activité doit avoir une date de début et une date de fin renseignées au moment de sa création. |
| Cohérence des dates | La date de fin doit être postérieure ou égale à la date de début. Une activité dont la fin précède le début est invalide. |
| Immutabilité de l'événement | Une fois l'événement "activité créée" émis, il représente un fait passé immuable. Toute modification ultérieure de l'activité devra faire l'objet d'un événement distinct. |

### Publication de l'événement

| Règle | Description |
|-------|-------------|
| Émission systématique | Chaque création d'activité valide doit donner lieu à l'émission d'un événement vers le bus de messages, sans exception. |
| Livraison garantie | L'événement doit être publié de manière fiable. En cas d'échec, un mécanisme de rejeu ou de file morte (DLQ) doit permettre de ne perdre aucun fait. |

---

## Ce qui se passe dans ce domaine

Liste des faits métier importants — les choses qui "arrivent" et qui ont de la valeur pour le métier ou pour d'autres parties du système.

| Fait métier | Quand est-ce que ça arrive ? | Qui en est à l'origine ? |
|-------------|------------------------------|--------------------------|
| Une activité est créée | Quand un utilisateur ou un service soumet une nouvelle activité avec son identifiant, sa date de début et sa date de fin | Utilisateur ou service initiateur |
| Une activité est rejetée | Quand les données soumises ne respectent pas les règles de validation (dates incohérentes, identifiant manquant) | Système de validation du domaine |
| [À compléter] Une activité est modifiée | Si la modification d'une activité existante est supportée, un événement devra être défini | [À préciser selon l'évolution du domaine] |
| [À compléter] Une activité est supprimée | Si la suppression est supportée, un événement devra être défini | [À préciser selon l'évolution du domaine] |

---

## Points d'attention

Décisions de conception ou ambiguïtés importantes à garder en tête. Chaque point doit pouvoir être compris par quelqu'un qui découvre le domaine.

1. **Périmètre actuel limité à la création** : La description fournie ne couvre que la création d'activité. Les cas de modification, suppression ou annulation ne sont pas encore spécifiés. Il est important de décider si ces opérations feront partie du domaine à terme, car cela influencera la conception du schéma et des topics.

2. **Identifiant de l'activité fourni par l'émetteur** : L'identifiant de l'activité semble être fourni par le service initiateur (et non généré par le domaine lui-même). Il faut s'assurer qu'un mécanisme d'unicité est bien en place pour éviter les doublons, notamment en cas de rejeu d'événement.

3. **Consommateur unique aujourd'hui, mais évolutif** : Actuellement, seul le lac de données consomme cet événement. La visibilité du topic (private / internal / shared) doit être choisie en anticipant si d'autres consommateurs pourraient s'y abonner dans le futur.

4. **Fuseau horaire des dates** : Les dates de début et de fin de l'activité doivent être stockées et transmises en UTC pour garantir la cohérence entre les systèmes. Ce point est particulièrement important pour les analyses temporelles dans le lac de données.
