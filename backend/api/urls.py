from django.urls import path, include, re_path
from rest_framework.routers import DefaultRouter
from api.views_push import subscribe, unsubscribe, vapid_public_key
from api.views_backups import (
    local_backup_status_view, download_postgres_dump_view, schedule_local_backup_view,
    list_local_backups_view, restore_postgres_dump_view
)
from api.views_logs import (
    create_system_log, list_system_logs, clear_system_logs
)
from api.views_reports import (
    report_dashboard_kpis, report_sales_summary, report_low_stock, report_daily,
    report_current_stock, report_aggregate_stock, report_stock_ledger, report_global_inventory,
    report_stocks_by_warehouse, report_stock_integrity_audit, report_inventory_suggestions
)
from api.views_analytics import (
    trigger_analytics_etl, get_analytics_kpis, get_analytics_predictions,
    get_analytics_alerts, action_analytics_alert, get_analytics_cfo_liquidity,
    get_analytics_bottlenecks, get_analytics_data_quality
)
from api.views_expenses import ExpenseViewSet
from api.views import (
    auth_login, auth_register, auth_create_company, auth_refresh, auth_permissions, UserViewSet, ProductViewSet,
    CategoryViewSet, BrandViewSet, UnitViewSet, WarehouseViewSet, RegionViewSet,
    MarketViewSet, master_settings, DealerViewSet, DistributorViewSet,
    VisitViewSet, BOMViewSet, SupplierViewSet, LabourViewSet,
    BroadcastViewSet, CompanyViewSet,
    user_assignments, bulk_template, bulk_import, database_export,
    EstimateViewSet,
    
    # Transactions
    transaction_purchases, transaction_purchase_detail,
    transaction_productions, transaction_productions_detail,
    transaction_production_materials, fix_old_productions, transaction_adjustments, transaction_adjustments_detail,
    transaction_coupon_convert,
    transaction_attendance, transaction_attendance_detail, transaction_returns,
    transaction_purchase_orders, transaction_purchase_order_items, transaction_purchase_order_detail,
    
    # Health & Metrics
    system_health, system_metrics,
    
    # CRM & Onboarding
    LeadViewSet, PaymentReceiptViewSet, PartyOnboardingViewSet
)
from api.views_orders import (
    OrderViewSet,
    transaction_sales,
    transaction_sales_detail,
    transaction_approvals,
    transaction_approval_detail,
    transaction_approve,
    transaction_dispatch,
    transaction_reject,
    transaction_dispatch_log_detail,
    transaction_deleted_sales,
)

from api.views_busy import sync_busy_data, get_party_ledger, search_busy_parties, import_busy_ledger, get_sync_status, ledger_requests_view, fulfill_ledger_request
from api.views_party_ledger import (
    cn_discount_requests_list_create,
    review_cn_discount_request,
    get_live_party_ledger,
    add_party_ledger_entry,
    delete_party_ledger_entry,
    set_party_opening_balance,
    import_party_ledger_file,
)
from api.views_travel import (
    travel_today, travel_start, travel_end, travel_my_history,
    travel_hr_logs, travel_hr_verify, travel_hr_update_log, travel_hr_manual_entry,
    travel_plan, travel_add_unplanned_stop,
    travel_punch_stop_visit, travel_so_scorecard, travel_hr_field_visits
)
from api.views_sales_target import (
    list_sales_targets, upsert_sales_target, copy_previous_targets, get_target_masters
)
from api.views_rtgs import RtgsPaymentRequestViewSet



router = DefaultRouter(trailing_slash=False)
router.register('companies', CompanyViewSet, basename='companies')
router.register('users', UserViewSet, basename='users')
router.register('products', ProductViewSet, basename='products')
router.register('masters/categories', CategoryViewSet, basename='masters-categories')
router.register('masters/brands', BrandViewSet, basename='masters-brands')
router.register('masters/warehouses', WarehouseViewSet, basename='masters-warehouses')
router.register('masters/units', UnitViewSet, basename='masters-units')
router.register('masters/regions', RegionViewSet, basename='masters-regions')
router.register('masters/markets', MarketViewSet, basename='masters-markets')
router.register('masters/suppliers', SupplierViewSet, basename='masters-suppliers')
router.register('masters/labours', LabourViewSet, basename='masters-labours')
router.register('dealers', DealerViewSet, basename='dealers')
router.register('distributors', DistributorViewSet, basename='distributors')
router.register('sales', OrderViewSet, basename='sales')
router.register('visits', VisitViewSet, basename='visits')
router.register('expenses', ExpenseViewSet, basename='expenses')
router.register('bom', BOMViewSet, basename='bom')
router.register('crm/leads', LeadViewSet, basename='crm-leads')
router.register('onboarding', PartyOnboardingViewSet, basename='onboarding')
router.register('broadcasts', BroadcastViewSet, basename='broadcasts')
router.register('payments', PaymentReceiptViewSet, basename='payments')
router.register('estimates', EstimateViewSet, basename='estimates')
router.register('rtgs/requests', RtgsPaymentRequestViewSet, basename='rtgs-requests')

from api.views_hr import (
    hr_employees, hr_employees_detail, hr_employee_toggle_active,
    hr_attendance, hr_generate_payroll, hr_finalize_payroll, hr_mark_slip_paid, hr_employee_ledger, hr_ledger_payment, hr_ledger_delete, hr_deleted_ledger_entries, hr_employee_change_status,
    hr_loans, hr_loan_set_off, hr_salary_slips,
    hr_departments, hr_departments_detail,
    hr_designations, hr_designations_detail,
    hr_leave_types, hr_leave_types_detail,
    hr_leave_balances, hr_leave_records,
    hr_workforce_intelligence
)
from api.views_director import director_boardroom_command_center
from api.views_daily_planner import (
    planner_day, planner_tasks, planner_task_detail,
    planner_task_carry_forward, planner_report, planner_report_review,
    planner_recurring, planner_recurring_detail, planner_recurring_apply,
    planner_analytics,
)
from api.leave_views import hr_leave_policies, hr_leave_policies_detail, hr_leave_allocate, hr_leave_auto_fetch, hr_leave_records_detail

urlpatterns = [
    # Auth
    path('auth/login', auth_login, name='auth-login'),
    path('auth/register', auth_register, name='auth-register'),
    path('auth/create-company', auth_create_company, name='auth-create-company'),
    path('auth/refresh', auth_refresh, name='auth-refresh'),
    path('auth/permissions', auth_permissions, name='auth-permissions'),
    path('auth/permissions/<str:perm_id>', auth_permissions, name='auth-permissions-detail'),
    
    # Push Notifications
    path('webpush/subscribe', subscribe, name='webpush-subscribe'),
    path('webpush/unsubscribe', unsubscribe, name='webpush-unsubscribe'),
    path('webpush/vapid-public-key', vapid_public_key, name='webpush-vapid-public-key'),
    
    # Master custom settings
    path('masters/settings', master_settings, name='master-settings'),
    path('masters/products', ProductViewSet.as_view({'get': 'list'}), name='master-products'),
    path('masters/users/<str:pk>/assignments', user_assignments, name='master-user-assignments'),
    path('bulk/<str:entity>/template', bulk_template, name='bulk-template'),
    path('bulk/<str:entity>/import', bulk_import, name='bulk-import'),
    path('system/database-export', database_export, name='database-export'),
    path('system/local-backup-status', local_backup_status_view, name='local-backup-status'),
    path('system/download-postgres-dump', download_postgres_dump_view, name='download-postgres-dump'),
    path('system/auto-backup-schedule', schedule_local_backup_view, name='auto-backup-schedule'),
    path('system/local-backups', list_local_backups_view, name='local-backups'),
    path('system/restore-postgres-dump', restore_postgres_dump_view, name='restore-postgres-dump'),
    path('system/logs', create_system_log, name='system-logs-create'),
    path('system/logs/list', list_system_logs, name='system-logs-list'),
    path('system/logs/clear', clear_system_logs, name='system-logs-clear'),
    
    # Reports
    path('reports/dashboard-kpis', report_dashboard_kpis, name='report-dashboard-kpis'),
    path('reports/sales-summary', report_sales_summary, name='report-sales-summary'),
    path('reports/low-stock', report_low_stock, name='report-low-stock'),
    path('reports/daily', report_daily, name='report-daily'),
    path('reports/current-stock', report_current_stock, name='report-current-stock'),
    path('reports/stock-ledger/<str:pk>', report_stock_ledger, name='report-stock-ledger'),
    path('reports/aggregate-stock', report_aggregate_stock, name='report-aggregate-stock'),
    path('reports/global-inventory', report_global_inventory, name='report-global-inventory'),
    path('reports/stocks-by-warehouse', report_stocks_by_warehouse, name='report-stocks-by-warehouse'),
    path('reports/stock-integrity-audit', report_stock_integrity_audit, name='report-stock-integrity-audit'),
    path('reports/inventory-suggestions', report_inventory_suggestions, name='report-inventory-suggestions'),

    
    # Analytics & Decision Intelligence
    path('analytics/trigger-etl', trigger_analytics_etl, name='analytics-trigger-etl'),
    path('analytics/kpis', get_analytics_kpis, name='analytics-kpis'),
    path('analytics/predictions', get_analytics_predictions, name='analytics-predictions'),
    path('analytics/alerts', get_analytics_alerts, name='analytics-alerts'),
    path('analytics/alerts/<str:pk>/action', action_analytics_alert, name='analytics-alerts-action'),
    path('analytics/cfo-liquidity', get_analytics_cfo_liquidity, name='analytics-cfo-liquidity'),
    path('analytics/bottlenecks', get_analytics_bottlenecks, name='analytics-bottlenecks'),
    path('analytics/data-quality', get_analytics_data_quality, name='analytics-data-quality'),
    
    # Transactions
    path('transactions/purchases', transaction_purchases, name='tx-purchases'),
    path('transactions/purchases/<str:pk>', transaction_purchase_detail, name='tx-purchase-detail'),
    path('transactions/sales', transaction_sales, name='tx-sales'),
    path('transactions/sales/<str:pk>', transaction_sales_detail, name='tx-sales-detail'),
    path('transactions/dispatch-logs/<str:pk>', transaction_dispatch_log_detail, name='tx-dispatch-log-detail'),
    path('transactions/deleted-sales', transaction_deleted_sales, name='tx-deleted-sales'),
    path('transactions/approvals', transaction_approvals, name='tx-approvals'),
    path('transactions/approvals/<str:pk>', transaction_approval_detail, name='tx-approval-detail'),
    path('transactions/approvals/<str:pk>/approve', transaction_approve, name='tx-approve'),
    path('transactions/approvals/<str:pk>/dispatch', transaction_dispatch, name='tx-dispatch'),
    path('transactions/approvals/<str:pk>/reject', transaction_reject, name='tx-reject'),
    path('transactions/productions', transaction_productions, name='tx-productions'),
    path('transactions/productions/<str:pk>', transaction_productions_detail, name='tx-production-detail'),
    path('transactions/productions/<str:pk>/materials', transaction_production_materials, name='tx-production-materials'),
    path('transactions/productions/migrate-db/run', fix_old_productions, name='tx-production-migrate'),
    # HR & Payroll
    path('hr/departments', hr_departments, name='hr-departments'),
    path('hr/departments/<str:pk>', hr_departments_detail, name='hr-departments-detail'),
    path('hr/designations', hr_designations, name='hr-designations'),
    path('hr/designations/<str:pk>', hr_designations_detail, name='hr-designations-detail'),
    path('hr/employees', hr_employees, name='hr-employees'),
    path('hr/employees/<str:pk>', hr_employees_detail, name='hr-employee-detail'),
    path('hr/employees/<str:pk>/change-status', hr_employee_change_status, name='hr-employee-change-status'),
    path('hr/employees/<str:pk>/toggle-active', hr_employee_toggle_active, name='hr-employee-toggle-active'),
    path('hr/attendance', hr_attendance, name='hr-attendance'),
    path('hr/payroll/generate', hr_generate_payroll, name='hr-payroll-generate'),
    path('hr/payroll/finalize', hr_finalize_payroll, name='hr-payroll-finalize'),
    path('hr/payroll/mark-paid', hr_mark_slip_paid, name='hr-payroll-mark-paid'),
    path('hr/ledger/deleted', hr_deleted_ledger_entries, name='hr-ledger-deleted'),
    path('hr/ledger/entry/<str:entry_id>/delete', hr_ledger_delete, name='hr-ledger-delete'),
    path('hr/ledger/payment', hr_ledger_payment, name='hr-ledger-payment'),
    path('hr/ledger/<str:labour_id>', hr_employee_ledger, name='hr-employee-ledger'),
    path('hr/loans', hr_loans, name='hr-loans'),
    path('hr/loans/set-off', hr_loan_set_off, name='hr-loan-set-off'),
    path('hr/salary-slips', hr_salary_slips, name='hr-salary-slips'),
    
    # Leave Management
    path('hr/leave-types', hr_leave_types, name='hr-leave-types'),
    path('hr/leave-types/<str:pk>', hr_leave_types_detail, name='hr-leave-types-detail'),
    path('hr/leave-balances', hr_leave_balances, name='hr-leave-balances'),
    path('hr/leave-records', hr_leave_records, name='hr-leave-records'),
    path('hr/leave-records/<str:pk>', hr_leave_records_detail, name='hr-leave-records-detail'),
    path('hr/leaves/auto-fetch', hr_leave_auto_fetch, name='hr-leave-auto-fetch'),
    path('hr/leave-policies', hr_leave_policies, name='hr-leave-policies'),
    path('hr/leave-policies/<str:pk>', hr_leave_policies_detail, name='hr-leave-policies-detail'),
    path('hr/leaves/allocate', hr_leave_allocate, name='hr-leave-allocate'),
    path('hr/workforce-intelligence', hr_workforce_intelligence, name='hr-workforce-intelligence'),
    re_path(r'^hr/workforce-intelligence/?$', hr_workforce_intelligence, name='hr-workforce-intelligence-slash'),

    path('transactions/adjustments', transaction_adjustments, name='tx-adjustments'),
    path('transactions/adjustments/coupon-convert', transaction_coupon_convert, name='tx-coupon-convert'),
    path('transactions/adjustments/<str:pk>', transaction_adjustments_detail, name='tx-adjustment-detail'),
    # Note: the old transactions/attendance was replaced by hr/attendance, but keeping dummy routes to prevent old frontend breakage
    path('transactions/attendance', transaction_attendance, name='tx-attendance'),
    path('transactions/attendance/<str:pk>', transaction_attendance_detail, name='tx-attendance-detail'),
    path('transactions/returns', transaction_returns, name='tx-returns'),
    path('transactions/purchase-orders', transaction_purchase_orders, name='tx-purchase-orders'),
    path('transactions/purchase-orders/<str:pk>', transaction_purchase_order_detail, name='tx-purchase-order-detail'),
    path('transactions/purchase-orders/<str:pk>/items', transaction_purchase_order_items, name='tx-purchase-order-items'),
    
    # System Health
    path('health', system_health, name='system-health'),
    path('metrics', system_metrics, name='system-metrics'),
    
    # Busy Integration
    path('busy/sync', sync_busy_data, name='busy-sync'),
    path('busy/sync-status', get_sync_status, name='busy-sync-status'),
    path('busy/ledger/<str:party_code>', get_party_ledger, name='busy-ledger'),
    path('busy/search-parties', search_busy_parties, name='busy-search-parties'),
    path('busy/import-ledger', import_busy_ledger, name='busy-import-ledger'),
    path('busy/ledger-requests', ledger_requests_view, name='busy-ledger-requests'),
    path('busy/ledger-requests/<int:req_id>/fulfill', fulfill_ledger_request, name='busy-fulfill-request'),
    
    # Daily Travel (KM Punch), Tour Planning & HR Verification
    path('travel/today', travel_today, name='travel-today'),
    path('travel/plan', travel_plan, name='travel-plan'),
    path('travel/stops/unplanned', travel_add_unplanned_stop, name='travel-unplanned-stop'),
    path('travel/stops/punch-visit', travel_punch_stop_visit, name='travel-punch-visit'),
    path('travel/start', travel_start, name='travel-start'),
    path('travel/end', travel_end, name='travel-end'),
    path('travel/my-history', travel_my_history, name='travel-my-history'),
    path('travel/hr/logs', travel_hr_logs, name='travel-hr-logs'),
    path('travel/hr/logs/<str:pk>', travel_hr_update_log, name='travel-hr-update-log'),
    path('travel/hr/manual-entry', travel_hr_manual_entry, name='travel-hr-manual-entry'),
    path('travel/hr/verify/<str:pk>', travel_hr_verify, name='travel-hr-verify'),
    path('travel/hr/field-visits', travel_hr_field_visits, name='travel-hr-field-visits'),
    path('travel/so-scorecard', travel_so_scorecard, name='travel-so-scorecard'),

    # HR Sales Target Management & Allocation
    path('hr/sales-targets', list_sales_targets, name='hr-sales-targets-list'),
    path('hr/sales-targets/save', upsert_sales_target, name='hr-sales-targets-save'),
    path('hr/sales-targets/copy-previous', copy_previous_targets, name='hr-sales-targets-copy'),
    path('hr/sales-targets/masters', get_target_masters, name='hr-sales-targets-masters'),

    # Live Party Financial Ledger & Credit Note / Discount Approvals
    path('parties/cn-requests', cn_discount_requests_list_create, name='cn-discount-requests'),
    path('parties/cn-requests/<str:pk>/review', review_cn_discount_request, name='cn-discount-review'),
    path('parties/ledger/<str:party_type>/<str:party_id>', get_live_party_ledger, name='live-party-ledger'),
    path('parties/ledger-entry', add_party_ledger_entry, name='add-party-ledger-entry'),
    path('parties/ledger-entry/<str:entry_id>', delete_party_ledger_entry, name='delete-party-ledger-entry'),
    path('parties/opening-balance', set_party_opening_balance, name='set-party-opening-balance'),
    path('parties/import-ledger', import_party_ledger_file, name='import-party-ledger-file'),

    # Director / Owner Executive Boardroom Command Center
    path('director/dashboard', director_boardroom_command_center, name='director-boardroom-command-center'),
    re_path(r'^director/dashboard/?$', director_boardroom_command_center, name='director-boardroom-command-center-slash'),

    # Daily Planner, Next-Day To-Do & Work Reports (All Users)
    path('planner/day', planner_day, name='planner-day'),
    path('planner/tasks', planner_tasks, name='planner-tasks'),
    path('planner/tasks/<str:task_id>', planner_task_detail, name='planner-task-detail'),
    path('planner/tasks/<str:task_id>/carry-forward', planner_task_carry_forward, name='planner-task-carry-forward'),
    path('planner/recurring', planner_recurring, name='planner-recurring'),
    path('planner/recurring/apply', planner_recurring_apply, name='planner-recurring-apply'),
    path('planner/recurring/<str:template_id>', planner_recurring_detail, name='planner-recurring-detail'),
    path('planner/report', planner_report, name='planner-report'),
    path('planner/reports/<str:report_id>/review', planner_report_review, name='planner-report-review'),
    path('planner/analytics', planner_analytics, name='planner-analytics'),

    # CRM Unified Hub & Sync Shortcuts
    path('crm/unified-hub', LeadViewSet.as_view({'get': 'unified_hub'}), name='crm-unified-hub'),
    re_path(r'^crm/unified-hub/?$', LeadViewSet.as_view({'get': 'unified_hub'}), name='crm-unified-hub-slash'),
    path('crm/sync-inquiries', LeadViewSet.as_view({'post': 'sync_inquiries'}), name='crm-sync-inquiries'),
    re_path(r'^crm/sync-inquiries/?$', LeadViewSet.as_view({'post': 'sync_inquiries'}), name='crm-sync-inquiries-slash'),
    path('crm/dealer-quick-lookup', LeadViewSet.as_view({'get': 'dealer_quick_lookup'}), name='crm-dealer-quick-lookup'),

    # Trailing slash compatibility
    path('expenses/', ExpenseViewSet.as_view({'get': 'list', 'post': 'create'}), name='expenses-slash'),
    path('rtgs/requests/', RtgsPaymentRequestViewSet.as_view({'get': 'list', 'post': 'create'}), name='rtgs-requests-slash'),
    re_path(r'^rtgs/requests/?$', RtgsPaymentRequestViewSet.as_view({'get': 'list', 'post': 'create'}), name='rtgs-requests-both'),

    # Router endpoints
    path('', include(router.urls)),
]

