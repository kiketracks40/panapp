import requests
from django.conf import settings

class WompiPaymentService:
    def __init__(self):
        self.public_key = settings.WOMPI_PUBLIC_KEY
        self.private_key = settings.WOMPI_PRIVATE_KEY
        self.base_url = "https://production.wompi.co/v1"
    
    def create_payment_source(self, card_data):
        """Crear fuente de pago con tarjeta"""
        url = f"{self.base_url}/payment_sources"
        headers = {
            "Authorization": f"Bearer {self.public_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "type": "CARD",
            "card": {
                "number": card_data['number'],
                "cvc": card_data['cvc'],
                "exp_month": card_data['exp_month'],
                "exp_year": card_data['exp_year'],
                "card_holder": card_data['holder_name']
            }
        }
        
        response = requests.post(url, json=data, headers=headers)
        return response.json()
    
    def create_transaction(self, order, payment_source_id):
        """Crear transacción de pago"""
        url = f"{self.base_url}/transactions"
        headers = {
            "Authorization": f"Bearer {self.private_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "amount_in_cents": int(order.total_amount * 100),
            "currency": "COP",
            "customer_email": order.user.email,
            "payment_source_id": payment_source_id,
            "reference": f"order_{order.id}",
            "payment_method": {
                "type": "CARD"
            }
        }
        
        response = requests.post(url, json=data, headers=headers)
        return response.json()

class NequiPaymentService:
    def __init__(self):
        self.client_id = settings.NEQUI_CLIENT_ID
        self.client_secret = settings.NEQUI_CLIENT_SECRET
        self.base_url = "https://api.nequi.com.co"
    
    def create_payment_request(self, order):
        """Crear solicitud de pago Nequi"""
        # Implementar integración con API de Nequi
        pass