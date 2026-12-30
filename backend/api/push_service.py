import json
import threading
from django.conf import settings
from .models import PushSubscription


def _send_push_sync(user_id, title, body, data=None):
    """Execute Web Push delivery synchronously inside a background thread."""
    try:
        from pywebpush import webpush, WebPushException  # type: ignore[import-not-found]
    except ImportError:
        print("Web Push skipped: pywebpush is not installed.")
        return False

    vapid_private_key = getattr(settings, 'VAPID_PRIVATE_KEY', None)
    vapid_admin_email = getattr(settings, 'VAPID_ADMIN_EMAIL', 'mailto:admin@example.com')

    if not vapid_private_key:
        return False

    payload = json.dumps({
        'title': title,
        'body': body,
        'data': data or {},
    })

    subscriptions = list(PushSubscription.objects.filter(user_id=user_id))
    if not subscriptions:
        return False

    success = False
    for sub in subscriptions:
        sub_info = {
            'endpoint': sub.endpoint,
            'keys': {
                'p256dh': sub.p256dh,
                'auth': sub.auth,
            },
        }
        try:
            webpush(
                subscription_info=sub_info,
                data=payload,
                vapid_private_key=vapid_private_key,
                vapid_claims={"sub": vapid_admin_email},
                ttl=86400,
            )
            success = True
        except WebPushException as ex:
            if ex.response is not None and ex.response.status_code in (404, 410):
                sub.delete()
            else:
                print(f"Web Push Error for user {user_id}: {repr(ex)}")
        except Exception as ex:
            print(f"Web Push unexpected error for user {user_id}: {repr(ex)}")

    return success


def send_web_push(user, title, body, data=None):
    """Send a Web Push notification to all registered devices for a user asynchronously."""
    if not user:
        return False
    user_id = getattr(user, 'pk', user)
    t = threading.Thread(
        target=_send_push_sync,
        args=(user_id, title, body, data),
        daemon=True,
    )
    t.start()
    return True


def broadcast_push_to_roles(roles, title, body, data=None, company_id=None, exclude_user_id=None):
    """Send a Web Push notification asynchronously to active users in the given roles (scoped to company)."""
    from core.models import User

    role_list = [roles] if isinstance(roles, str) else list(roles)
    qs = User.objects.filter(role__in=role_list, active=True)
    if company_id is not None:
        qs = qs.filter(companyid_id=company_id)
    if exclude_user_id is not None:
        qs = qs.exclude(pk=exclude_user_id)

    user_ids = list(qs.values_list('pk', flat=True).distinct())
    if not user_ids:
        return False

    def _run_batch():
        for uid in user_ids:
            _send_push_sync(uid, title, body, data)

    t = threading.Thread(target=_run_batch, daemon=True)
    t.start()
    return True


def broadcast_push_to_role(role, title, body, data=None, company_id=None, exclude_user_id=None):
    """Backward-compatible wrapper around broadcast_push_to_roles."""
    return broadcast_push_to_roles(
        [role],
        title,
        body,
        data=data,
        company_id=company_id,
        exclude_user_id=exclude_user_id,
    )
