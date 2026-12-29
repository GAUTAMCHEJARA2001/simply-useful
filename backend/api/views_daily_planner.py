"""
Daily Planner, Next-Day To-Do, Recurring Checklists, Manager Review & Owner Evaluation Views.
"""
import datetime
from collections import defaultdict
from zoneinfo import ZoneInfo
from django.db.models import Sum, Q
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework import status

from api.views import send_success, send_error, _get_company_id
from api.models import (
    DailyPlanTask,
    DailyRecurringTask,
    DailyWorkReport,
    Order,
    Visit,
    DailyTravelLog,
    DailyTourPlanStop,
    PaymentReceipt,
    Expense,
    Stocktransaction,
    RtgsPaymentRequest,
)
from core.models import User

IST = ZoneInfo('Asia/Kolkata')
MANAGER_ROLES = {'SUPERADMIN', 'SUPER_ADMIN', 'HR'}
VALID_STATUSES = {'PLANNED', 'IN_PROGRESS', 'COMPLETED', 'PARTIAL', 'NOT_DONE', 'CARRIED_FORWARD'}
VALID_PRIORITIES = {'HIGH', 'MEDIUM', 'LOW'}
MISS_TAGS = {
    'CLIENT_UNAVAILABLE': 'Client Unavailable',
    'WAITING_APPROVAL': 'Waiting on Approval / Team',
    'STOCK_DELAY': 'Stock / Dispatch Delay',
    'ADHOC_URGENT': 'Urgent Ad-hoc Work',
    'OVERLOADED': 'Overloaded / Time Shortage',
    'OTHER': 'Other',
}


def _ist_today():
    return timezone.now().astimezone(IST).date()


def _parse_date(raw, default=None):
    if not raw:
        return default
    try:
        return datetime.datetime.strptime(str(raw).strip()[:10], '%Y-%m-%d').date()
    except ValueError:
        return default


def _ist_day_bounds(d: datetime.date):
    start_dt = datetime.datetime.combine(d, datetime.time.min, tzinfo=IST).astimezone(datetime.timezone.utc)
    end_dt = datetime.datetime.combine(d, datetime.time.max, tzinfo=IST).astimezone(datetime.timezone.utc)
    return start_dt, end_dt


def _is_manager(user) -> bool:
    role = (getattr(user, 'role', '') or '').upper()
    return bool(getattr(user, 'is_superuser', False)) or role in MANAGER_ROLES


def _display_name(u) -> str:
    if not u:
        return 'Staff'
    return getattr(u, 'name', None) or (u.email.split('@')[0] if getattr(u, 'email', None) else 'Staff')


def _compute_erp_snapshot(user, target_date: datetime.date) -> dict:
    """Auto-pull real ERP output for `user` on `target_date` (IST)."""
    start_dt, end_dt = _ist_day_bounds(target_date)
    snapshot = {
        'orders_count': 0,
        'orders_value': 0.0,
        'visits_count': 0,
        'travel_km': 0.0,
        'collections_count': 0,
        'collections_amount': 0.0,
        'expenses_count': 0,
        'expenses_amount': 0.0,
        'production_batches': 0,
        'rtgs_count': 0,
        'route_stops_planned': 0,
        'route_stops_visited': 0,
        'total_actions': 0,
    }
    try:
        ord_qs = Order.objects.filter(soemail=user, date__range=(start_dt, end_dt))
        snapshot['orders_count'] = ord_qs.count()
        snapshot['orders_value'] = round(float(ord_qs.aggregate(s=Sum('grandtotal'))['s'] or 0.0), 2)
    except Exception:
        pass
    try:
        snapshot['visits_count'] = Visit.objects.filter(soemail=user, date__range=(start_dt, end_dt)).count()
    except Exception:
        pass
    try:
        tlog = DailyTravelLog.objects.filter(user=user, date=target_date).first()
        if tlog:
            snapshot['travel_km'] = round(float(tlog.approved_km if (tlog.approved_km and tlog.approved_km > 0) else (tlog.total_km or 0.0)), 1)
    except Exception:
        pass
    try:
        rcpt_qs = PaymentReceipt.objects.filter(submitted_by=user, created_at__range=(start_dt, end_dt))
        snapshot['collections_count'] = rcpt_qs.count()
        snapshot['collections_amount'] = round(float(rcpt_qs.aggregate(s=Sum('amount'))['s'] or 0.0), 2)
    except Exception:
        pass
    try:
        exp_qs = Expense.objects.filter(soemail=user, date__range=(start_dt, end_dt))
        snapshot['expenses_count'] = exp_qs.count()
        snapshot['expenses_amount'] = round(float(exp_qs.aggregate(s=Sum('amount'))['s'] or 0.0), 2)
    except Exception:
        pass
    try:
        user_tokens = [tok for tok in (str(user.id), getattr(user, 'email', None), getattr(user, 'name', None)) if tok]
        if user_tokens:
            snapshot['production_batches'] = Stocktransaction.objects.filter(
                transactiontype='PRODUCTION',
                is_deleted=False,
                createdat__range=(start_dt, end_dt),
                created_by__in=user_tokens,
            ).count()
    except Exception:
        pass
    try:
        snapshot['rtgs_count'] = RtgsPaymentRequest.objects.filter(
            requested_by=user,
            requested_at__range=(start_dt, end_dt),
        ).count()
    except Exception:
        pass
    try:
        stops_qs = DailyTourPlanStop.objects.filter(user=user, date=target_date)
        snapshot['route_stops_planned'] = stops_qs.count()
        snapshot['route_stops_visited'] = stops_qs.filter(visited=True).count()
    except Exception:
        pass

    snapshot['total_actions'] = (
        snapshot['orders_count']
        + snapshot['visits_count']
        + snapshot['collections_count']
        + snapshot['expenses_count']
        + snapshot['production_batches']
        + snapshot['rtgs_count']
        + snapshot['route_stops_visited']
    )
    return snapshot


def _serialize_task(t: DailyPlanTask) -> dict:
    assigned_by_obj = getattr(t, 'assigned_by', None)
    return {
        'id': str(t.id),
        'user_id': str(t.user_id),
        'assigned_by_id': str(t.assigned_by_id) if t.assigned_by_id else None,
        'assigned_by_name': _display_name(assigned_by_obj) if assigned_by_obj else None,
        'plan_date': t.plan_date.isoformat(),
        'title': t.title,
        'description': t.description or '',
        'category': t.category or 'GENERAL',
        'priority': t.priority or 'MEDIUM',
        'planned_hours': round(float(t.planned_hours or 0.0), 2),
        'status': t.status or 'PLANNED',
        'actual_outcome': t.actual_outcome or '',
        'miss_tag': t.miss_tag or '',
        'miss_reason': t.miss_reason or '',
        'actual_hours': round(float(t.actual_hours or 0.0), 2),
        'carried_from_id': t.carried_from_id or '',
        'completed_at': t.completed_at.isoformat() if t.completed_at else None,
        'created_at': t.created_at.isoformat() if t.created_at else None,
        'updated_at': t.updated_at.isoformat() if t.updated_at else None,
    }


def _serialize_recurring(r: DailyRecurringTask) -> dict:
    return {
        'id': str(r.id),
        'title': r.title,
        'description': r.description or '',
        'category': r.category or 'GENERAL',
        'priority': r.priority or 'MEDIUM',
        'planned_hours': round(float(r.planned_hours or 0.0), 2),
        'active': bool(r.active),
    }


def _serialize_report(r: DailyWorkReport, user_obj=None) -> dict:
    u = user_obj or getattr(r, 'user', None)
    rev_by = getattr(r, 'reviewed_by', None)
    return {
        'id': str(r.id),
        'user_id': str(r.user_id),
        'user_name': _display_name(u),
        'user_role': getattr(u, 'role', '') if u else '',
        'report_date': r.report_date.isoformat(),
        'summary': r.summary or '',
        'unplanned_work': r.unplanned_work or '',
        'blockers': r.blockers or '',
        'tomorrow_focus': r.tomorrow_focus or '',
        'status': r.status or 'DRAFT',
        'submitted_at': r.submitted_at.isoformat() if r.submitted_at else None,
        'planned_count': r.planned_count,
        'completed_count': r.completed_count,
        'partial_count': r.partial_count,
        'not_done_count': r.not_done_count,
        'completion_rate': round(float(r.completion_rate or 0.0), 1),
        'erp_snapshot': r.erp_snapshot or {},
        'manager_rating': r.manager_rating,
        'manager_comment': r.manager_comment or '',
        'reviewed_by_name': _display_name(rev_by) if rev_by else None,
        'reviewed_at': r.reviewed_at.isoformat() if r.reviewed_at else None,
        'updated_at': r.updated_at.isoformat() if r.updated_at else None,
    }


def _compute_task_stats(tasks_list) -> dict:
    total = len(tasks_list)
    completed = sum(1 for t in tasks_list if t.status == 'COMPLETED')
    partial = sum(1 for t in tasks_list if t.status == 'PARTIAL')
    not_done = sum(1 for t in tasks_list if t.status == 'NOT_DONE')
    carried = sum(1 for t in tasks_list if t.status == 'CARRIED_FORWARD')
    in_progress = sum(1 for t in tasks_list if t.status == 'IN_PROGRESS')
    planned = sum(1 for t in tasks_list if t.status == 'PLANNED')
    planned_hours = round(sum(float(t.planned_hours or 0.0) for t in tasks_list), 2)
    actual_hours = round(sum(float(t.actual_hours or 0.0) for t in tasks_list), 2)
    effective_done = completed + (0.5 * partial)
    completion_rate = round((effective_done / total) * 100, 1) if total > 0 else 0.0
    return {
        'total_planned': total,
        'completed': completed,
        'partial': partial,
        'not_done': not_done,
        'carried_forward': carried,
        'in_progress': in_progress,
        'planned': planned,
        'completion_rate': completion_rate,
        'planned_hours': planned_hours,
        'actual_hours': actual_hours,
    }


def _serialize_route_stop(s: DailyTourPlanStop) -> dict:
    u = getattr(s, 'user', None)
    return {
        'id': str(s.id),
        'user_id': str(s.user_id),
        'user_name': _display_name(u) if u else 'Sales Officer',
        'date': s.date.isoformat() if s.date else '',
        'stop_order': s.stop_order,
        'is_unplanned': bool(s.is_unplanned),
        'dealer_name': s.dealer_name,
        'dealer_location': s.dealer_location or '',
        'visit_purpose': s.visit_purpose or 'ORDER',
        'target_order_bags': float(s.target_order_bags or 0.0),
        'target_collection_value': float(s.target_collection_value or 0.0),
        'visited': bool(s.visited),
        'actual_order_bags': float(s.actual_order_bags or 0.0),
        'actual_collection_value': float(s.actual_collection_value or 0.0),
        'actual_status': s.actual_status or 'PENDING',
        'shortfall_reason': s.shortfall_reason or '',
        'actual_notes': s.actual_notes or '',
    }


@api_view(['GET'])
def planner_day(request):
    """Fetch user's tasks for `date`, next-day plan, daily report, ERP snapshot, recurring templates & reminders."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    today_ist = _ist_today()
    target_date = _parse_date(request.query_params.get('date'), default=today_ist)
    tomorrow_date = target_date + datetime.timedelta(days=1)
    yesterday_date = today_ist - datetime.timedelta(days=1)

    day_tasks = list(
        DailyPlanTask.objects.filter(user=user, plan_date=target_date).select_related('assigned_by').order_by('created_at')
    )
    tomorrow_tasks = list(
        DailyPlanTask.objects.filter(user=user, plan_date=tomorrow_date).select_related('assigned_by').order_by('created_at')
    )
    day_route_stops = list(
        DailyTourPlanStop.objects.filter(user=user, date=target_date).order_by('stop_order', 'createdat')
    )
    tomorrow_route_stops = list(
        DailyTourPlanStop.objects.filter(user=user, date=tomorrow_date).order_by('stop_order', 'createdat')
    )
    report_obj = DailyWorkReport.objects.filter(user=user, report_date=target_date).select_related('reviewed_by').first()
    erp_snapshot = _compute_erp_snapshot(user, target_date)

    # Reminders
    yest_had_tasks = DailyPlanTask.objects.filter(user=user, plan_date=yesterday_date).exists()
    yest_report = DailyWorkReport.objects.filter(user=user, report_date=yesterday_date, status='SUBMITTED').exists()
    reminders = {
        'yesterday_date': yesterday_date.isoformat(),
        'yesterday_report_missing': bool(yest_had_tasks and not yest_report),
        'tomorrow_plan_empty': len(tomorrow_tasks) == 0,
    }

    recurring = list(DailyRecurringTask.objects.filter(user=user, active=True).order_by('created_at'))

    team_users = []
    if _is_manager(user):
        company_id = _get_company_id(request) or getattr(user, 'companyid_id', None)
        u_qs = User.objects.filter(active=True)
        if company_id:
            u_qs = u_qs.filter(companyid_id=company_id)
        team_users = [
            {'id': str(u.id), 'name': _display_name(u), 'role': u.role}
            for u in u_qs.order_by('name')
        ]

    return send_success({
        'date': target_date.isoformat(),
        'tomorrow_date': tomorrow_date.isoformat(),
        'tasks': [_serialize_task(t) for t in day_tasks],
        'tomorrow_tasks': [_serialize_task(t) for t in tomorrow_tasks],
        'route_stops': [_serialize_route_stop(s) for s in day_route_stops],
        'tomorrow_route_stops': [_serialize_route_stop(s) for s in tomorrow_route_stops],
        'report': _serialize_report(report_obj, user) if report_obj else None,
        'stats': _compute_task_stats(day_tasks),
        'erp_snapshot': erp_snapshot,
        'reminders': reminders,
        'recurring_tasks': [_serialize_recurring(r) for r in recurring],
        'team_users': team_users,
        'miss_tags': [{'key': k, 'label': v} for k, v in MISS_TAGS.items()],
    })


@api_view(['POST'])
def planner_tasks(request):
    """Create a daily/next-day task (for self, or for a team member if manager passes `assignee_id`)."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    data = request.data or {}
    title = (data.get('title') or '').strip()
    if not title:
        return send_error('Task title is required', status.HTTP_400_BAD_REQUEST)

    target_user = user
    assigned_by = None
    assignee_id = data.get('assignee_id')
    if assignee_id and str(assignee_id) != str(user.id):
        if not _is_manager(user):
            return send_error('Only managers/admins can assign tasks to other users', status.HTTP_403_FORBIDDEN)
        target_user = User.objects.filter(id=assignee_id, active=True).first()
        if not target_user:
            return send_error('Assignee user not found', status.HTTP_404_NOT_FOUND)
        assigned_by = user

    plan_date = _parse_date(data.get('plan_date'), default=_ist_today())
    priority = (data.get('priority') or 'MEDIUM').strip().upper()
    if priority not in VALID_PRIORITIES:
        priority = 'MEDIUM'

    category = (data.get('category') or 'GENERAL').strip().upper()[:50]
    try:
        planned_hours = max(0.0, float(data.get('planned_hours') or 1.0))
    except (TypeError, ValueError):
        planned_hours = 1.0

    company_id = _get_company_id(request) or getattr(target_user, 'companyid_id', None) or getattr(user, 'companyid_id', None)
    task = DailyPlanTask.objects.create(
        user=target_user,
        assigned_by=assigned_by,
        companyid_id=company_id,
        plan_date=plan_date,
        title=title[:255],
        description=(data.get('description') or '').strip() or None,
        category=category or 'GENERAL',
        priority=priority,
        planned_hours=planned_hours,
        status='PLANNED',
    )
    return send_success(_serialize_task(task), 'Task added to plan', status.HTTP_201_CREATED)


@api_view(['PATCH', 'DELETE'])
def planner_task_detail(request, task_id):
    """Update execution outcome / status (with mandatory miss reason on NOT_DONE/PARTIAL) or delete own task."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    task = DailyPlanTask.objects.filter(id=task_id).select_related('assigned_by').first()
    if not task:
        return send_error('Task not found', status.HTTP_404_NOT_FOUND)
    if str(task.user_id) != str(user.id) and not _is_manager(user):
        return send_error('Forbidden', status.HTTP_403_FORBIDDEN)

    if request.method == 'DELETE':
        task.delete()
        return send_success({'deleted': True, 'id': str(task_id)}, 'Task deleted')

    data = request.data or {}
    if 'title' in data and (data.get('title') or '').strip():
        task.title = str(data['title']).strip()[:255]
    if 'description' in data:
        task.description = (data.get('description') or '').strip() or None
    if 'category' in data and (data.get('category') or '').strip():
        task.category = str(data['category']).strip().upper()[:50]
    if 'priority' in data:
        prio = str(data['priority']).strip().upper()
        if prio in VALID_PRIORITIES:
            task.priority = prio
    if 'plan_date' in data:
        parsed_d = _parse_date(data.get('plan_date'))
        if parsed_d:
            task.plan_date = parsed_d
    if 'planned_hours' in data:
        try:
            task.planned_hours = max(0.0, float(data['planned_hours'] or 0.0))
        except (TypeError, ValueError):
            pass
    if 'actual_hours' in data:
        try:
            task.actual_hours = max(0.0, float(data['actual_hours'] or 0.0))
        except (TypeError, ValueError):
            pass
    if 'actual_outcome' in data:
        task.actual_outcome = (data.get('actual_outcome') or '').strip() or None
    if 'miss_tag' in data:
        mtag = (data.get('miss_tag') or '').strip().upper()
        task.miss_tag = mtag if mtag in MISS_TAGS else None
    if 'miss_reason' in data:
        task.miss_reason = (data.get('miss_reason') or '').strip()[:255] or None

    if 'status' in data:
        new_status = str(data['status']).strip().upper()
        if new_status not in VALID_STATUSES:
            return send_error(f'Invalid status: {new_status}', status.HTTP_400_BAD_REQUEST)
        if new_status in ('NOT_DONE', 'PARTIAL') and not (task.miss_tag or task.miss_reason):
            return send_error(
                'Please provide a miss reason or tag when marking a task Not Done or Partial.',
                status.HTTP_400_BAD_REQUEST,
            )
        task.status = new_status
        task.completed_at = timezone.now() if new_status == 'COMPLETED' else None

    task.save()
    return send_success(_serialize_task(task), 'Task updated')


@api_view(['POST'])
def planner_task_carry_forward(request, task_id):
    """Carry an unfinished task forward to tomorrow (or target_date)."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    task = DailyPlanTask.objects.filter(id=task_id, user=user).first()
    if not task:
        return send_error('Task not found', status.HTTP_404_NOT_FOUND)

    data = request.data or {}
    target_date = _parse_date(
        data.get('target_date'),
        default=task.plan_date + datetime.timedelta(days=1),
    )
    new_task = DailyPlanTask.objects.create(
        user=user,
        assigned_by=task.assigned_by,
        companyid_id=task.companyid_id,
        plan_date=target_date,
        title=task.title,
        description=task.description,
        category=task.category,
        priority=task.priority,
        planned_hours=task.planned_hours,
        status='PLANNED',
        carried_from_id=str(task.id),
    )
    if task.status in ('PLANNED', 'IN_PROGRESS', 'NOT_DONE'):
        task.status = 'CARRIED_FORWARD'
        if data.get('miss_reason'):
            task.miss_reason = str(data['miss_reason']).strip()[:255]
        if data.get('miss_tag') and str(data['miss_tag']).strip().upper() in MISS_TAGS:
            task.miss_tag = str(data['miss_tag']).strip().upper()
        task.save(update_fields=['status', 'miss_reason', 'miss_tag', 'updated_at'])

    return send_success({
        'original_task': _serialize_task(task),
        'carried_task': _serialize_task(new_task),
    }, f'Task carried forward to {target_date.isoformat()}')


@api_view(['GET', 'POST'])
def planner_recurring(request):
    """List or create recurring daily checklist templates."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    if request.method == 'GET':
        items = DailyRecurringTask.objects.filter(user=user, active=True).order_by('created_at')
        return send_success([_serialize_recurring(r) for r in items])

    data = request.data or {}
    title = (data.get('title') or '').strip()
    if not title:
        return send_error('Template title is required', status.HTTP_400_BAD_REQUEST)
    priority = (data.get('priority') or 'MEDIUM').strip().upper()
    if priority not in VALID_PRIORITIES:
        priority = 'MEDIUM'
    try:
        planned_hours = max(0.0, float(data.get('planned_hours') or 1.0))
    except (TypeError, ValueError):
        planned_hours = 1.0

    company_id = _get_company_id(request) or getattr(user, 'companyid_id', None)
    tpl = DailyRecurringTask.objects.create(
        user=user,
        companyid_id=company_id,
        title=title[:255],
        description=(data.get('description') or '').strip() or None,
        category=(data.get('category') or 'GENERAL').strip().upper()[:50] or 'GENERAL',
        priority=priority,
        planned_hours=planned_hours,
    )
    return send_success(_serialize_recurring(tpl), 'Recurring checklist item saved', status.HTTP_201_CREATED)


@api_view(['DELETE'])
def planner_recurring_detail(request, template_id):
    """Delete/deactivate a user's recurring checklist template."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    tpl = DailyRecurringTask.objects.filter(id=template_id, user=user).first()
    if not tpl:
        return send_error('Template not found', status.HTTP_404_NOT_FOUND)
    tpl.delete()
    return send_success({'deleted': True, 'id': str(template_id)}, 'Recurring item removed')


@api_view(['POST'])
def planner_recurring_apply(request):
    """Apply all active recurring checklist items into `plan_date` (skips duplicates by title)."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    data = request.data or {}
    plan_date = _parse_date(data.get('plan_date'), default=_ist_today())
    templates = list(DailyRecurringTask.objects.filter(user=user, active=True).order_by('created_at'))
    existing_titles = set(
        t.strip().lower()
        for t in DailyPlanTask.objects.filter(user=user, plan_date=plan_date).values_list('title', flat=True)
    )
    company_id = _get_company_id(request) or getattr(user, 'companyid_id', None)
    created = []
    for tpl in templates:
        if tpl.title.strip().lower() in existing_titles:
            continue
        task = DailyPlanTask.objects.create(
            user=user,
            companyid_id=company_id,
            plan_date=plan_date,
            title=tpl.title,
            description=tpl.description,
            category=tpl.category,
            priority=tpl.priority,
            planned_hours=tpl.planned_hours,
            status='PLANNED',
        )
        created.append(_serialize_task(task))
    return send_success({'added_count': len(created), 'tasks': created}, f'Added {len(created)} recurring tasks')


@api_view(['POST'])
def planner_report(request):
    """Save draft or submit end-of-day DailyWorkReport with auto-pulled ERP snapshot."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    data = request.data or {}
    report_date = _parse_date(data.get('report_date'), default=_ist_today())
    req_status = (data.get('status') or 'SUBMITTED').strip().upper()
    if req_status not in ('DRAFT', 'SUBMITTED'):
        req_status = 'SUBMITTED'

    tasks = list(DailyPlanTask.objects.filter(user=user, plan_date=report_date))
    stats = _compute_task_stats(tasks)
    erp_snap = _compute_erp_snapshot(user, report_date)
    company_id = _get_company_id(request) or getattr(user, 'companyid_id', None)

    report_obj, _ = DailyWorkReport.objects.get_or_create(
        user=user,
        report_date=report_date,
        defaults={'companyid_id': company_id},
    )
    if company_id and not report_obj.companyid_id:
        report_obj.companyid_id = company_id
    report_obj.summary = (data.get('summary') or '').strip() or None
    report_obj.unplanned_work = (data.get('unplanned_work') or '').strip() or None
    report_obj.blockers = (data.get('blockers') or '').strip() or None
    report_obj.tomorrow_focus = (data.get('tomorrow_focus') or '').strip() or None
    report_obj.status = req_status
    if req_status == 'SUBMITTED' and not report_obj.submitted_at:
        report_obj.submitted_at = timezone.now()
    report_obj.planned_count = stats['total_planned']
    report_obj.completed_count = stats['completed']
    report_obj.partial_count = stats['partial']
    report_obj.not_done_count = stats['not_done'] + stats['carried_forward']
    report_obj.completion_rate = stats['completion_rate']
    report_obj.erp_snapshot = erp_snap
    report_obj.save()

    return send_success(_serialize_report(report_obj, user), 'Daily work report saved')


@api_view(['POST'])
def planner_report_review(request, report_id):
    """Manager/Owner review endpoint to rate (1-5 stars) and comment on a submitted daily report."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)
    if not _is_manager(user):
        return send_error('Only managers/admins can review reports', status.HTTP_403_FORBIDDEN)

    report_obj = DailyWorkReport.objects.filter(id=report_id).select_related('user', 'reviewed_by').first()
    if not report_obj:
        return send_error('Report not found', status.HTTP_404_NOT_FOUND)

    data = request.data or {}
    if 'manager_rating' in data and data.get('manager_rating') is not None:
        try:
            rating = int(data['manager_rating'])
            if rating < 1 or rating > 5:
                return send_error('Rating must be between 1 and 5', status.HTTP_400_BAD_REQUEST)
            report_obj.manager_rating = rating
        except (TypeError, ValueError):
            return send_error('Invalid rating value', status.HTTP_400_BAD_REQUEST)

    if 'manager_comment' in data:
        report_obj.manager_comment = (data.get('manager_comment') or '').strip() or None
    report_obj.reviewed_by = user
    report_obj.reviewed_at = timezone.now()
    report_obj.save()
    return send_success(_serialize_report(report_obj), 'Report review saved')


@api_view(['GET'])
def planner_analytics(request):
    """Plan vs Actual analytics, Owner Evaluation Scorecard & Red-Flag alerts."""
    user = getattr(request, 'user', None)
    if not user or not getattr(user, 'is_authenticated', False):
        return send_error('Unauthorized', status.HTTP_401_UNAUTHORIZED)

    today = _ist_today()
    start_date = _parse_date(request.query_params.get('start_date'), default=today - datetime.timedelta(days=13))
    end_date = _parse_date(request.query_params.get('end_date'), default=today)
    if end_date < start_date:
        start_date, end_date = end_date, start_date

    is_manager = _is_manager(user)
    scope = (request.query_params.get('scope') or ('team' if is_manager else 'me')).lower()
    filter_user_id = request.query_params.get('user_id')
    company_id = _get_company_id(request) or getattr(user, 'companyid_id', None)

    tasks_qs = DailyPlanTask.objects.filter(plan_date__range=(start_date, end_date)).select_related('user', 'assigned_by')
    reports_qs = DailyWorkReport.objects.filter(report_date__range=(start_date, end_date)).select_related('user', 'reviewed_by')

    if not is_manager or scope == 'me':
        tasks_qs = tasks_qs.filter(user=user)
        reports_qs = reports_qs.filter(user=user)
    else:
        if company_id:
            tasks_qs = tasks_qs.filter(companyid_id=company_id)
            reports_qs = reports_qs.filter(companyid_id=company_id)
        if filter_user_id:
            tasks_qs = tasks_qs.filter(user_id=filter_user_id)
            reports_qs = reports_qs.filter(user_id=filter_user_id)

    tasks_list = list(tasks_qs.order_by('-plan_date', '-created_at'))
    reports_list = list(reports_qs.order_by('-report_date', '-updated_at'))

    summary = _compute_task_stats(tasks_list)
    summary['reports_submitted'] = sum(1 for r in reports_list if r.status == 'SUBMITTED')
    summary['reports_total'] = len(reports_list)

    cat_map = {}
    miss_map = {}
    user_map = {}

    def _ensure_user(u_obj, uid_str):
        if uid_str not in user_map:
            user_map[uid_str] = {
                'user_id': uid_str,
                'user_name': _display_name(u_obj),
                'user_role': getattr(u_obj, 'role', '') if u_obj else '',
                'tasks': [],
                'active_dates': set(),
                'submitted_dates': set(),
                'ratings': [],
                'erp_actions': 0,
            }

    for t in tasks_list:
        cat = t.category or 'GENERAL'
        if cat not in cat_map:
            cat_map[cat] = {'category': cat, 'planned': 0, 'completed': 0, 'not_done': 0}
        cat_map[cat]['planned'] += 1
        if t.status == 'COMPLETED':
            cat_map[cat]['completed'] += 1
        elif t.status in ('NOT_DONE', 'CARRIED_FORWARD'):
            cat_map[cat]['not_done'] += 1

        if t.status in ('NOT_DONE', 'PARTIAL', 'CARRIED_FORWARD'):
            tag_label = MISS_TAGS.get(t.miss_tag or '', '')
            reason_txt = (t.miss_reason or '').strip()
            combined = f"{tag_label}: {reason_txt}" if (tag_label and reason_txt) else (tag_label or reason_txt)
            if combined:
                miss_map[combined] = miss_map.get(combined, 0) + 1

        uid = str(t.user_id)
        _ensure_user(getattr(t, 'user', None), uid)
        user_map[uid]['tasks'].append(t)
        user_map[uid]['active_dates'].add(t.plan_date)

    for r in reports_list:
        uid = str(r.user_id)
        _ensure_user(getattr(r, 'user', None), uid)
        user_map[uid]['active_dates'].add(r.report_date)
        if r.status == 'SUBMITTED':
            user_map[uid]['submitted_dates'].add(r.report_date)
        if r.manager_rating:
            user_map[uid]['ratings'].append(r.manager_rating)
        snap = r.erp_snapshot or {}
        user_map[uid]['erp_actions'] += int(snap.get('total_actions') or 0)

    user_breakdown = []
    for uid, info in user_map.items():
        u_stats = _compute_task_stats(info['tasks'])
        active_days = max(1, len(info['active_dates']))
        reports_sub = len(info['submitted_dates'])
        discipline_rate = round(min(100.0, (reports_sub / active_days) * 100), 1)
        avg_rating = round(sum(info['ratings']) / len(info['ratings']), 1) if info['ratings'] else 0.0
        if info['ratings']:
            owner_score = round(
                (0.40 * u_stats['completion_rate']) + (0.30 * discipline_rate) + (0.30 * (avg_rating / 5.0 * 100.0)),
                1,
            )
        else:
            owner_score = round((0.55 * u_stats['completion_rate']) + (0.45 * discipline_rate), 1)

        user_breakdown.append({
            'user_id': uid,
            'user_name': info['user_name'],
            'user_role': info['user_role'],
            'reports_submitted': reports_sub,
            'active_days': active_days,
            'discipline_rate': discipline_rate,
            'avg_rating': avg_rating,
            'erp_actions': info['erp_actions'],
            'owner_score': owner_score,
            **u_stats,
        })
    user_breakdown.sort(key=lambda x: (x['owner_score'], x['completion_rate']), reverse=True)

    # Red-Flag Alerts for Owner/Manager view
    red_flags = []
    if is_manager and scope == 'team' and not filter_user_id:
        yesterday = today - datetime.timedelta(days=1)
        u_qs = User.objects.filter(active=True)
        if company_id:
            u_qs = u_qs.filter(companyid_id=company_id)
        today_planners = set(str(x) for x in DailyPlanTask.objects.filter(plan_date=today).values_list('user_id', flat=True))
        yest_planners = set(str(x) for x in DailyPlanTask.objects.filter(plan_date=yesterday).values_list('user_id', flat=True))
        yest_reporters = set(str(x) for x in DailyWorkReport.objects.filter(report_date=yesterday, status='SUBMITTED').values_list('user_id', flat=True))
        low_exec = {u['user_id']: u['completion_rate'] for u in user_breakdown if u['total_planned'] >= 3 and u['completion_rate'] < 50.0}

        for emp in u_qs[:40]:
            eid = str(emp.id)
            flags = []
            if eid not in today_planners:
                flags.append('No plan today')
            if eid in yest_planners and eid not in yest_reporters:
                flags.append("Yesterday's report missing")
            if eid in low_exec:
                flags.append(f"Low execution ({low_exec[eid]}%)")
            if flags:
                red_flags.append({
                    'user_id': eid,
                    'user_name': _display_name(emp),
                    'user_role': emp.role,
                    'flags': flags,
                })

    miss_reasons = [
        {'reason': k, 'count': v}
        for k, v in sorted(miss_map.items(), key=lambda item: item[1], reverse=True)[:10]
    ]

    stops_qs = DailyTourPlanStop.objects.filter(date__range=(start_date, end_date)).select_related('user')
    if not is_manager or scope == 'me':
        stops_qs = stops_qs.filter(user=user)
    else:
        if company_id:
            stops_qs = stops_qs.filter(companyid_id=company_id)
        if filter_user_id:
            stops_qs = stops_qs.filter(user_id=filter_user_id)
    stops_list = list(stops_qs.order_by('-date', 'stop_order')[:60])
    route_stops_summary = {
        'total_planned': stops_qs.count(),
        'visited': stops_qs.filter(visited=True).count(),
        'completed': stops_qs.filter(actual_status='COMPLETED').count(),
        'stops': [_serialize_route_stop(s) for s in stops_list],
    }

    tasks_by_user_date = defaultdict(list)
    for t in tasks_list:
        tasks_by_user_date[(str(t.user_id), t.plan_date.isoformat())].append(_serialize_task(t))

    serialized_reports = []
    for r in reports_list[:60]:
        rep = _serialize_report(r)
        rep['tasks'] = tasks_by_user_date.get((rep['user_id'], rep['report_date']), [])
        serialized_reports.append(rep)

    return send_success({
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'is_manager': is_manager,
        'summary': summary,
        'user_breakdown': user_breakdown,
        'red_flags': red_flags,
        'category_breakdown': sorted(cat_map.values(), key=lambda x: x['planned'], reverse=True),
        'miss_reasons': miss_reasons,
        'reports': serialized_reports,
        'recent_tasks': [_serialize_task(t) for t in tasks_list[:100]],
        'route_stops_summary': route_stops_summary,
    })
