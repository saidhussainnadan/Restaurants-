"""
Payment Service - JazzCash & EasyPaisa Integration
"""
import hashlib
import json
from typing import Dict, Any
from datetime import datetime

class PaymentService:
    """Handles payment processing for JazzCash, EasyPaisa, and COD."""

    def __init__(self):
        self.jazzcash_merchant_id = "your-jazzcash-merchant-id"
        self.jazzcash_password = "your-jazzcash-password"
        self.jazzcash_return_url = "https://yourdomain.com/payment/callback"

        self.easypaisa_store_id = "your-easypaisa-store-id"
        self.easypaisa_hash_key = "your-easypaisa-hash-key"

    def generate_jazzcash_link(self, order_id: int, amount: float, customer_phone: str) -> Dict[str, Any]:
        """Generate a JazzCash payment link."""
        amount_formatted = f"{amount:.2f}"
        txn_ref = f"TXN{order_id}{datetime.now().strftime('%Y%m%d%H%M%S')}"

        payload = {
            "pp_MerchantID": self.jazzcash_merchant_id,
            "pp_Password": self.jazzcash_password,
            "pp_Amount": amount_formatted,
            "pp_TxnRefNo": txn_ref,
            "pp_MobileNumber": customer_phone,
            "pp_Description": f"Payment for Order #{order_id}",
            "pp_TxnCurrency": "PKR",
            "pp_TxnDateTime": datetime.now().strftime("%Y%m%d%H%M%S"),
            "pp_ReturnURL": self.jazzcash_return_url,
        }

        hash_string = f"{self.jazzcash_password}{self.jazzcash_merchant_id}{txn_ref}{amount_formatted}"
        payload["pp_SecureHash"] = hashlib.sha256(hash_string.encode()).hexdigest()

        payment_url = f"https://sandbox.jazzcash.com.pk/CustomerPortal/transactionmanagement/merchantform/?{txn_ref}"

        return {
            "success": True,
            "payment_url": payment_url,
            "transaction_id": txn_ref,
            "method": "jazzcash",
            "amount": amount,
            "message": "Payment link generated successfully"
        }

    def verify_jazzcash_payment(self, transaction_id: str, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verify JazzCash payment status."""
        status = response_data.get("pp_ResponseCode", "")

        if status == "000":
            return {"success": True, "status": "completed", "transaction_id": transaction_id, "message": "Payment verified"}
        else:
            return {"success": False, "status": "failed", "transaction_id": transaction_id, "message": f"Failed: {status}"}

    def generate_easypaisa_link(self, order_id: int, amount: float, customer_phone: str) -> Dict[str, Any]:
        """Generate an EasyPaisa payment link."""
        amount_formatted = f"{amount:.2f}"
        txn_ref = f"EP{order_id}{datetime.now().strftime('%Y%m%d%H%M%S')}"

        payload = {
            "storeId": self.easypaisa_store_id,
            "amount": amount_formatted,
            "orderRefNum": txn_ref,
            "mobileAccountNo": customer_phone,
        }

        hash_string = f"{self.easypaisa_store_id}{amount_formatted}{self.easypaisa_hash_key}"
        payload["merchantHashedReq"] = hashlib.sha256(hash_string.encode()).hexdigest()

        payment_url = f"https://easypay.easypaisa.com.pk/easypay/Confirm.jsf?orderRefId={txn_ref}"

        return {
            "success": True,
            "payment_url": payment_url,
            "transaction_id": txn_ref,
            "method": "easypaisa",
            "amount": amount,
            "message": "Payment link generated successfully"
        }

    def verify_easypaisa_payment(self, transaction_id: str, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verify EasyPaisa payment status."""
        status = response_data.get("responseCode", "")

        if status == "00" or status == "0000":
            return {"success": True, "status": "completed", "transaction_id": transaction_id, "message": "Payment verified"}
        else:
            return {"success": False, "status": "failed", "transaction_id": transaction_id, "message": f"Failed: {status}"}

    def create_cod_order(self, order_id: int, amount: float) -> Dict[str, Any]:
        """Create a Cash on Delivery order."""
        return {
            "success": True,
            "payment_url": None,
            "transaction_id": f"COD{order_id}",
            "method": "cod",
            "amount": amount,
            "message": "Cash on Delivery. Pay when you receive your order."
        }

    def create_payment(self, method: str, order_id: int, amount: float, customer_phone: str) -> Dict[str, Any]:
        """Create payment based on selected method."""
        if method.lower() == "jazzcash":
            return self.generate_jazzcash_link(order_id, amount, customer_phone)
        elif method.lower() == "easypaisa":
            return self.generate_easypaisa_link(order_id, amount, customer_phone)
        elif method.lower() == "cod":
            return self.create_cod_order(order_id, amount)
        else:
            return {"success": False, "message": f"Unsupported payment method: {method}"}

    def verify_payment(self, method: str, transaction_id: str, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Verify payment based on method."""
        if method.lower() == "jazzcash":
            return self.verify_jazzcash_payment(transaction_id, response_data)
        elif method.lower() == "easypaisa":
            return self.verify_easypaisa_payment(transaction_id, response_data)
        elif method.lower() == "cod":
            return {"success": True, "status": "pending", "transaction_id": transaction_id, "message": "COD - pay on delivery"}
        else:
            return {"success": False, "message": f"Unsupported payment method: {method}"}

payment_service = PaymentService()
