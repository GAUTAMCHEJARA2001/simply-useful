import uuid
from typing import Optional, Dict, Any
from django.db import transaction
from django.utils import timezone
from api.models import Expense
from core.models import User
from api.serializers import ExpenseSerializer

class ExpenseService:
    """
    Service Layer encapsulating all business logic for Employee Expenses & Claims.
    Handles verification, status transitions, role permission validation, and activity logging.
    """

    VALID_CATEGORIES = {
        'Travel', 'Food', 'Accommodation', 'Fuel', 'Phone',
        'Vehicle Maintenance', 'Toll / Parking', 'Stationery',
        'Client Entertainment', 'Other'
    }
    VALID_STATUSES = {'PENDING', 'APPROVED', 'REJECTED', 'PAID'}
    ALLOWED_REVIEW_ROLES = {'ADMIN', 'SUPERADMIN', 'HR', 'DIRECTOR', 'VP'}

    @classmethod
    def get_expenses_for_user(cls, user: User, company_id: Optional[str] = None):
        """
        Retrieves expenses scoped by company and filtered by role.
        Sales Officers can only inspect their own expenses, while HR/Admins see all.
        """
        qs = Expense.objects.filter(companyid_id=company_id) if company_id else Expense.objects.all()
        user_role = (getattr(user, 'role', '') or '').upper()
        SALES_ROLES = {'SALES', 'SALES_EXECUTIVE', 'SALES_OFFICER', 'SALES OFFICER', 'SO', 'FIELD_OFFICER'}
        
        if user_role in SALES_ROLES and getattr(user, 'email', None):
            qs = qs.filter(soemail=user.email)
            
        return qs.order_by('-date')

    @classmethod
    @transaction.atomic
    def submit_expense(cls, user: User, data: Dict[str, Any], company_id: Optional[str] = None) -> Expense:
        """
        Validates and registers a new expense claim.
        Enforces positive amount, valid category, and auto-logs the action.
        """
        amount = float(data.get('amount') or 0.0)
        if amount <= 0:
            raise ValueError('Expense amount must be strictly greater than zero.')

        raw_category = str(data.get('category') or '').strip()
        # Normalizes to 'Other' if empty or invalid category
        category = raw_category if raw_category in cls.VALID_CATEGORIES else 'Other'

        payload = data.copy()
        if not payload.get('id'):
            payload['id'] = 'c' + uuid.uuid4().hex[:23]

        if company_id:
            payload['companyId'] = company_id
        elif not payload.get('companyId') and getattr(user, 'companyid_id', None):
            payload['companyId'] = user.companyid_id

        if 'remarks' not in payload or payload.get('remarks') is None:
            payload['remarks'] = ''

        target_email = data.get('soEmail') or data.get('so_email') or data.get('employee_email')
        user_role = (getattr(user, 'role', '') or '').upper()
        is_admin_or_hr = user_role in cls.ALLOWED_REVIEW_ROLES or getattr(user, 'is_superuser', False)

        if is_admin_or_hr and target_email:
            payload['soEmail'] = str(target_email).strip().lower()
        elif getattr(user, 'email', None):
            payload['soEmail'] = user.email

        payload['category'] = category

        auto_approve = data.get('auto_approve') or data.get('autoApprove')
        is_auto_approved = bool(is_admin_or_hr and (auto_approve is True or str(auto_approve).lower() == 'true'))
        if is_auto_approved:
            payload['status'] = 'APPROVED'
        else:
            payload['status'] = data.get('status') or 'PENDING'
        payload['km_travelled'] = float(payload.get('km_travelled') or payload.get('kmTravelled') or 0.0)
        if not payload.get('date'):
            payload['date'] = timezone.now().isoformat()

        serializer = ExpenseSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        if is_auto_approved:
            expense = serializer.save(verified_by=user, verified_at=timezone.now())
        else:
            expense = serializer.save()

        # Audit log the submission (clean ASCII message)
        try:
            from api.views_logs import log_activity_internal
            log_activity_internal(
                user=user,
                log_type='ACTION',
                feature='Expenses',
                action=f"Submitted Expense Claim for Rs. {amount:.2f} ({category})",
                details={'expense_id': expense.id, 'amount': amount, 'category': category}
            )
        except Exception:
            pass

        return expense

    @classmethod
    @transaction.atomic
    def review_expense_status(cls, reviewer: User, expense_id: str, new_status: str, reject_reason: Optional[str] = None) -> Expense:
        """
        Approves or rejects an expense claim with reason tracking, role validation, and security audit log.
        """
        reviewer_role = (getattr(reviewer, 'role', '') or '').upper()
        if reviewer_role not in cls.ALLOWED_REVIEW_ROLES and not getattr(reviewer, 'is_superuser', False):
            raise ValueError("You do not have permission to review expenses.")

        clean_status = str(new_status).strip().upper()
        if clean_status not in cls.VALID_STATUSES:
            raise ValueError(f"Invalid expense status '{new_status}'. Must be one of {cls.VALID_STATUSES}")

        expense = Expense.objects.get(id=expense_id)
        prev_status = expense.status

        expense.status = clean_status
        if clean_status == 'REJECTED':
            if not reject_reason or not str(reject_reason).strip():
                raise ValueError("A reject reason is mandatory when rejecting an expense claim.")
            expense.rejectreason = str(reject_reason).strip()
            expense.save(update_fields=['status', 'rejectreason'])
        elif clean_status == 'APPROVED':
            expense.verified_by = reviewer
            expense.verified_at = timezone.now()
            if reject_reason is not None:
                expense.rejectreason = reject_reason
            expense.save(update_fields=['status', 'rejectreason', 'verified_by', 'verified_at'])
        else:
            if reject_reason is not None:
                expense.rejectreason = reject_reason
            expense.save(update_fields=['status', 'rejectreason'])

        # Audit log
        try:
            from api.views_logs import log_activity_internal
            log_activity_internal(
                user=reviewer,
                log_type='ACTION',
                feature='Expenses',
                action=f"Changed Expense {expense.id} status from {prev_status} to {clean_status}",
                details={'expense_id': expense.id, 'old_status': prev_status, 'new_status': clean_status, 'reason': reject_reason}
            )
        except Exception:
            pass

        return expense
