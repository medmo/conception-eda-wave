# Contexte métier — Livraison

## Vue d'ensemble

Le domaine Livraison gère l'acheminement de colis ou de marchandises depuis un entrepôt
ou un vendeur jusqu'au destinataire final. Il couvre le cycle de vie complet d'une livraison :
de l'affectation à un transporteur jusqu'à la confirmation de remise au client.
Ce domaine est central pour informer les autres systèmes (commandes, facturation, SAV)
de l'avancement réel des expéditions.

---

## Acteurs

### Livreur
Le livreur est la personne chargée d'acheminer physiquement le colis jusqu'au destinataire.
Il agit sur le terrain et met à jour l'état de la livraison en temps réel.

- Identifié par : **`livreurId`**

**Ce qu'il peut faire :**
- Prendre en charge une livraison (début de tournée)
- Marquer une livraison comme effectuée (remise au destinataire)
- Signaler une tentative de livraison échouée (absent, adresse incorrecte)
- Signaler un incident (colis endommagé, refus du destinataire)
- Demander une nouvelle plage horaire pour une nouvelle tentative

### Destinataire
Le destinataire est la personne ou entité qui doit recevoir le colis. Il peut interagir
avec le domaine pour modifier les conditions de livraison ou confirmer la réception.

- Identifié par : **`destinataireId`**

**Ce qu'il peut faire :**
- Confirmer la réception du colis
- Signaler un colis non reçu malgré un statut "livré"
- Modifier l'adresse ou la plage horaire de livraison (avant prise en charge)
- Autoriser un dépôt chez un voisin ou en point relais

### Système de gestion des commandes
Service amont qui déclenche le processus de livraison après confirmation d'une commande.
Il consomme les événements de livraison pour tenir le client informé.

- Identifié par : **`commandeId`**

**Ce qu'il peut faire :**
- Créer une demande de livraison
- Annuler une demande de livraison (commande annulée)
- Consulter le statut courant d'une livraison

### Transporteur / Prestataire logistique
Société ou système externe responsable de la prise en charge physique et du transport
des colis. Peut être interne (flotte propre) ou externe (sous-traitant).

- Identifié par : **`transporteurId`**

**Ce qu'il peut faire :**
- Accepter ou refuser une affectation de livraison
- Transmettre des mises à jour de statut (en transit, en cours de livraison)
- Émettre un bon de livraison signé

---

## Règles métier

### Prise en charge

| Règle | Description |
|-------|-------------|
| Affectation obligatoire | Une livraison ne peut démarrer que si elle est affectée à un livreur ou transporteur identifié. |
| Unicité de prise en charge | Un colis ne peut être pris en charge que par un seul livreur à la fois. |
| Fenêtre de livraison | Une livraison doit être associée à une plage horaire prévue avant d'être démarrée. |

### Remise au destinataire

| Règle | Description |
|-------|-------------|
| Preuve de remise obligatoire | Une livraison ne peut être marquée "effectuée" que si une preuve de remise existe (signature, photo, code de confirmation). |
| Identité vérifiée | Pour les colis à valeur élevée ou avec option signature, l'identité du destinataire doit être vérifiée. |
| Dépôt autorisé | Un colis peut être déposé chez un voisin ou en point relais uniquement si le destinataire l'a explicitement autorisé. |

### Tentative échouée

| Règle | Description |
|-------|-------------|
| Nombre de tentatives limité | Après 3 tentatives infructueuses, le colis est retourné à l'expéditeur automatiquement. |
| Délai entre tentatives | Une nouvelle tentative ne peut pas avoir lieu moins de 24 heures après la précédente. |
| Notification obligatoire | Toute tentative échouée doit déclencher une notification au destinataire et à l'expéditeur. |

### Annulation et retour

| Règle | Description |
|-------|-------------|
| Annulation avant prise en charge | Une livraison peut être annulée uniquement si le livreur ne l'a pas encore prise en charge. |
| Retour traçable | Tout retour expéditeur doit générer un événement de retour pour permettre la remise en stock ou le remboursement. |

---

## Ce qui se passe dans ce domaine

Liste des faits métier importants — les choses qui "arrivent" et qui ont de la valeur
pour le métier ou pour les autres parties du système.

| Fait métier | Quand est-ce que ça arrive ? | Qui en est à l'origine ? |
|-------------|------------------------------|--------------------------|
| Une livraison est créée | Quand le système commandes confirme qu'un colis doit être expédié | Système de gestion des commandes |
| Une livraison est affectée à un livreur | Quand le système logistique assigne le colis à un livreur ou transporteur | Système logistique / Transporteur |
| Une livraison est prise en charge | Quand le livreur démarre sa tournée et scanne le colis | Livreur |
| Une livraison est effectuée | Quand le livreur remet le colis au destinataire avec preuve de remise | Livreur |
| Une tentative de livraison échoue | Quand le livreur ne peut pas remettre le colis (absent, adresse incorrecte…) | Livreur |
| Une livraison est annulée | Quand la commande associée est annulée avant prise en charge | Système de gestion des commandes |
| Un colis est retourné à l'expéditeur | Quand le nombre maximal de tentatives est atteint ou que le destinataire refuse le colis | Système livraison / Livreur |
| Un incident est signalé | Quand le colis est endommagé ou perdu pendant le transport | Livreur / Transporteur |

---

## Points d'attention

Décisions de conception ou ambiguïtés importantes à garder en tête.

1. **Preuve de remise comme condition de l'événement "LivraisonEffectuee"** : L'événement de livraison effectuée ne doit être émis que si une preuve valide existe (signature numérique, code OTP, photo horodatée). Sans cette condition, des livraisons fictives pourraient être déclarées. La preuve doit être incluse dans le payload de l'événement ou référencée par un identifiant.

2. **Distinction entre "livraison effectuée" et "livraison confirmée par le destinataire"** : Un livreur peut marquer une livraison comme effectuée (remise physique), mais le destinataire peut ultérieurement contester. Ces deux états sont différents et pourraient justifier deux événements distincts si le domaine SAV en a besoin.

3. **Gestion des livraisons partielles** : Si une commande contient plusieurs colis, chaque colis a son propre cycle de vie. L'événement "LivraisonEffectuee" porte sur un colis identifié, pas sur la commande entière. La commande est "entièrement livrée" quand tous ses colis le sont — c'est une responsabilité du domaine commandes, pas livraison.

4. **Traçabilité de la chaîne de custody** : Pour les livraisons multi-transporteurs (handoffs), il faut pouvoir tracer chaque transfert de responsabilité. [À compléter] — décider si les événements de transfert entre transporteurs font partie du domaine livraison ou d'un sous-domaine transport.

5. **Idempotence des événements** : Le livreur peut scanner un colis plusieurs fois par erreur. Le système doit garantir qu'un même `livraisonId` + action ne génère qu'un seul événement. L'`eventId` (UUID) dans l'enveloppe permet la déduplication côté consommateurs.
