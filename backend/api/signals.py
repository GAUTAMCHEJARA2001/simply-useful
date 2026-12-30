from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from api.models import (
    Lead,
    LeadFollowUp,
    Order,
    RtgsPaymentRequest,
    Expense,
    PartyOnboardingRequest,
    CreditNoteDiscountRequest,
    LedgerRequest,
    PaymentReceipt,
    DailyPlanTask,
)
from django.core.cache import cache


def _safe_push_roles(roles, title, body, url='/', company_id=None, exclude_user_id=None, tag=None):
    try:
        from api.push_service import broadcast_push_to_roles
        broadcast_push_to_roles(
            roles,
            title,
            body,
            data={'url': url, 'tag': tag or url},
            company_id=company_id,
            exclude_user_id=exclude_user_id,
        )
    except Exception as e:
        print("Failed to send role push:", e)


def _safe_push_user(user_id, title, body, url='/', tag=None):
    if not user_id:
        return
    try:
        from api.push_service import send_web_push
        send_web_push(
            user_id,
            title,
            body,
            data={'url': url, 'tag': tag or url},
        )
    except Exception as e:
        print("Failed to send user push:", e)


@receiver(post_save, sender=Lead)
@receiver(post_delete, sender=Lead)
def invalidate_lead_cache(sender, instance, **kwargs):
    from api.services.cache_keys import CRMCacheKeys
    cache.delete(CRMCacheKeys.dashboard(instance.companyid_id))


@receiver(post_save, sender=LeadFollowUp)
@receiver(post_delete, sender=LeadFollowUp)
def invalidate_followup_cache(sender, instance, **kwargs):
    if instance.lead:
        from api.services.cache_keys import CRMCacheKeys
        cache.delete(CRMCacheKeys.dashboard(instance.lead.companyid_id))


@receiver(pre_save, sender=Order)
def log_order_status_event(sender, instance, **kwargs):
    from api.services.event_logger import log_operational_event

    short_id = str(instance.id)[-6:].upper()

    if instance._state.adding:
        log_operational_event('Order', instance.id, 'None', instance.status, instance.soemail_id, instance.companyid_id)
        if instance.status == 'Pending':
            _safe_push_roles(
                ['ADMIN', 'SUPERADMIN', 'DIRECTOR'],
                'New Order Pending',
                f"Order #{short_id} is awaiting approval.",
                url='/sales/orders',
                company_id=instance.companyid_id,
                tag=f'order-{instance.id}',
            )
        elif instance.status == 'Approved':
            _safe_push_roles(
                ['INVENTORY', 'PRODUCTION'],
                'New Dispatch Request',
                f"Order #{short_id} approved and ready for dispatch.",
                url='/sales/orders',
                company_id=instance.companyid_id,
                tag=f'order-apprv-{instance.id}',
            )
        return

    try:
        old_instance = Order.objects.get(pk=instance.pk)
        if old_instance.status != instance.status:
            log_operational_event('Order', instance.id, old_instance.status, instance.status, instance.soemail_id, instance.companyid_id)
            if instance.status == 'Pending':
                _safe_push_roles(
                    ['ADMIN', 'SUPERADMIN', 'DIRECTOR'],
                    'New Order Pending',
                    f"Order #{short_id} is awaiting approval.",
                    url='/sales/orders',
                    company_id=instance.companyid_id,
                    tag=f'order-{instance.id}',
                )
            elif instance.status == 'Approved':
                _safe_push_roles(
                    ['INVENTORY', 'PRODUCTION'],
                    'New Dispatch Request',
                    f"Order #{short_id} approved and ready for dispatch.",
                    url='/sales/orders',
                    company_id=instance.companyid_id,
                    tag=f'order-apprv-{instance.id}',
                )
    except Order.DoesNotExist:
        pass


@receiver(pre_save, sender=Lead)
def log_lead_status_event(sender, instance, **kwargs):
    from api.services.event_logger import log_operational_event

    if instance._state.adding:
        log_operational_event('Lead', instance.id, 'None', instance.status, instance.assigned_to_id or 'unassigned', instance.companyid_id)
        return

    try:
        old_instance = Lead.objects.get(pk=instance.pk)
        if old_instance.status != instance.status:
            log_operational_event('Lead', instance.id, old_instance.status, instance.status, instance.assigned_to_id or 'unassigned', instance.companyid_id)
    except Lead.DoesNotExist:
        pass


@receiver(pre_save, sender=RtgsPaymentRequest)
def push_rtgs_request_event(sender, instance, **kwargs):
    if instance._state.adding:
        if instance.status == 'PENDING':
            _safe_push_roles(
                ['SUPERADMIN', 'DIRECTOR'],
                f'RTGS Approval: {instance.beneficiary_name}',
                f"{instance.approval_code} · ₹{float(instance.amount):,.0f} awaiting approval",
                url='/finance/rtgs-hub',
                company_id=instance.companyid_id,
                exclude_user_id=instance.requested_by_id,
                tag=f'rtgs-{instance.id}',
            )
        return

    try:
        old = RtgsPaymentRequest.objects.get(pk=instance.pk)
        if old.status != instance.status and instance.status in ('APPROVED', 'REJECTED'):
            label = 'Approved (PDF Unlocked)' if instance.status == 'APPROVED' else 'Rejected'
            _safe_push_user(
                instance.requested_by_id,
                f'RTGS {label}: {instance.approval_code}',
                f"{instance.beneficiary_name} · ₹{float(instance.amount):,.0f}",
                url='/finance/rtgs-hub',
                tag=f'rtgs-status-{instance.id}',
            )
    except RtgsPaymentRequest.DoesNotExist:
        pass


@receiver(post_save, sender=Expense)
def push_expense_created(sender, instance, created, **kwargs):
    if created and (instance.status or '').upper() == 'PENDING':
        _safe_push_roles(
            ['ADMIN', 'SUPERADMIN', 'DIRECTOR', 'HR'],
            'New Expense Claim',
            f"{instance.category} · ₹{float(instance.amount):,.0f} awaiting review",
            url='/hr/manage?tab=expenses',
            company_id=instance.companyid_id,
            tag=f'expense-{instance.id}',
        )


@receiver(post_save, sender=PartyOnboardingRequest)
def push_onboarding_created(sender, instance, created, **kwargs):
    if created and instance.status == 'PENDING':
        _safe_push_roles(
            ['ADMIN', 'SUPERADMIN', 'DIRECTOR'],
            f'New Onboarding: {instance.party_name}',
            f"{instance.party_type} KYC awaiting verification",
            url='/admin/onboarding',
            company_id=instance.companyid_id,
            exclude_user_id=instance.submitted_by_id,
            tag=f'onboarding-{instance.id}',
        )


@receiver(pre_save, sender=CreditNoteDiscountRequest)
def push_cn_discount_event(sender, instance, **kwargs):
    if instance._state.adding:
        if instance.status == 'PENDING':
            _safe_push_roles(
                ['SUPERADMIN', 'DIRECTOR'],
                f'CN / Discount Approval: {instance.party_name}',
                f"{instance.request_type.replace('_', ' ')} · ₹{float(instance.amount):,.0f} awaiting approval",
                url='/finance/cn-requests',
                company_id=instance.companyid_id,
                exclude_user_id=instance.requested_by_id,
                tag=f'cn-{instance.id}',
            )
        return

    try:
        old = CreditNoteDiscountRequest.objects.get(pk=instance.pk)
        if old.status != instance.status and instance.status in ('APPROVED', 'REJECTED'):
            _safe_push_user(
                instance.requested_by_id,
                f'CN Request {instance.status.title()}: {instance.party_name}',
                f"₹{float(instance.amount):,.0f} · {instance.request_id}",
                url='/finance/cn-requests',
                tag=f'cn-status-{instance.id}',
            )
    except CreditNoteDiscountRequest.DoesNotExist:
        pass


@receiver(pre_save, sender=LedgerRequest)
def push_ledger_request_event(sender, instance, **kwargs):
    if instance._state.adding:
        if instance.status == 'PENDING':
            _safe_push_roles(
                ['ADMIN', 'SUPERADMIN', 'DIRECTOR'],
                f'Ledger Request: {instance.party_name}',
                f"{instance.document_type} requested",
                url='/admin/ledger-requests',
                exclude_user_id=instance.requested_by_id,
                tag=f'ledger-req-{instance.id}',
            )
        return

    try:
        old = LedgerRequest.objects.get(pk=instance.pk)
        if old.status != instance.status and instance.status in ('COMPLETED', 'REJECTED'):
            _safe_push_user(
                instance.requested_by_id,
                f'Ledger Request {instance.status.title()}',
                f"{instance.party_name} ({instance.document_type})",
                url='/admin/ledger-requests',
                tag=f'ledger-req-status-{instance.id}',
            )
    except LedgerRequest.DoesNotExist:
        pass


@receiver(post_save, sender=PaymentReceipt)
def push_payment_receipt_created(sender, instance, created, **kwargs):
    if created and instance.status == 'PENDING':
        _safe_push_roles(
            ['ADMIN', 'SUPERADMIN', 'DIRECTOR'],
            f'Payment Verification: {instance.party_name}',
            f"₹{float(instance.amount):,.0f} via {instance.payment_mode}",
            url='/admin/payments',
            company_id=instance.companyid_id,
            exclude_user_id=instance.submitted_by_id,
            tag=f'payment-{instance.id}',
        )


@receiver(post_save, sender=DailyPlanTask)
def push_planner_task_assigned(sender, instance, created, **kwargs):
    if created and instance.assigned_by_id and instance.assigned_by_id != instance.user_id:
        _safe_push_user(
            instance.user_id,
            'New Planner Task Assigned',
            f"{instance.title} ({instance.plan_date})",
            url='/planner',
            tag=f'planner-{instance.id}',
        )
