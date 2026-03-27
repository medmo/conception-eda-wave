#!/usr/bin/env python3
"""
Script pour récupérer et décrire un composant applicatif via une API mockée.
Usage: python gxx.py <component_name>
"""

import sys
import json
from typing import Dict, Any


# ============================================================================
# MOCK DATA - Simulation de réponses API (composants applicatifs)
# ============================================================================

MOCK_API_DATA = {
    "ORDER-SERVICE": {
        "code": "ORDER-SERVICE",
        "name": "Service Commande",
        "type": "Microservice",
        "version": "3.2.1",
        "description": "Gère le cycle de vie des commandes clients, de la création à la confirmation. Responsable de la validation métier, du calcul des totaux et de l'orchestration avec le paiement et le stock.",
        "category": "Core Business",
        "status": "active",
        "domain": "Commande",
        "bounded_context": "Order Management",
        "apis_exposed": [
            "POST /orders — Créer une commande",
            "GET /orders/{id} — Consulter une commande",
            "PUT /orders/{id}/confirm — Confirmer une commande",
            "PUT /orders/{id}/cancel — Annuler une commande",
            "GET /orders?customerId={id} — Lister les commandes d'un client"
        ],
        "events_produced": [
            "OrderCreated",
            "OrderConfirmed",
            "OrderCancelled",
            "OrderExpired"
        ],
        "events_consumed": [
            "PaymentAccepted",
            "PaymentRejected",
            "StockReserved",
            "StockInsufficient"
        ],
        "data_entities": [
            {"name": "Order", "key": "orderId (UUID)", "description": "Agrégat principal — contient les lignes, le statut et les montants"},
            {"name": "OrderLine", "key": "lineId (UUID)", "description": "Ligne de commande avec référence produit, quantité et prix unitaire"},
            {"name": "OrderStatus", "key": "—", "description": "Enum: DRAFT, PENDING_PAYMENT, CONFIRMED, CANCELLED, EXPIRED"}
        ],
        "business_rules": [
            "Une commande doit contenir au moins 1 ligne",
            "Le montant total ne peut pas dépasser 50 000 EUR",
            "Une commande DRAFT expire après 30 minutes sans confirmation",
            "L'annulation n'est possible que si le paiement n'a pas encore été capturé"
        ],
        "dependencies": ["payment-service", "stock-service", "customer-service", "notification-service"],
        "infrastructure": {
            "database": "PostgreSQL 15",
            "message_broker": "Kafka (cluster shared-events)",
            "cache": "Redis (sessions & idempotency keys)"
        },
        "sla": {
            "availability": "99.95%",
            "latency_p99": "200ms",
            "throughput": "500 req/s"
        },
        "team_owner": "Equipe Commande"
    },
    "PAYMENT-SERVICE": {
        "code": "PAYMENT-SERVICE",
        "name": "Service Paiement",
        "type": "Microservice",
        "version": "2.8.0",
        "description": "Orchestre les flux de paiement : autorisation, capture et remboursement. Interface avec les PSP externes (Stripe, Adyen). Garantit l'idempotence des transactions.",
        "category": "Core Business",
        "status": "active",
        "domain": "Paiement",
        "bounded_context": "Payment Processing",
        "apis_exposed": [
            "POST /payments — Initier un paiement",
            "POST /payments/{id}/capture — Capturer un paiement autorisé",
            "POST /payments/{id}/refund — Rembourser un paiement",
            "GET /payments/{id} — Consulter le statut d'un paiement"
        ],
        "events_produced": [
            "PaymentAccepted",
            "PaymentRejected",
            "PaymentCaptured",
            "PaymentRefunded"
        ],
        "events_consumed": [
            "OrderConfirmed",
            "OrderCancelled",
            "RefundRequested"
        ],
        "data_entities": [
            {"name": "Payment", "key": "paymentId (UUID)", "description": "Transaction de paiement avec montant, devise et statut"},
            {"name": "PaymentMethod", "key": "methodId", "description": "Moyen de paiement tokenisé (CB, virement, wallet)"},
            {"name": "PaymentStatus", "key": "—", "description": "Enum: INITIATED, AUTHORIZED, CAPTURED, REFUSED, REFUNDED"}
        ],
        "business_rules": [
            "Chaque requête de paiement doit être idempotente (clé d'idempotence obligatoire)",
            "L'autorisation expire après 7 jours si non capturée",
            "Le remboursement partiel est autorisé jusqu'à 90 jours après la capture",
            "Les montants en devise sont toujours exprimés en centimes (integer) pour éviter les erreurs d'arrondi"
        ],
        "dependencies": ["stripe-adapter", "adyen-adapter", "fraud-service"],
        "infrastructure": {
            "database": "PostgreSQL 15",
            "message_broker": "Kafka (cluster shared-events)",
            "cache": "Redis (idempotency keys, rate limiting)"
        },
        "sla": {
            "availability": "99.99%",
            "latency_p99": "500ms",
            "throughput": "300 req/s"
        },
        "team_owner": "Equipe Paiement"
    },
    "STOCK-SERVICE": {
        "code": "STOCK-SERVICE",
        "name": "Service Stock",
        "type": "Microservice",
        "version": "1.9.4",
        "description": "Gère les niveaux de stock, les réservations temporaires et les mouvements d'entrée/sortie. Fournit une vue en temps réel de la disponibilité produit.",
        "category": "Core Business",
        "status": "active",
        "domain": "Stock",
        "bounded_context": "Inventory Management",
        "apis_exposed": [
            "GET /stock/{productId} — Consulter le stock disponible",
            "POST /stock/reserve — Réserver du stock pour une commande",
            "POST /stock/release — Libérer une réservation",
            "POST /stock/adjust — Ajustement manuel (entrée/sortie)"
        ],
        "events_produced": [
            "StockReserved",
            "StockInsufficient",
            "StockReleased",
            "StockLevelCritical",
            "StockAdjusted"
        ],
        "events_consumed": [
            "OrderCreated",
            "OrderCancelled",
            "ShipmentDispatched",
            "ReturnReceived"
        ],
        "data_entities": [
            {"name": "StockLevel", "key": "productId", "description": "Niveau de stock par produit : disponible, réservé, en transit"},
            {"name": "Reservation", "key": "reservationId (UUID)", "description": "Réservation temporaire liée à une commande, avec TTL"},
            {"name": "StockMovement", "key": "movementId (UUID)", "description": "Trace d'un mouvement de stock (entrée, sortie, ajustement)"}
        ],
        "business_rules": [
            "Une réservation expire après 15 minutes si la commande n'est pas confirmée",
            "Le stock disponible = stock physique - stock réservé",
            "Une alerte StockLevelCritical est émise quand le stock passe sous le seuil de réapprovisionnement",
            "Les ajustements manuels nécessitent une raison obligatoire et sont audités"
        ],
        "dependencies": ["warehouse-service", "product-catalog"],
        "infrastructure": {
            "database": "PostgreSQL 15",
            "message_broker": "Kafka (cluster shared-events)",
            "cache": "Redis (stock levels hot cache)"
        },
        "sla": {
            "availability": "99.95%",
            "latency_p99": "100ms",
            "throughput": "1000 req/s"
        },
        "team_owner": "Equipe Logistique"
    },
    "NOTIFICATION-SERVICE": {
        "code": "NOTIFICATION-SERVICE",
        "name": "Service Notification",
        "type": "Microservice",
        "version": "2.1.0",
        "description": "Envoie des notifications multicanal (email, SMS, push) en réaction aux événements métier. Gère les templates, les préférences utilisateur et le throttling.",
        "category": "Support",
        "status": "active",
        "domain": "Notification",
        "bounded_context": "Notification Delivery",
        "apis_exposed": [
            "POST /notifications/send — Envoyer une notification ad hoc",
            "GET /notifications/{userId}/preferences — Consulter les préférences",
            "PUT /notifications/{userId}/preferences — Mettre à jour les préférences",
            "GET /notifications/{userId}/history — Historique des notifications"
        ],
        "events_produced": [
            "NotificationSent",
            "NotificationFailed",
            "NotificationBounced"
        ],
        "events_consumed": [
            "OrderConfirmed",
            "OrderCancelled",
            "PaymentAccepted",
            "PaymentRefunded",
            "ShipmentDispatched",
            "AccountCreated"
        ],
        "data_entities": [
            {"name": "Notification", "key": "notificationId (UUID)", "description": "Notification envoyée avec canal, statut et contenu"},
            {"name": "Template", "key": "templateCode", "description": "Template de notification avec variables dynamiques"},
            {"name": "UserPreferences", "key": "userId", "description": "Canaux activés/désactivés par l'utilisateur et quiet hours"}
        ],
        "business_rules": [
            "Respecter les quiet hours de l'utilisateur (pas de push entre 22h et 8h sauf urgence)",
            "Maximum 5 notifications par heure par utilisateur (throttling)",
            "Les emails transactionnels sont envoyés même si l'utilisateur a désactivé les notifications marketing",
            "Retry automatique 3 fois en cas d'échec d'envoi, avec backoff exponentiel"
        ],
        "dependencies": ["sendgrid-adapter", "twilio-adapter", "firebase-adapter", "customer-service"],
        "infrastructure": {
            "database": "PostgreSQL 15",
            "message_broker": "Kafka (cluster shared-events)",
            "cache": "Redis (rate limiting, template cache)"
        },
        "sla": {
            "availability": "99.9%",
            "latency_p99": "1000ms",
            "throughput": "200 req/s"
        },
        "team_owner": "Equipe Plateforme"
    }
}


# ============================================================================
# API CLIENT (Mockée)
# ============================================================================

class ComponentAPI:
    """Client API mocké pour récupérer les données des composants applicatifs."""

    @staticmethod
    def get_component(component_name: str) -> Dict[str, Any]:
        """
        Appelle l'API pour récupérer un composant applicatif.

        Args:
            component_name: Nom du composant (ex: "ORDER-SERVICE")

        Returns:
            Dict contenant les données du composant

        Raises:
            ValueError: Si le composant n'existe pas
        """
        if component_name not in MOCK_API_DATA:
            raise ValueError(f"Composant '{component_name}' non trouvé dans l'API")

        print(f"[OK] API Call: GET /api/components/{component_name}", file=sys.stderr)
        return MOCK_API_DATA[component_name]


# ============================================================================
# DESCRIPTION FORMATTER
# ============================================================================

def format_description(data: Dict[str, Any]) -> str:
    """
    Formate les données du composant applicatif en description détaillée.
    """
    lines = []

    # Header
    lines.append("=" * 70)
    lines.append(f"COMPOSANT APPLICATIF: {data['name']}")
    lines.append("=" * 70)
    lines.append("")

    # Informations générales
    lines.append("INFORMATIONS GENERALES")
    lines.append(f"  Code:             {data['code']}")
    lines.append(f"  Type:             {data['type']}")
    lines.append(f"  Domaine:          {data['domain']}")
    lines.append(f"  Bounded Context:  {data['bounded_context']}")
    lines.append(f"  Version:          {data['version']}")
    lines.append(f"  Statut:           {data['status']}")
    lines.append(f"  Equipe:           {data['team_owner']}")
    lines.append("")
    lines.append(f"  Description:")
    lines.append(f"  {data['description']}")
    lines.append("")

    # APIs exposées
    apis = data.get('apis_exposed', [])
    if apis:
        lines.append("APIs EXPOSEES")
        for api in apis:
            lines.append(f"  - {api}")
        lines.append("")

    # Événements produits
    events_out = data.get('events_produced', [])
    if events_out:
        lines.append("EVENEMENTS PRODUITS")
        for event in events_out:
            lines.append(f"  - {event}")
        lines.append("")

    # Événements consommés
    events_in = data.get('events_consumed', [])
    if events_in:
        lines.append("EVENEMENTS CONSOMMES")
        for event in events_in:
            lines.append(f"  - {event}")
        lines.append("")

    # Entités de données
    entities = data.get('data_entities', [])
    if entities:
        lines.append("ENTITES DE DONNEES")
        for entity in entities:
            lines.append(f"  - {entity['name']} (cle: {entity['key']})")
            lines.append(f"    {entity['description']}")
        lines.append("")

    # Règles métier
    rules = data.get('business_rules', [])
    if rules:
        lines.append("REGLES METIER")
        for rule in rules:
            lines.append(f"  - {rule}")
        lines.append("")

    # Dépendances
    deps = data.get('dependencies', [])
    if deps:
        lines.append("DEPENDANCES")
        for dep in deps:
            lines.append(f"  - {dep}")
        lines.append("")

    # Infrastructure
    infra = data.get('infrastructure', {})
    if infra:
        lines.append("INFRASTRUCTURE")
        for key, value in infra.items():
            lines.append(f"  - {key}: {value}")
        lines.append("")

    # SLA
    sla = data.get('sla', {})
    if sla:
        lines.append("SLA")
        for key, value in sla.items():
            lines.append(f"  - {key}: {value}")
        lines.append("")

    lines.append("=" * 70)

    return "\n".join(lines)


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Fonction principale."""
    if len(sys.argv) != 2:
        print("Usage: python gxx.py <component_name>")
        print("\nComposants applicatifs disponibles:")
        for code in sorted(MOCK_API_DATA.keys()):
            print(f"  - {code}: {MOCK_API_DATA[code]['name']} ({MOCK_API_DATA[code]['domain']})")
        sys.exit(1)

    component_name = sys.argv[1].upper()

    try:
        component_data = ComponentAPI.get_component(component_name)
        description = format_description(component_data)
        print(description)

    except ValueError as e:
        print(f"Erreur: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
