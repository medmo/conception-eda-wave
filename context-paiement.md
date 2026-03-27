# Contexte métier — Paiement

## Vue d'ensemble

Le domaine Paiement gère toutes les transactions financières entre les clients et les marchands. Il prend en charge le cycle de vie complet d'un paiement : de son initiation jusqu'à sa résolution (accepté ou refusé). Ce domaine est le garant de la fiabilité des échanges d'argent et constitue un point critique du parcours d'achat.

---

## Acteurs

### Client

Le client est la personne qui initie un paiement en échange d'une commande passée auprès d'un marchand.

- Identifié par : **`clientId`**

**Ce qu'il peut faire :**
- Initier un paiement pour régler une commande
- Consulter le statut de ses paiements
- Demander l'annulation d'un paiement (selon les règles en vigueur)

### Marchand

Le marchand est l'entité (personne ou entreprise) qui reçoit le paiement en contrepartie d'une commande.

- Identifié par : **`marchandId`**

**Ce qu'il peut faire :**
- Recevoir la confirmation d'un paiement accepté
- Être informé d'un refus de paiement pour relancer le client
- Consulter l'historique des paiements liés à ses commandes

### Système de paiement (passerelle)

La passerelle de paiement est le service technique tiers qui traite les transactions bancaires et retourne le résultat (accepté ou refusé).

- Identifié par : **`gatewayId`** (ou référence de transaction externe)

**Ce qu'il peut faire :**
- Autoriser ou refuser une transaction bancaire
- Retourner un code de résultat avec un motif en cas de refus
- Générer une référence unique pour chaque transaction traitée

### Domaine Commande

Le domaine Commande est le déclencheur d'un paiement. Il fournit les informations nécessaires à l'initialisation et est notifié du résultat.

- Identifié par : **`commandeId`**

**Ce qu'il peut faire :**
- Déclencher la demande de paiement lors de la validation d'une commande
- Recevoir la notification d'acceptation ou de refus pour mettre à jour l'état de la commande

---

## Règles métier

### Paiement

| Règle | Description |
|-------|-------------|
| Unicité du paiement | Chaque paiement est identifié de manière unique par un `paiementId`. |
| Lien obligatoire à une commande | Tout paiement doit être rattaché à une commande existante via son `commandeId`. |
| Montant et devise obligatoires | Un paiement doit toujours préciser un montant (positif, non nul) et une devise (ex: EUR, USD). |
| Résultat binaire | Un paiement se termine nécessairement dans l'un des deux états : accepté ou refusé. Il n'existe pas d'état intermédiaire définitif sans résolution. |
| Immuabilité du résultat | Une fois accepté ou refusé, l'état d'un paiement ne peut pas être modifié directement — une nouvelle opération (remboursement, nouvelle tentative) doit être initiée. |

### Refus de paiement

| Règle | Description |
|-------|-------------|
| Motif de refus | Tout refus doit être accompagné d'un motif (ex: fonds insuffisants, carte expirée, fraude suspectée). |
| Nouvelle tentative | Après un refus, le client peut initier un nouveau paiement pour la même commande. |

---

## Ce qui se passe dans ce domaine

Liste des faits métier importants — les choses qui "arrivent" et qui ont de la valeur pour le métier ou pour d'autres parties du système.

| Fait métier | Quand est-ce que ça arrive ? | Qui en est à l'origine ? |
|-------------|------------------------------|--------------------------|
| Un paiement est initié | Quand un client soumet son moyen de paiement pour régler une commande | Client / Domaine Commande |
| Un paiement est accepté | Quand la passerelle de paiement confirme l'autorisation de la transaction | Passerelle de paiement |
| Un paiement est refusé | Quand la passerelle de paiement rejette la transaction (fonds insuffisants, carte invalide, fraude, etc.) | Passerelle de paiement |
| Un paiement est annulé | Quand un paiement initié est annulé avant d'être traité (ex: délai dépassé, annulation client) | Client / Système |
| Un remboursement est émis | Quand un paiement accepté doit être rétrocédé au client suite à une annulation de commande | Marchand / Système |

---

## Points d'attention

1. **Idempotence des événements** : Un même paiement ne doit jamais générer deux fois le même événement "accepté" ou "refusé". Les consommateurs downstream (ex: domaine Commande) doivent pouvoir traiter les événements de manière idempotente, car une relivraison Kafka est toujours possible.

2. **Devise et représentation du montant** : Le montant ne doit jamais être stocké ou transmis en virgule flottante (risque d'erreur d'arrondi). La convention retenue est d'utiliser un type `decimal` avec une précision explicite (ex: 18 chiffres, 6 décimales).

3. **Relation avec le domaine Commande** : Le domaine Paiement ne possède pas la commande — il y fait référence. En cas de désynchronisation (commande annulée pendant un paiement en cours), une logique de compensation devra être définie. Ce point est [À compléter] selon les décisions d'architecture entre les deux domaines.

4. **Gestion des tentatives multiples** : Une commande peut faire l'objet de plusieurs tentatives de paiement (après un refus). Le domaine doit distinguer chaque tentative via son propre `paiementId`, sans lier les événements entre eux structurellement.

5. **Visibilité des événements** : Les événements `PaiementAccepte` et `PaiementRefuse` sont susceptibles d'être consommés par des domaines externes (Commande, Notification, Comptabilité, Fraude). Leur visibilité doit être définie comme `shared` ou `internal` selon les frontières organisationnelles retenues.
