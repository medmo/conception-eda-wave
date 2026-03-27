# Contexte métier — Order / Payment / Notification

## Vue d'ensemble

Ce domaine couvre le flux de bout en bout qui va de la réception d'une commande client jusqu'à l'envoi d'un lien de paiement. Lorsqu'un client passe commande, ORDER-SERVICE enregistre et valide cette commande, PAYMENT-SERVICE génère une page de paiement sécurisée, et NOTIFICATION-SERVICE communique le lien au client par email, SMS ou push. Ces trois services communiquent exclusivement via des événements asynchrones sur Kafka, ce qui les rend indépendants les uns des autres.

---

## Acteurs

### Client

Le client est la personne qui passe une commande sur la plateforme. Il initie le flux et en est le destinataire final (réception du lien de paiement).

- Identifié par : **`customerId`** (UUID)

**Ce qu'il peut faire :**
- Passer une commande (déclenche l'ensemble du flux)
- Annuler une commande avant que le paiement ait été capturé
- Consulter ses commandes en cours et passées
- Mettre à jour ses préférences de notification (canal, horaires)
- Consulter l'historique de ses notifications reçues

---

### ORDER-SERVICE

Service responsable de la réception et du cycle de vie des commandes. C'est le point d'entrée du flux : il valide la commande, calcule les montants et publie les événements qui déclenchent le reste du pipeline.

- Identifié par : **`orderId`** (UUID)

**Ce qu'il peut faire :**
- Créer une commande (POST /orders)
- Confirmer une commande (PUT /orders/{id}/confirm)
- Annuler une commande (PUT /orders/{id}/cancel)
- Consulter une commande (GET /orders/{id})
- Lister les commandes d'un client (GET /orders?customerId={id})
- Publier les événements : `OrderCreated`, `OrderConfirmed`, `OrderCancelled`, `OrderExpired`
- Consommer les événements : `PaymentAccepted`, `PaymentRejected`, `StockReserved`, `StockInsufficient`

---

### PAYMENT-SERVICE

Service responsable de l'orchestration des paiements. Il réagit aux événements d'ORDER-SERVICE pour initier une session de paiement, interagit avec les PSP externes (Stripe, Adyen) et garantit l'idempotence des transactions.

- Identifié par : **`paymentId`** (UUID)

**Ce qu'il peut faire :**
- Initier un paiement (POST /payments)
- Capturer un paiement autorisé (POST /payments/{id}/capture)
- Rembourser un paiement (POST /payments/{id}/refund)
- Consulter le statut d'un paiement (GET /payments/{id})
- Publier les événements : `PaymentAccepted`, `PaymentRejected`, `PaymentCaptured`, `PaymentRefunded`
- Consommer les événements : `OrderConfirmed`, `OrderCancelled`, `RefundRequested`

---

### NOTIFICATION-SERVICE

Service responsable de l'envoi de notifications multicanal (email, SMS, push) en réaction aux événements métier. Il gère les templates, les préférences utilisateur et le respect des règles d'envoi (throttling, quiet hours).

- Identifié par : **`notificationId`** (UUID)

**Ce qu'il peut faire :**
- Envoyer une notification ad hoc (POST /notifications/send)
- Consulter les préférences de notification d'un utilisateur
- Mettre à jour les préférences de notification
- Consulter l'historique des notifications d'un utilisateur
- Publier les événements : `NotificationSent`, `NotificationFailed`, `NotificationBounced`
- Consommer les événements : `OrderConfirmed`, `OrderCancelled`, `PaymentAccepted`, `PaymentRefunded`, `ShipmentDispatched`, `AccountCreated`

---

## Règles métier

### Commande (ORDER-SERVICE)

| Règle | Description |
|-------|-------------|
| Contenu minimal | Une commande doit contenir au moins une ligne de produit pour être acceptée |
| Plafond de montant | Le montant total d'une commande ne peut pas dépasser 50 000 EUR |
| Expiration du brouillon | Une commande en état DRAFT expire automatiquement après 30 minutes sans confirmation |
| Conditions d'annulation | Une commande ne peut être annulée que si le paiement n'a pas encore été capturé |

### Paiement (PAYMENT-SERVICE)

| Règle | Description |
|-------|-------------|
| Idempotence obligatoire | Chaque requête de paiement doit inclure une clé d'idempotence pour éviter les doublons en cas de retry |
| Expiration de l'autorisation | Une autorisation de paiement expire après 7 jours si elle n'est pas capturée |
| Remboursement partiel | Un remboursement partiel est autorisé jusqu'à 90 jours après la capture |
| Représentation des montants | Les montants sont toujours exprimés en centimes (entier) pour éviter les erreurs d'arrondi liées aux décimales |

### Notification (NOTIFICATION-SERVICE)

| Règle | Description |
|-------|-------------|
| Respect des quiet hours | Aucune notification push n'est envoyée entre 22h et 8h, sauf cas d'urgence explicite |
| Throttling | Maximum 5 notifications par heure et par utilisateur pour éviter le spam |
| Emails transactionnels prioritaires | Les emails liés à une transaction (paiement, commande) sont envoyés même si l'utilisateur a désactivé les notifications marketing |
| Retry en cas d'échec | En cas d'échec d'envoi, le service retente automatiquement 3 fois avec un délai croissant (backoff exponentiel) |

---

## Ce qui se passe dans ce domaine

Liste des faits métier importants — les choses qui "arrivent" et qui ont de la valeur pour le métier ou pour d'autres parties du système.

| Fait métier | Quand est-ce que ça arrive ? | Qui en est à l'origine ? |
|-------------|------------------------------|--------------------------|
| Une commande est reçue | Quand un client soumet une commande via l'API | ORDER-SERVICE |
| Une commande est confirmée | Quand ORDER-SERVICE valide la commande (lignes, montant, stock) | ORDER-SERVICE |
| Une commande est annulée | Quand le client demande l'annulation ou qu'une règle métier l'impose | ORDER-SERVICE ou le client |
| Une commande expire | Quand une commande DRAFT n'est pas confirmée dans les 30 minutes | ORDER-SERVICE (timer) |
| Un paiement est initié | Quand PAYMENT-SERVICE reçoit l'événement de commande et crée une session de paiement | PAYMENT-SERVICE |
| Un lien de paiement est généré | Quand PAYMENT-SERVICE a produit la page de paiement chez le PSP | PAYMENT-SERVICE |
| Un paiement est accepté | Quand le PSP confirme l'autorisation du paiement | PAYMENT-SERVICE |
| Un paiement est refusé | Quand le PSP rejette la transaction (fonds insuffisants, fraude, etc.) | PAYMENT-SERVICE |
| Une notification est envoyée | Quand NOTIFICATION-SERVICE envoie le lien de paiement au client | NOTIFICATION-SERVICE |
| Une notification échoue | Quand l'envoi ne peut pas aboutir après les retries | NOTIFICATION-SERVICE |

---

## Points d'attention

Décisions de conception ou ambiguïtés importantes à garder en tête.

1. **Communication exclusivement asynchrone** : Les trois services ne s'appellent jamais directement. Toute coordination passe par des événements Kafka. Cela garantit le découplage mais implique que les erreurs doivent être gérées de manière réactive (via des événements d'échec) et non par des codes de retour HTTP.

2. **Quel événement déclenche la génération de la page de paiement ?** : La description initiale mentionne `order-received`, mais ORDER-SERVICE produit aussi `OrderConfirmed`. Il faudra décider si PAYMENT-SERVICE réagit à la création brute (`OrderCreated`) ou à la confirmation explicite (`OrderConfirmed`). Réagir à `OrderConfirmed` est plus sûr car la commande est alors validée.

3. **Quel événement déclenche la notification du lien de paiement ?** : NOTIFICATION-SERVICE consomme déjà `PaymentAccepted`, mais dans ce flux, la notification doit être envoyée avant le paiement (pour que le client puisse payer). Un événement dédié `PaymentPageGenerated` (ou `PaymentInitiated`) est probablement nécessaire pour transmettre l'URL de la page de paiement à NOTIFICATION-SERVICE.

4. **Idempotence et at-least-once delivery** : Kafka garantit la livraison au moins une fois. Chaque service consommateur doit être idempotent — notamment PAYMENT-SERVICE qui impose déjà une clé d'idempotence, et NOTIFICATION-SERVICE qui doit éviter d'envoyer deux fois le même lien au client.

5. **Gestion des pannes en cascade** : Si NOTIFICATION-SERVICE échoue à envoyer le lien de paiement, le client ne peut pas payer. Il faut prévoir une stratégie de compensation : retry automatique, dead-letter queue (DLQ), et potentiellement une interface d'administration pour le renvoi manuel.

6. **Dépendances communes non couvertes** : ORDER-SERVICE dépend de `stock-service` et `customer-service`, et PAYMENT-SERVICE dépend de `fraud-service`. Ces dépendances sont hors périmètre de ce pipeline mais peuvent retarder ou bloquer les événements produits — à anticiper dans les SLA et les scénarios de dégradation.
