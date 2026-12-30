
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

load_dotenv()

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_email_otp(email: str, otp: str) -> bool:
    """
    Send an email verification OTP using the Brevo API.
    """

    api_key = os.getenv("BREVO_API_KEY")
    sender_email = os.getenv("BREVO_SENDER_EMAIL")
    sender_name = os.getenv("BREVO_SENDER_NAME", "Safe Ride")

    if not api_key:
        raise RuntimeError("BREVO_API_KEY is missing from environment configuration.")

    if not sender_email:
        raise RuntimeError("BREVO_SENDER_EMAIL is missing from environment configuration.")

    payload = {
        "sender": {
            "name": sender_name,
            "email": sender_email
        },
        "to": [
            {
                "email": email
            }
        ],
        "subject": "Safe Ride - Email Verification OTP",
        "htmlContent": f"""
            <div style="font-family: Arial, sans-serif; max-width: 500px;">
                <h2>Welcome to Safe Ride!</h2>
                <p>Use the following OTP to verify your email address:</p>

                <h1 style="letter-spacing: 6px;">{otp}</h1>

                <p>This OTP is valid for 5 minutes.</p>
                <p>Do not share this OTP with anyone.</p>

                <p>Regards,<br>Safe Ride Team</p>
            </div>
        """,
        "textContent": (
            f"Your Safe Ride email verification OTP is {otp}. "
            "It is valid for 5 minutes. Do not share this OTP with anyone."
        )
    }

    request = Request(
        BREVO_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json"
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=15) as response:
            return response.status in (200, 201, 202)

    except HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Brevo rejected the email request (HTTP {error.code}): "
            f"{error_body[:500]}"
        ) from None

    except URLError:
        raise RuntimeError(
            "Could not connect to Brevo. Check your internet connection."
        ) from None
