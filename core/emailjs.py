
"""EmailJS helpers used by the FAST CARS Django application."""

import requests
from django.conf import settings


EMAILJS_API_URL = 'https://api.emailjs.com/api/v1.0/email/send'


class EmailJSError(Exception):
    """Raised when an EmailJS message cannot be sent."""


class EmailJSConfigurationError(EmailJSError):
    """Raised when the required EmailJS settings are missing."""


def _send_template(template_id, template_params):
    """Send a configured EmailJS template. Internal helper; use a named wrapper."""

    required_settings = {
        'EMAILJS_SERVICE_ID': settings.EMAILJS_SERVICE_ID,
        'EMAILJS_PUBLIC_KEY': settings.EMAILJS_PUBLIC_KEY,
        'template_id': template_id,
    }

    missing = [name for name, value in required_settings.items() if not value]

    if missing:
        raise EmailJSConfigurationError(
            'EmailJS is not fully configured. Missing: ' + ', '.join(missing)
        )

    if not isinstance(template_params, dict):
        raise TypeError('template_params must be a dictionary.')

    payload = {
        'service_id': settings.EMAILJS_SERVICE_ID,
        'template_id': template_id,
        'user_id': settings.EMAILJS_PUBLIC_KEY,
        'template_params': template_params,
    }

    try:
        response = requests.post(
            EMAILJS_API_URL,
            json=payload,
            timeout=15
        )
        response.raise_for_status()

    except requests.RequestException as exc:
        # Do not expose credentials or the complete request payload.
        status_code = getattr(
            getattr(exc, 'response', None),
            'status_code',
            None
        )

        if status_code:
            raise EmailJSError(
                f'EmailJS request failed with HTTP status {status_code}.'
            ) from exc

        raise EmailJSError(
            'Could not reach EmailJS. Check the connection and try again.'
        ) from exc

    return True



def send_otp_email(recipient_email, passcode, expiry_time):
    """Send an OTP using the configured OTP template.

    The template must contain variables named: email, passcode, and time.
    """

    return _send_template(
        settings.EMAILJS_OTP_TEMPLATE_ID,
        {
            'email': str(recipient_email),
            'passcode': str(passcode),
            'time': str(expiry_time),
        },
    )





def send_rental_summary_email(
        *,
        recipient_email,
        customer_name,
        booking_number,
        booking_status,
        car_name,
        registration_number,
        pickup_datetime,
        dropoff_datetime,
        pickup_location,
        rental_days,
        daily_rate,
        total_amount,
        payment_method,
):
    """Send the existing FAST CARS rental summary template."""

    template_params = {
        'customer_email': str(recipient_email),
        'customer_name': str(customer_name),
        'booking_number': str(booking_number),
        'booking_status': str(booking_status),
        'car_name': str(car_name),
        'registration_number': str(registration_number),
        'pickup_datetime': str(pickup_datetime),
        'return_datetime': str(dropoff_datetime),
        'pickup_location': str(pickup_location),
        'rental_days': str(rental_days),
        'daily_rate': str(daily_rate),
        'total_amount': str(total_amount),
        'payment_method': str(payment_method),
    }

    return _send_template(
        settings.EMAILJS_RENTAL_TEMPLATE_ID,
        template_params,
    )
