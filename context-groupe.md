# Contexte métier — Groupe

## Vue d'ensemble

Le domaine **Groupe** gère la création, la publication et le cycle de vie des groupes de comptes clients. Un groupe rassemble un ensemble d'établissements (clients) sous une entité commune identifiée par un libellé et une classification (grand compte ou non, périmètre national ou régional). Ce domaine permet de suivre le parcours commercial d'un groupe, de sa qualification initiale en tant que prospect jusqu'à sa fidélisation, et de contrôler sa visibilité via un mécanisme de publication.

---

## Acteurs

### Gestionnaire de groupe
Responsable de la création, de la configuration et du cycle de vie des groupes. Il définit les caractéristiques du groupe, y rattache des établissements et pilote sa publication.

- Identifié par : **`userId`**

**Ce qu'il peut faire :**
- Créer un nouveau groupe avec ses attributs (libellé, type, parcours de fidélisation, statut grand compte)
- Publier ou dépublier un groupe
- Ajouter ou supprimer des établissements dans un groupe
- Supprimer un groupe

### Établissement
Un établissement est une entité cliente rattachée à un groupe. Il est le membre constitutif du groupe.

- Identifié par : **`etablissementId`**

**Ce qu'il peut faire :**
- Être rattaché à un groupe
- Être retiré d'un groupe

### Lac de données (Data Lake)
Système consommateur des événements du domaine groupe. Il ingère les événements pour alimenter les analyses et les reporting métier.

- Identifié par : **`data-lake`** (système)

**Ce qu'il peut faire :**
- Consommer les événements de création de groupe
- Consommer l'ensemble des événements du domaine pour construire une vision consolidée

### Système Groupe (application)
L'application ou service backend qui orchestre les opérations sur les groupes et émet les événements métier.

- Identifié par : **`groupe-service`** (système)

**Ce qu'il peut faire :**
- Créer, modifier et supprimer des groupes
- Gérer le rattachement des établissements
- Émettre les événements métier vers le bus Kafka

---

## Règles métier

### Groupe

| Règle | Description |
|-------|-------------|
| Unicité du groupe | Chaque groupe est identifié de manière unique par son identifiant système. |
| Type de groupe | Un groupe est soit de type National, soit de type Régional. Ces deux valeurs sont les seules acceptées. |
| Grand compte | Un groupe peut être qualifié de « grand compte » (oui/non). Cette qualification influe sur le traitement commercial. |
| Parcours de fidélisation | Un groupe suit un parcours en trois étapes : Prospect → Client → Client fidèle. La progression est ordonnée mais le domaine ne bloque pas les sauts d'étape (à confirmer). |
| Statut de publication | Un groupe peut être Publié ou Dépublié. Seul un groupe publié est visible pour les consommateurs externes. |

### Établissement dans un groupe

| Règle | Description |
|-------|-------------|
| Unicité de l'appartenance | Un même établissement ne devrait pas être rattaché deux fois au même groupe simultanément (à confirmer). |
| Rattachement minimal | [À compléter] (Un groupe doit-il avoir un nombre minimum d'établissements pour être publié ?) |

### Suppression

| Règle | Description |
|-------|-------------|
| Suppression d'un groupe | La suppression d'un groupe entraîne la perte de tous ses rattachements d'établissements. |
| Suppression avec établissements | [À compléter] (Peut-on supprimer un groupe qui contient encore des établissements ? Le système doit-il émettre des événements de suppression pour chaque établissement rattaché ?) |

---

## Ce qui se passe dans ce domaine

Liste des faits métier importants — les choses qui "arrivent" et qui ont de la valeur pour le métier ou pour d'autres parties du système.

| Fait métier | Quand est-ce que ça arrive ? | Qui en est à l'origine ? |
|-------------|------------------------------|--------------------------|
| Un groupe est créé | Quand un gestionnaire initialise un nouveau groupe avec ses attributs | Gestionnaire de groupe |
| Un groupe est publié | Quand un gestionnaire rend un groupe visible et actif dans le système | Gestionnaire de groupe |
| Un groupe est dépublié | Quand un gestionnaire retire un groupe de la visibilité (sans le supprimer) | Gestionnaire de groupe |
| Un établissement est rattaché à un groupe | Quand un gestionnaire associe un établissement à un groupe existant | Gestionnaire de groupe |
| Un établissement est retiré d'un groupe | Quand un gestionnaire détache un établissement du groupe | Gestionnaire de groupe |
| Un groupe est supprimé | Quand un gestionnaire supprime définitivement un groupe du système | Gestionnaire de groupe |

---

## Points d'attention

Décisions de conception ou ambiguïtés importantes à garder en tête.

1. **Cycle de vie du groupe et publication** : Le domaine distingue clairement l'existence d'un groupe (créé/supprimé) de sa visibilité (publié/dépublié). Un groupe peut exister sans être publié. Cette séparation est importante pour les consommateurs : ils ne doivent traiter que les groupes publiés dans certains contextes.

2. **Granularité des événements d'établissement** : Les événements `EtablissementRajouteDansUnGroupe` et `EtablissementSupprimeDunGroupe` sont émis à chaque opération unitaire sur un établissement. Si des opérations en masse sont envisagées (rattachement de plusieurs établissements en une seule fois), il faudra décider si un événement agrégé doit être émis ou si un événement par établissement reste la norme.

3. **Consommation ciblée par le lac de données** : Le lac de données est identifié comme consommateur de `GroupeCréé`. Il est probable qu'il consomme également les autres événements. Il est recommandé de clarifier la liste complète des consommateurs pour chaque événement afin d'adapter la visibilité des topics (private / internal / shared / external).

4. **Parcours de fidélisation et transitions** : Le parcours Prospect → Client → Client fidèle est un attribut porté par le groupe, mais le domaine n'émet pas d'événement dédié à ce changement. Si le changement de parcours doit être tracé ou consommé par d'autres domaines, il faudra envisager un événement `GroupeParcoursMisAJour` (hors scope actuel).

5. **Nommage des événements avec caractères accentués** : Les noms candidats (`GroupeCréé`, `GroupeDepublié`, etc.) contiennent des accents ou des caractères spéciaux. La convention EDA recommande un nommage en PascalCase strict sans accents pour les identifiants techniques (noms d'événements Avro, sujets Kafka). Des équivalents normalisés seront proposés lors de l'étape d'identification des événements.
