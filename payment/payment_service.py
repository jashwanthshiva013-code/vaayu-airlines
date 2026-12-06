# --------------------------------
# TEST PAYMENT SERVICE
# --------------------------------

def make_test_payment(amount):
    """
    Simulate a payment.
    No real money is involved.
    """

    if amount <= 0:
        return {
            "status": "failed",
            "message": "Invalid payment amount."
        }

    return {
        "status": "success",
        "amount": amount,
        "payment_id": "TESTPAY123456",
        "message": "Test payment successful."
    }


# --------------------------------
# TEST
# --------------------------------

if __name__ == "__main__":

    result = make_test_payment(5000)

    print("Payment Result:")
    print(result)# --------------------------------
# TEST PAYMENT SERVICE
# --------------------------------

def make_test_payment(amount):
    """
    Simulate a payment.
    No real money is involved.
    """

    if amount <= 0:
        return {
            "status": "failed",
            "message": "Invalid payment amount."
        }

    return {
        "status": "success",
        "amount": amount,
        "payment_id": "TESTPAY123456",
        "message": "Test payment successful."
    }


# --------------------------------
# TEST
# --------------------------------

if __name__ == "__main__":

    result = make_test_payment(5000)

    print("Payment Result:")
    print(result)