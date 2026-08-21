import frappe 
import requests 
import random 
import uuid 
from frappe.utils import now_datetime

def get_credent(phone):

    bank_name = frappe.db.get_value(
        "Bank Account",
        {"acc_no": str(phone)},
        "name"
    )

    if not bank_name:
        frappe.throw(
            f"Bank Account not found for account number {phone}"
        )

    bank = frappe.get_doc(
        "Bank Account",
        bank_name
    )

    return {
        "api_key": bank.api_key,
        "api_secret": bank.api_secret,
        "initiate_url": bank.initiate_url,
        "status_url": bank.status_url,
        "acc_no": bank.acc_no
    }
@frappe.whitelist()
def validate_otp(
    phone,
    otp,
    purchase_invoice=None,
    bank_account=None,
    receiver_no=None,
    amount=None,
    payment_type=None,
    unique_id=None
):

    stored_otp = frappe.db.get_value(
        "OTP",
        {
            "cust_phone": phone,
            "refer_id":unique_id
        },
        "otp"
    )

    log = frappe.new_doc("Error Logs")

    log.purchase_invoice = purchase_invoice
    log.bank_acc = bank_account
    log.acc_phone = phone
    log.amount = amount
    log.reciever_acc = receiver_no
    log.entered_otp = otp
    log.time = now_datetime()
    log.unique_id = unique_id

    if not stored_otp:

        log.otp_status = "Failed"
        log.msg = "No OTP found"
        log.pay_status = "Failed"

        log.insert(ignore_permissions=True)

        return {
            "success": False,
            "otp_status": "OTP verification failed",
            "message": "No OTP found"
        }

    if str(stored_otp) != str(otp):

        log.otp_status = "Failed"
        log.msg = "Invalid OTP"
        log.pay_status = "Failed"

        log.insert(ignore_permissions=True)

        return {
            "success": False,
            "otp_status": "OTP verification failed",
            "message": "Invalid OTP"
        }

    log.otp_status = "Success"
    log.msg = "OTP verified successfully"
    log.pay_status = "Pending"

    log.insert(ignore_permissions=True)

    payment = frappe.new_doc(
        "Payment Request"
    )

    payment.unique_id = unique_id
    payment.reciever_acc = receiver_no
    payment.amount = amount
    payment.payment_type = payment_type
    payment.created_at = now_datetime()
    payment.sender_acc=phone
    payment.status = "Pending"

    payment.insert(
        ignore_permissions=True
    )

    frappe.db.commit()

    return {
        "success": True,
        "otp_status": "Otp verified successfully",
        "message": "OTP verified successfully",
        "unique_id": unique_id
    }
# {    # if not receiver_no:

    #     return {
    #         "success": False,
    #         "message": "Receiver account number is empty"
    #     }

    # headers = {
    #     "Authorization":
    #         f"token {BANK_API_KEY}:{BANK_API_SECRET}"
    # }

    # payment_data = {
    #     "unique_id": unique_id,
    #     "account_number": receiver_no,
    #     "payment_status": "COMPLETED",
    #     "mode_of_payment": payment_type,
    #     "amount": amount
    # }

    # frappe.log_error(
    #     frappe.as_json(payment_data),
    #     "BANK PAYMENT REQUEST"
    # )

    # try:

    #     response = requests.post(
    #         PAYMENT_INITIATION_URL,
    #         headers=headers,
    #         data=payment_data,
    #         timeout=120
    #     )

    # except requests.RequestException as e:

    #     frappe.log_error(
    #         frappe.get_traceback(),
    #         "Bank Payment Initiation Error"
    #     )

    #     return {
    #         "success": False,
    #         "message": str(e)
    #     }

    # if response.status_code != 200:

    #     return {
    #         "success": False,
    #         "message": (
    #             f"Bank API returned HTTP "
    #             f"{response.status_code}: "
    #             f"{response.text}"
    #         )
    #     }

    # payment_result = response.json()

    # payment_status = payment_result.get(
    #     "payment_status"
    # )

    # transaction_id = payment_result.get(
    #     "transaction_id"
    # )

    # if payment_status not in [
    #     "PENDING",
    #     "INITIATED",
    #     "COMPLETED"
    # ]:

    #     return {
    #         "success": False,
    #         "message": payment_result.get(
    #             "response_message",
    #             "Payment initiation failed"
    #         ),
    #         "bank_response": payment_result
    #     }

    # payment = frappe.new_doc(
    #     "Payment Request"
    # )

    # payment.unique_id = unique_id
    # payment.reciever_acc = receiver_no
    # payment.amount = amount
    # payment.payment_type = payment_type
    # payment.created_at = now_datetime()
    # payment.status = payment_status
    # payment.transaction_id = transaction_id

    # payment.insert(
    #     ignore_permissions=True
    # )

    # frappe.db.commit()
    # log.pay_status = payment_status
    # log.transaction_id = transaction_id
    # log.pay_type = payment_type
    # log.bank_response = payment_result.get(
    #     "response_code"
    # )
    # log.bank_msg = payment_result.get(
    #     "response_message"
    # )
    # log.pay_time = now_datetime()

    # log.save(
    #     ignore_permissions=True
    # )

    # return {
    #     "success": True,
    #     "message": payment_result.get(
    #         "response_message",
    #         "Payment initiated successfully"
    #     ),
    #     "unique_id": unique_id,
    #     "payment_status": payment_status,
    #     "transaction_id": transaction_id
    # }
# }

@frappe.whitelist()
def get_payment_status(phone,unique_id):
    credentials = get_credent(phone)

    BANK_API_KEY = credentials["api_key"]
    BANK_API_SECRET = credentials["api_secret"]
    PAYMENT_INITIATION_URL = credentials["initiate_url"]
    PAYMENT_STATUS_URL = credentials["status_url"]
    payment = frappe.db.get_value(
        "Payment Request",
        {"unique_id": unique_id},
        [
            "name",
            "status",
            "transaction_id"
        ],
        as_dict=True
    )

    if not payment:

        return {
            "success": False,
            "message": "Payment not found"
        }

    headers = {
        "Authorization":
            f"token {BANK_API_KEY}:{BANK_API_SECRET}"
    }

    try:

        response = requests.post(
            PAYMENT_STATUS_URL,
            headers=headers,
            data={
                "unique_id": unique_id
            },
            timeout=10
        )

    except requests.RequestException as e:

        return {
            "success": False,
            "message": str(e)
        }

    if response.status_code != 200:

        return {
            "success": False,
            "message": (
                f"Bank API returned HTTP "
                f"{response.status_code}: "
                f"{response.text}"
            )
        }

    status_result = response.json()

    payment_status = status_result.get(
        "payment_status"
    )

    transaction_id = status_result.get(
        "transaction_id"
    )

    if transaction_id:

        frappe.db.set_value(
            "Payment Request",
            payment.name,
            "transaction_id",
            transaction_id
        )

    if payment_status:

        frappe.db.set_value(
            "Payment Request",
            payment.name,
            "status",
            payment_status
        )

    frappe.db.commit()

    return {
        "success": True,
        "payment_status": payment_status,
        "transaction_id": transaction_id,
        "message": status_result.get(
            "response_message",
            "Payment status fetched"
        )
    }

@frappe.whitelist()
def generate_otp(phone,unique_id):

    otp = str(
        random.randint(100000, 999999)
    )

    existing_otp = frappe.db.get_value(
        "OTP",
        {
            "cust_phone": phone,
            "refer_id":unique_id
        },
        "name"
    )

    if existing_otp:

        doc = frappe.get_doc(
            "OTP",
            existing_otp
        )

        doc.otp = otp

        doc.save(
            ignore_permissions=True
        )

    else:

        doc = frappe.new_doc("OTP")

        doc.cust_phone = phone
        doc.otp = otp
        doc.refer_id=unique_id
        doc.insert(
            ignore_permissions=True
        )

    frappe.db.commit()

    return {
        "success": True,
        "message": "OTP generated successfully",
        "otp": otp
    }

def initiate_pending_payments():

    payments = frappe.get_all(
        "Payment Request",
        filters={
            "status": "Pending"
        },
        fields=[
            "name",
            "unique_id",
            "sender_acc",
            "reciever_acc",
            "amount",
            "pay_type"
        ]
    )

    for payment in payments:

        try:

            bank_name = frappe.db.get_value(
                "Bank Account",
                {
                    "acc_no": str(payment.sender_acc)
                },
                "name"
            )

            if not bank_name:

                frappe.log_error(
                    f"Bank Account not found for {payment.sender_acc}",
                    "Payment Initiation"
                )

                continue

            bank = frappe.get_doc(
                "Bank Account",
                bank_name
            )

            headers = {
                "Authorization":
                    f"token {bank.api_key}:{bank.api_secret}"
            }

            payment_data = {
                "unique_id": payment.unique_id,
                "account_number": payment.reciever_acc,
                "payment_status": "PENDING",
                "mode_of_payment": payment.pay_type,
                "amount": payment.amount
            }

            frappe.log_error(
                frappe.as_json(payment_data),
                "BANK PAYMENT REQUEST"
            )

            response = requests.post(
                bank.initiate_url,
                headers=headers,
                data=payment_data,
                timeout=10
            )

            frappe.log_error(
                frappe.as_json({
                    "status_code": response.status_code,
                    "response": response.text
                }),
                "BANK INITIATION RESPONSE"
            )

            if response.status_code != 200:

                continue

            result = response.json()

            payment_status = result.get(
                "payment_status"
            )

            transaction_id = result.get(
                "transaction_id"
            )

            payment_doc = frappe.get_doc(
                "Payment Request",
                payment.name
            )

            if payment_status:
                payment_doc.status = payment_status

            if transaction_id:
                payment_doc.transaction_id = transaction_id

            payment_doc.save(
                ignore_permissions=True
            )

            frappe.db.commit()

            frappe.log_error(
                frappe.as_json({
                    "payment_request": payment.name,
                    "unique_id": payment.unique_id,
                    "status": payment_status,
                    "transaction_id": transaction_id
                }),
                "PAYMENT INITIATION SUCCESS"
            )

        except Exception:

            frappe.log_error(
                frappe.get_traceback(),
                "Payment Initiation Scheduler"
            )