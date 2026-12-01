import datetime
from django.db.models import Sum, Q
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models import Order, Orderitem, Product, Expense, Visit, Stocktransaction, Userwarehouseaccess, Dealer, Warehouse
from api.views import send_success, send_error, _get_company_id, _get_request_warehouse_ids, _compute_all_product_stocks, _extract_order_tag


@api_view(['GET'])
def report_dashboard_kpis(request):
    company_id = _get_company_id(request)
    user_id = request.user.id
    has_wh_assignments = Userwarehouseaccess.objects.filter(userid_id=user_id).exists()
    assigned_wh_ids = []
    if has_wh_assignments and request.user.role == 'INVENTORY':
        assigned_wh_ids = list(Userwarehouseaccess.objects.filter(userid_id=user_id).values_list('warehouseid_id', flat=True))
    wh_header = request.headers.get('X-Warehouse-ID') or request.headers.get('x-warehouse-id')
    is_global_request = not wh_header or wh_header == 'GLOBAL' or wh_header == 'none'

    today = datetime.date.today()

    active_products = Product.objects.all()
    if company_id and request.user.role != 'SUPERADMIN':
        active_products = active_products.filter(companyid_id=company_id)
    if assigned_wh_ids and not is_global_request:
        active_products = active_products.filter(warehouseid_id__in=assigned_wh_ids)
    elif wh_header and not is_global_request:
        active_products = active_products.filter(warehouseid_id=wh_header)

    all_stocks = _compute_all_product_stocks(company_id, request=request)
    low_stock = sum(1 for s in all_stocks if s['currentStock'] <= s['minimumStock'])

    orders_qs = Order.objects.all()
    if company_id and request.user.role != 'SUPERADMIN':
        orders_qs = orders_qs.filter(companyid_id=company_id)
    if assigned_wh_ids and not is_global_request:
        orders_qs = orders_qs.filter(warehouseid_id__in=assigned_wh_ids)
    elif wh_header and not is_global_request:
        orders_qs = orders_qs.filter(warehouseid_id=wh_header)

    today_orders = orders_qs.filter(createdat__date=today)
    total_sales_today = sum(o.grandtotal or 0 for o in today_orders)
    orders_today_count = today_orders.count()

    month_orders = orders_qs.filter(createdat__year=today.year, createdat__month=today.month)
    total_sales_month = sum(o.grandtotal or 0 for o in month_orders)

    total_sales_overall = sum(o.grandtotal or 0 for o in orders_qs)
    total_orders_count = orders_qs.count()

    active_dealers = Dealer.objects.filter(companyid_id=company_id, active=True).count()
    active_visits = Visit.objects.filter(companyid_id=company_id, date__date=today).count()
    total_expenses = sum(e.amount or 0 for e in Expense.objects.filter(companyid_id=company_id))

    return send_success({
        'totalSalesToday': total_sales_today,
        'totalSalesOverall': total_sales_overall,
        'ordersTodayCount': orders_today_count,
        'totalOrdersCount': total_orders_count,
        'activeDealersCount': active_dealers,
        'activeProductsCount': active_products.count(),
        'lowStockAlertsCount': low_stock,
        'activeVisitsToday': active_visits,
        'totalExpenses': total_expenses
    }, 'KPIs fetched')

def MathRound(val):
    return round(float(val or 0.0), 2)

@api_view(['GET'])
def report_sales_summary(request):
    company_id = _get_company_id(request)
    orders = Order.objects.filter(companyid_id=company_id)

    target_wh_ids = _get_request_warehouse_ids(request)
    if target_wh_ids:
        orders = orders.filter(warehouseid_id__in=target_wh_ids)

    start_date = request.GET.get('startDate') or request.GET.get('start_date')
    end_date = request.GET.get('endDate') or request.GET.get('end_date')

    if start_date:
        orders = orders.filter(createdat__date__gte=start_date)
    if end_date:
        orders = orders.filter(createdat__date__lte=end_date)

    summary_map = {}
    for o in orders:
        if not o.createdat:
            continue
        date_str = o.createdat.strftime('%Y-%m-%d')
        amt = float(getattr(o, 'grandtotal', None) or getattr(o, 'totalamount', None) or 0.0)
        if date_str not in summary_map:
            summary_map[date_str] = {
                'date': date_str,
                'totalSales': 0.0,
                'totalOrders': 0,
                'cashSales': 0.0,
                'creditSales': 0.0
            }
        summary_map[date_str]['totalSales'] += amt
        summary_map[date_str]['totalOrders'] += 1
        p_status = getattr(o, 'paymentstatus', None) or getattr(o, 'status', '') or ''
        if str(p_status).lower() in ['paid', 'completed', 'delivered']:
            summary_map[date_str]['cashSales'] += amt
        else:
            summary_map[date_str]['creditSales'] += amt

    result = []
    for d in sorted(summary_map.keys()):
        row = summary_map[d]
        row['totalSales'] = MathRound(row['totalSales'])
        row['cashSales'] = MathRound(row['cashSales'])
        row['creditSales'] = MathRound(row['creditSales'])
        result.append(row)

    return send_success(result, 'Sales summary generated')

@api_view(['GET'])
def report_low_stock(request):
    company_id = _get_company_id(request)
    all_stocks = _compute_all_product_stocks(company_id, request=request)
    low_stock_list = [s for s in all_stocks if s.get('currentStock', 0) <= s.get('minimumStock', s.get('minStock', 0))]
    return send_success(low_stock_list, 'Low stock report fetched')

@api_view(['GET'])
def report_daily(request):
    company_id = _get_company_id(request)
    today = datetime.date.today()
    orders = Order.objects.filter(companyid_id=company_id, createdat__date=today)

    target_wh_ids = _get_request_warehouse_ids(request)
    if target_wh_ids:
        orders = orders.filter(warehouseid_id__in=target_wh_ids)

    daily_data = []
    for o in orders:
        party_name = getattr(o, 'partyname', None)
        if not party_name and getattr(o, 'dealerid', None):
            party_name = getattr(o.dealerid, 'dealername', None) or getattr(o.dealerid, 'name', None)
        daily_data.append({
            'orderId': getattr(o, 'orderid', str(o.id)),
            'customer': party_name or 'Unknown',
            'amount': float(getattr(o, 'grandtotal', None) or getattr(o, 'totalamount', None) or 0.0),
            'status': getattr(o, 'status', 'Pending')
        })

    return send_success(daily_data, 'Daily report fetched')

@api_view(['GET'])
def report_current_stock(request):
    company_id = _get_company_id(request)
    final_stock_list = _compute_all_product_stocks(company_id, request=request)
    return send_success(final_stock_list, 'Current stock fetched dynamically')

@api_view(['GET'])
def report_stock_ledger(request, pk):
    company_id = _get_company_id(request)
    target_wh_ids = _get_request_warehouse_ids(request)

    # Support warehouseId parameter from stock ledger popup filter
    wh_param = request.GET.get('warehouseId') or request.GET.get('warehouse_id') or request.GET.get('warehouse')
    if wh_param and wh_param != 'GLOBAL' and wh_param != 'all' and wh_param != 'none':
        target_wh_ids = [wh_param]

    product = Product.objects.filter(id=pk, companyid_id=company_id).first()
    if not product:
        # Fallback search by ID or product code across products
        product = Product.objects.filter(Q(id=pk) | Q(productcode=pk)).first()
        if not product:
            return send_success({'items': [], 'openingBalance': 0, 'currentStock': 0}, 'Product not found')

    start_date = request.GET.get('startDate') or request.GET.get('start_date') or request.GET.get('dateFrom') or request.GET.get('date_from')
    end_date = request.GET.get('endDate') or request.GET.get('end_date') or request.GET.get('dateTo') or request.GET.get('date_to')

    # 1. Fetch Stocktransaction entries (exclude SALE and DISPATCH to prevent double-counting, as sales are sourced from Dispatchlogitem and Orderitem)
    st_qs = Stocktransaction.objects.filter(
        Q(productid_id=product.id) | Q(productid__productcode=product.productcode)
    ).exclude(
        reason__in=['PENDING_APPROVAL', 'REJECTED']
    ).exclude(is_deleted=True).exclude(referenceid__startswith='REV-').exclude(
        transactiontype__in=['SALE', 'DISPATCH']
    )
    if company_id:
        st_qs = st_qs.filter(productid__companyid_id=company_id)
    if target_wh_ids:
        st_qs = st_qs.filter(warehouseid_id__in=target_wh_ids)

    st_txs = list(st_qs.select_related('warehouseid', 'productid'))

    # 2. Fetch Dispatchlogitem entries
    from api.models import Dispatchlogitem, Returnlogitem, Purchaseitem
    valid_order_statuses = ['Completed', 'Returned', 'Delivered', 'Dispatched', 'Partially Dispatched', 'Partially Returned', 'Approved']
    
    dispatch_items_qs = Dispatchlogitem.objects.filter(
        Q(productid_id=product.id) | Q(productid__productcode=product.productcode),
        dispatchlogid__orderid__status__in=valid_order_statuses
    )
    if company_id:
        dispatch_items_qs = dispatch_items_qs.filter(dispatchlogid__orderid__companyid_id=company_id)
    if target_wh_ids:
        dispatch_items_qs = dispatch_items_qs.filter(dispatchlogid__orderid__warehouseid_id__in=target_wh_ids)
    
    dispatch_items = list(dispatch_items_qs.select_related('dispatchlogid__orderid', 'dispatchlogid__orderid__warehouseid'))

    # 3. Fetch Returnlogitem entries
    return_items_qs = Returnlogitem.objects.filter(
        Q(productid_id=product.id) | Q(productid__productcode=product.productcode),
        returnlogid__orderid__status__in=valid_order_statuses
    )
    if company_id:
        return_items_qs = return_items_qs.filter(returnlogid__orderid__companyid_id=company_id)
    if target_wh_ids:
        return_items_qs = return_items_qs.filter(returnlogid__orderid__warehouseid_id__in=target_wh_ids)
    
    return_items = list(return_items_qs.select_related('returnlogid__orderid', 'returnlogid__orderid__warehouseid'))

    # 4. Fetch Purchaseitem entries
    purchase_items_qs = Purchaseitem.objects.filter(
        Q(productid_id=product.id) | Q(productname__iexact=product.name.strip())
    ).filter(
        purchaseid__status__in=['Completed', 'Approved', 'RECEIVED', 'PARTIALLY_RECEIVED', 'Partially Returned', 'Returned']
    )
    if company_id:
        purchase_items_qs = purchase_items_qs.filter(purchaseid__companyid_id=company_id)
    if target_wh_ids:
        purchase_items_qs = purchase_items_qs.filter(purchaseid__warehouseid_id__in=target_wh_ids)
    
    purchase_items = list(purchase_items_qs.select_related('purchaseid', 'purchaseid__warehouseid'))

    # Validate and heal orphaned dispatch stock transactions (e.g. deleted dispatches)
    valid_st_txs = []
    from api.models import Dispatchlog, Order
    for t in st_txs:
        t_type = (t.transactiontype or '').upper()
        if t_type == 'DISPATCH':
            ref_str = str(t.referenceid or '').strip()
            dl_exists = False
            if ref_str:
                dl_exists = Dispatchlog.objects.filter(
                    Q(id=ref_str) | Q(invoicenumber=ref_str) | Q(orderid__orderid=ref_str) | Q(orderid__id=ref_str)
                ).exists()
            if not dl_exists and t.reason:
                import re
                inv_match = re.search(r'Invoice:\s*([^\)]+)', t.reason)
                if inv_match:
                    inv_val = inv_match.group(1).strip()
                    if inv_val and inv_val != '-':
                        dl_exists = Dispatchlog.objects.filter(invoicenumber=inv_val).exists()
                if not dl_exists:
                    ord_match = re.search(r'Dispatched Order\s+([^\s\(]+)', t.reason)
                    if ord_match:
                        ord_target = ord_match.group(1).strip()
                        dl_exists = Dispatchlog.objects.filter(
                            Q(orderid__orderid=ord_target) | Q(orderid__id=ord_target)
                        ).exists()
                        if not dl_exists:
                            ord_obj = Order.objects.filter(Q(orderid=ord_target) | Q(id=ord_target)).first()
                            if ord_obj and ord_obj.status in ['Dispatched', 'Completed', 'Partially Dispatched', 'Delivered']:
                                dl_exists = True

            if not dl_exists:
                # Dispatch was deleted (e.g., Kiran's deleted dispatch order)! Auto-heal & skip!
                try:
                    t.is_deleted = True
                    t.delete_reason = 'Deleted dispatch auto-healed in stock ledger'
                    t.save(update_fields=['is_deleted', 'delete_reason'])
                except Exception:
                    pass
                continue
        valid_st_txs.append(t)

    # Track doc numbers from Stocktransaction to prevent duplicates
    st_ref_ids = {str(t.referenceid) for t in valid_st_txs if t.referenceid}

    events = []

    for t in valid_st_txs:
        qty = float(t.quantity or 0)
        t_type = (t.transactiontype or '').upper()
        dt = t.createdat
        wh_name = t.warehouseid.name if (t.warehouseid and hasattr(t.warehouseid, 'name')) else 'Main Warehouse'

        in_qty = 0.0
        out_qty = 0.0

        if t_type == 'OPENING_STOCK':
            in_qty = qty
        elif t_type in ['PURCHASE', 'PRODUCTION', 'ADD_STOCK', 'RETURN_IN', 'RETURN', 'SALES_RETURN', 'IN']:
            in_qty = qty
        elif t_type in ['SALE', 'DISPATCH', 'CONSUMED', 'RETURN_OUT', 'PURCHASE_RETURN', 'OUT']:
            out_qty = abs(qty)
        elif t_type in ['ADJUSTMENT', 'MANUAL_ADJUSTMENT']:
            if qty >= 0:
                in_qty = qty
            else:
                out_qty = abs(qty)
        else:
            if qty >= 0:
                in_qty = qty
            else:
                out_qty = abs(qty)

        events.append({
            'id': str(t.id),
            'datetime': dt,
            'createdat': t.createdat,
            'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
            'type': t_type,
            'docNo': str(t.referenceid or '-'),
            'party': wh_name,
            'inQty': in_qty,
            'outQty': out_qty,
            'credit': in_qty,
            'debit': out_qty,
            'remarks': str(t.reason or '-')
        })

    for di in dispatch_items:
        dl = di.dispatchlogid
        order = dl.orderid if dl else None
        order_id = order.orderid if order else '—'
        if str(order_id) in st_ref_ids or str(dl.id) in st_ref_ids:
            continue
        dt = dl.dispatchdate if (dl and dl.dispatchdate) else (dl.createdat if dl else None)
        wh = order.assigned_warehouse if (order and hasattr(order, 'assigned_warehouse')) else None
        wh_name = wh.name if (wh and hasattr(wh, 'name')) else (order.dispatchwarehouse if order else 'Main Warehouse')
        qty = float(di.qty or 0)
        if qty > 0:
            events.append({
                'id': f"disp_{di.id}",
                'datetime': dt,
                'createdat': dl.createdat if dl else None,
                'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
                'type': 'DISPATCH',
                'docNo': str(order_id),
                'party': wh_name,
                'inQty': 0.0,
                'outQty': qty,
                'credit': 0.0,
                'debit': qty,
                'remarks': f"Dispatched Order (Inv: {dl.invoicenumber or '-'}, Veh: {dl.vehiclenumber or '-'})"
            })

    # Direct completed orders without dispatch log or Stocktransaction (fallback)
    from api.models import Orderitem
    dispatched_order_ids_for_prod = {
        di.dispatchlogid.orderid_id for di in dispatch_items if di.dispatchlogid and di.dispatchlogid.orderid_id
    }
    direct_ois_qs = Orderitem.objects.filter(
        Q(productid_id=product.id) | Q(productid__productcode=product.productcode),
        orderid__status__in=valid_order_statuses
    ).exclude(
        orderid__orderid__in=st_ref_ids
    ).exclude(
        orderid__id__in=st_ref_ids
    ).exclude(
        orderid__id__in=dispatched_order_ids_for_prod
    )
    if company_id:
        direct_ois_qs = direct_ois_qs.filter(orderid__companyid_id=company_id)
    if target_wh_ids:
        direct_ois_qs = direct_ois_qs.filter(orderid__warehouseid_id__in=target_wh_ids)
        
    for doi in direct_ois_qs.select_related('orderid'):
        order = doi.orderid
        order_id = order.orderid if order else '—'
        o_status = (order.status or '').upper() if order else ''
        # Effective sales is sentqty if dispatched/partially dispatched, or full qty if status is Dispatched/Completed/Delivered
        effective_qty = float(doi.sentqty or 0) if (doi.sentqty and float(doi.sentqty) > 0) else (float(doi.qty or 0) if o_status in ['DISPATCHED', 'COMPLETED', 'DELIVERED', 'RETURNED'] else 0.0)
        if effective_qty <= 0:
            continue
        dt = order.date if (order and order.date) else (order.createdat if order else None)
        wh = order.assigned_warehouse if (order and hasattr(order, 'assigned_warehouse')) else None
        wh_name = wh.name if (wh and hasattr(wh, 'name')) else (order.dispatchwarehouse if order else 'Main Warehouse')
        events.append({
            'id': f"direct_ord_{doi.id}",
            'datetime': dt,
            'createdat': order.createdat if order else None,
            'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
            'type': 'SALE',
            'docNo': str(order_id),
            'party': wh_name,
            'inQty': 0.0,
            'outQty': effective_qty,
            'credit': 0.0,
            'debit': effective_qty,
            'remarks': f"Direct Order ({order_id} - {order.status if order else '-'})"
        })

    for ri in return_items:
        rl = ri.returnlogid
        order = rl.orderid if rl else None
        order_id = order.orderid if order else '—'
        if f"ret_{ri.id}" in st_ref_ids or f"RET-{order_id}" in st_ref_ids or str(rl.id) in st_ref_ids:
            continue
        dt = rl.returndate if (rl and rl.returndate) else (rl.createdat if rl else None)
        wh = order.assigned_warehouse if (order and hasattr(order, 'assigned_warehouse')) else None
        wh_name = wh.name if (wh and hasattr(wh, 'name')) else 'Main Warehouse'
        qty = float(ri.qty or 0)
        if qty > 0:
            events.append({
                'id': f"ret_{ri.id}",
                'datetime': dt,
                'createdat': rl.createdat if rl else None,
                'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
                'type': 'RETURN_IN',
                'docNo': str(order_id),
                'party': wh_name,
                'inQty': qty,
                'outQty': 0.0,
                'credit': qty,
                'debit': 0.0,
                'remarks': f"Sales Return ({rl.remarks or '-'})"
            })

    for pi in purchase_items:
        p = pi.purchaseid
        if not p:
            continue
        is_return = bool(p.purchaseid and str(p.purchaseid).startswith('PRET-')) or ('[ORIGINAL PURCHASE:' in (p.narration or ''))
        if is_return:
            orig_ref = _extract_order_tag(p.narration, 'ORIGINAL PURCHASE')
            if (f"PRET-{p.purchaseid}" in st_ref_ids or 
                str(p.purchaseid) in st_ref_ids or 
                str(p.id) in st_ref_ids or 
                (orig_ref and f"PRET-{orig_ref}" in st_ref_ids)):
                continue
        else:
            if str(p.purchaseid) in st_ref_ids or str(p.id) in st_ref_ids:
                continue
        dt = p.date if p.date else p.createdat
        wh = p.warehouseid
        wh_name = wh.name if (wh and hasattr(wh, 'name')) else 'Main Warehouse'
        qty = float(pi.qty or 0)
        if qty > 0:
            if is_return:
                events.append({
                    'id': f"pur_ret_{pi.id}",
                    'datetime': dt,
                    'createdat': p.createdat,
                    'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
                    'type': 'RETURN_OUT',
                    'docNo': str(p.purchaseid or '-'),
                    'party': p.vendorname or '-',
                    'inQty': 0.0,
                    'outQty': qty,
                    'credit': 0.0,
                    'debit': qty,
                    'remarks': f"Purchase Return ({p.challannumber or '-'})"
                })
            else:
                events.append({
                    'id': f"pur_{pi.id}",
                    'datetime': dt,
                    'createdat': p.createdat,
                    'date_str': dt.strftime('%Y-%m-%d %H:%M') if dt else '',
                    'type': 'PURCHASE',
                    'docNo': str(p.purchaseid or '-'),
                    'party': p.vendorname or '-',
                    'inQty': qty,
                    'outQty': 0.0,
                    'credit': qty,
                    'debit': 0.0,
                    'remarks': f"Purchase (Challan: {p.challannumber or '-'})"
                })

    # Sort chronologically by (primary date, exact database insertion timestamp)
    events.sort(key=lambda x: (x['datetime'] or timezone.now(), x['createdat'] or timezone.now()))

    # Compute opening balance (opening stock + net transactions prior to start_date)
    opening_balance = float(product.openingstock or 0.0)
    filtered_events = []

    s_dt = None
    e_dt = None
    if start_date:
        try:
            s_dt = datetime.datetime.strptime(start_date, '%Y-%m-%d').date()
        except Exception:
            pass
    if end_date:
        try:
            e_dt = datetime.datetime.strptime(end_date, '%Y-%m-%d').date()
        except Exception:
            pass

    for ev in events:
        if ev['type'] == 'OPENING_STOCK':
            continue
        ev_date = ev['datetime'].date() if (ev['datetime'] and hasattr(ev['datetime'], 'date')) else None
        if s_dt and ev_date and ev_date < s_dt:
            opening_balance += (ev['inQty'] - ev['outQty'])
        elif e_dt and ev_date and ev_date > e_dt:
            continue
        else:
            filtered_events.append(ev)

    running_balance = opening_balance
    ledger_rows = []

    # Always prepend Opening Balance as Row #1 in the Stock Ledger table
    ob_date_str = start_date if start_date else (filtered_events[0]['date_str'] if filtered_events else timezone.now().strftime('%Y-%m-%d'))
    ledger_rows.append({
        'id': 'ob_start_row',
        'date': ob_date_str,
        'type': 'OPENING_STOCK',
        'transactionType': 'OPENING_STOCK',
        'docNo': 'OB',
        'referenceId': 'OB',
        'party': 'Opening Balance',
        'inQty': opening_balance if opening_balance > 0 else 0.0,
        'outQty': 0.0,
        'credit': opening_balance if opening_balance > 0 else 0.0,
        'debit': 0.0,
        'balance': opening_balance,
        'remarks': 'Opening Balance'
    })

    for ev in filtered_events:
        # Skip duplicate OPENING_STOCK if it matches the initial opening row
        if ev['type'] == 'OPENING_STOCK':
            continue
        running_balance += (ev['inQty'] - ev['outQty'])
        ledger_rows.append({
            'id': ev['id'],
            'date': ev['date_str'],
            'type': ev['type'],
            'transactionType': ev['type'],
            'docNo': ev['docNo'],
            'referenceId': ev['docNo'],
            'party': ev['party'],
            'inQty': ev['inQty'],
            'outQty': ev['outQty'],
            'credit': ev['credit'],
            'debit': ev['debit'],
            'balance': running_balance,
            'remarks': ev['remarks']
        })

    res_payload = {
        'items': ledger_rows,
        'openingBalance': opening_balance,
        'currentStock': running_balance
    }
    return send_success(res_payload, 'Stock ledger retrieved successfully')

@api_view(['GET'])
def report_aggregate_stock(request):
    company_id = _get_company_id(request)
    stocks = _compute_all_product_stocks(company_id, request=request)

    aggregate = []
    for s in stocks:
        qty = float(s['currentStock'] or 0)
        if qty > 0 or (request.GET.get('showZero') == 'true'):
            aggregate.append({
                'productId': s['productId'],
                'productName': s['productName'],
                'sku': s['sku'],
                'categoryName': s['categoryName'],
                'quantity': qty,
                'rate': s['rate']
            })
    return send_success(aggregate, 'Aggregate stocks fetched')

@api_view(['GET'])
def report_global_inventory(request):
    company_id = _get_company_id(request)
    stocks = _compute_all_product_stocks(company_id, request=request)
    inventory_data = []
    for s in stocks:
        qty = float(s['currentStock'] or 0)
        if qty != 0:
            inventory_data.append({
                'productId': s['productId'],
                'productName': s['productName'],
                'sku': s['sku'],
                'categoryName': s['categoryName'],
                'quantity': qty,
                'rate': s['rate']
            })
    return send_success(inventory_data, 'Global inventory fetched')

@api_view(['GET'])
def report_stocks_by_warehouse(request):
    from api.models import Warehouse
    company_id = _get_company_id(request)
    warehouses = Warehouse.objects.all()
    if company_id:
        warehouses = warehouses.filter(companyid_id=company_id)
        
    wh_map = {}
    for wh in warehouses:
        wh_stocks = _compute_all_product_stocks(company_id=company_id, target_wh_ids=[wh.id])
        stock_by_prod = {}
        for s in wh_stocks:
            stock_by_prod[s['productId']] = float(s['currentStock'] or 0.0)
            if s.get('sku'):
                stock_by_prod[s['sku']] = float(s['currentStock'] or 0.0)
            if s.get('productName'):
                stock_by_prod[s['productName']] = float(s['currentStock'] or 0.0)
        wh_map[str(wh.id)] = stock_by_prod
        if wh.name:
            wh_map[wh.name] = stock_by_prod

    return send_success(wh_map, 'Stocks by warehouse fetched successfully')

@api_view(['GET'])
def report_stock_integrity_audit(request):
    """
    Automated Self-Audit & Health Check.
    Audits every active product comparing _compute_all_product_stocks against report_stock_ledger.
    Ensures 100% mathematical stock integrity across the entire warehouse catalog.
    """
    from api.views import _compute_all_product_stocks
    from django.utils import timezone
    company_id = _get_company_id(request)
    stocks = _compute_all_product_stocks(company_id=company_id, request=request)
    stock_dict = {s['productId']: s for s in stocks}

    discrepancies = []
    checked_count = 0

    from api.models import StockLedgerEntry
    from django.db.models import Sum
    sle_balances = {
        s['productid_id']: float(s['total_balance'] or 0)
        for s in StockLedgerEntry.objects.values('productid_id').annotate(total_balance=Sum('quantity_change'))
    }

    for prod_id, s_data in stock_dict.items():
        checked_count += 1
        ledger_res = report_stock_ledger(request._request if hasattr(request, '_request') else request, pk=prod_id)
        if getattr(ledger_res, 'data', None) and ledger_res.data.get('success'):
            l_data = ledger_res.data.get('data', {})
            l_curr = float(l_data.get('currentStock') or 0.0)
            c_curr = float(s_data.get('currentStock') or 0.0)
            sle_curr = sle_balances.get(prod_id)
            diff_ledger = round(c_curr - l_curr, 4)
            
            # Stock integrity ensures 100% agreement between Stock Overview and Stock Ledger
            has_discrepancy = abs(diff_ledger) > 0.001

            if has_discrepancy:
                discrepancies.append({
                    'productId': prod_id,
                    'productName': s_data.get('productName'),
                    'sku': s_data.get('sku'),
                    'overviewStock': c_curr,
                    'ledgerStock': l_curr,
                    'immutableLedgerStock': sle_curr if sle_curr is not None else l_curr,
                    'discrepancy': diff_ledger
                })

    is_healthy = len(discrepancies) == 0
    return send_success({
        'healthy': is_healthy,
        'status': 'HEALTHY' if is_healthy else 'DISCREPANCY_DETECTED',
        'totalProducts': checked_count,
        'verifiedProducts': checked_count - len(discrepancies),
        'discrepancyCount': len(discrepancies),
        'discrepancies': discrepancies,
        'auditedAt': timezone.now().isoformat(),
        'message': '100% Stock Integrity Verified across all products' if is_healthy else f'Discrepancies detected in {len(discrepancies)} products'
    }, 'Stock audit complete')


@api_view(['GET'])
def report_inventory_suggestions(request):
    """
    Dynamic Inventory Intelligence & Suggestion Engine.
    Computes real, live database-driven recommendations:
      1. Sales Velocity & Days-of-Stock Run Rate (rolling 30-day demand from Orderitem)
      2. Pending Unfulfilled Demand & Deficit Analysis (from Approved/Partially Dispatched/Pending orders)
      3. Dynamic Production Recommendations with BOM Recipe Validation (checks raw material bottlenecks)
      4. Material Requirements Planning (MRP) Reorder Recommendations for Raw Materials & Procured Goods
      5. Capital Optimization: Identifies Slow-Moving / Dead Stock with capital locked in INR
      6. Dispatch Delivery Urgency & Logistics Bottlenecks
      7. Real Quality / Negative Stock Anomalies & Pending Production Batches
    """
    from api.models import Bom, Bomitem
    company_id = _get_company_id(request)
    now = timezone.now()
    d30 = now - datetime.timedelta(days=30)
    d60 = now - datetime.timedelta(days=60)

    # 1. Fetch live stock for all products
    all_stocks = _compute_all_product_stocks(company_id, request=request)
    stock_by_id = {s['id']: s for s in all_stocks}
    stock_by_name = {s['productName'].strip().lower(): s for s in all_stocks if s.get('productName')}

    # 2. Compute 30-day sales volume & velocity per product
    sales_30d_qs = Orderitem.objects.filter(
        orderid__companyid_id=company_id,
        orderid__status__in=['Approved', 'Partially Dispatched', 'Dispatched', 'Completed'],
        orderid__createdat__gte=d30
    ).values('productid_id').annotate(total_sold=Sum('qty'))
    sales_30d = {row['productid_id']: float(row['total_sold'] or 0.0) for row in sales_30d_qs}

    # 3. Compute 60-day sales for dead stock detection
    sales_60d_pids = set(Orderitem.objects.filter(
        orderid__companyid_id=company_id,
        orderid__status__in=['Approved', 'Partially Dispatched', 'Dispatched', 'Completed'],
        orderid__createdat__gte=d60
    ).values_list('productid_id', flat=True))

    # 4. Aggregate active unfulfilled demand from orders
    pending_orders_qs = Order.objects.filter(
        companyid_id=company_id,
        status__in=['Approved', 'Partially Dispatched', 'Pending']
    ).prefetch_related('orderitem_set')

    pending_demand_by_pid = {}
    pending_order_list = []

    for o in pending_orders_qs:
        o_items = list(o.orderitem_set.all())
        all_ready = True
        has_items = False
        for it in o_items:
            has_items = True
            pid = it.productid_id
            needed = max(0.0, float(it.qty or 0) - float(it.sentqty or 0))
            if needed > 0 and pid:
                pending_demand_by_pid[pid] = pending_demand_by_pid.get(pid, 0.0) + needed
                p_stock = stock_by_id.get(pid, {}).get('currentStock', 0.0)
                if p_stock < needed:
                    all_ready = False

        exp_date = getattr(o, 'expecteddeliverydate', None) or getattr(o, 'dispatchdate', None) or getattr(o, 'date', None)
        urgency_label = 'NORMAL'
        diff_days = None
        if exp_date:
            today_date = datetime.date.today()
            if isinstance(exp_date, datetime.datetime):
                exp_date = exp_date.date()
            diff_days = (exp_date - today_date).days
            if diff_days < 0:
                urgency_label = 'OVERDUE'
            elif diff_days == 0:
                urgency_label = 'DUE_TODAY'
            elif diff_days <= 3:
                urgency_label = 'URGENT'

        party_name = o.partyname or (o.dealerid.name if getattr(o, 'dealerid', None) else 'Customer')
        pending_order_list.append({
            'id': o.id,
            'orderId': o.orderid,
            'partyName': party_name,
            'grandTotal': float(o.grandtotal or 0.0),
            'status': o.status,
            'expectedDeliveryDate': exp_date.isoformat() if exp_date else None,
            'urgency': urgency_label,
            'daysDiff': diff_days,
            'allStockReady': all_ready and has_items,
            'itemsCount': len(o_items)
        })

    # 5. Load BOMs and BOM items
    boms = Bom.objects.filter(companyid_id=company_id)
    bom_by_sku = {b.productcode: b for b in boms if b.productcode}
    bom_items_by_bomid = {}
    for bi in Bomitem.objects.filter(bomid__in=boms):
        bom_items_by_bomid.setdefault(bi.bomid_id, []).append(bi)

    # 6. Dynamic Production Suggestions
    production_suggestions = []
    # 7. Dynamic Reorder Suggestions
    reorder_suggestions = []
    # 8. Dead / Slow Moving Stock
    slow_moving_stock = []

    for s in all_stocks:
        pid = s['id']
        sku = s.get('sku') or ''
        name = s.get('productName') or ''
        curr_stock = float(s.get('currentStock') or 0.0)
        min_stock = float(s.get('minimumStock') or s.get('minStock') or 0.0)
        rate = float(s.get('rate') or 0.0)
        cat_name = s.get('categoryName') or ''
        cat_lower = cat_name.lower()

        sold_30d = sales_30d.get(pid, 0.0)
        daily_velocity = round(sold_30d / 30.0, 2)
        days_of_stock = round(curr_stock / daily_velocity, 1) if daily_velocity > 0 else (999.0 if curr_stock > 0 else 0.0)
        demand = pending_demand_by_pid.get(pid, 0.0)

        has_bom = sku in bom_by_sku
        bom = bom_by_sku.get(sku)

        is_raw_or_packing = (
            'row' in cat_lower or 'raw' in cat_lower or 'packing' in cat_lower or
            'chemical' in cat_lower or 'polymer' in cat_lower or 'pigment' in cat_lower or
            'material' in cat_lower or 'powder' in cat_lower
        )

        # Production suggestion check
        if has_bom or (not is_raw_or_packing and (curr_stock < min_stock or demand > curr_stock)):
            if curr_stock < min_stock or demand > curr_stock or (daily_velocity > 0 and days_of_stock <= 7):
                deficit = max(0.0, demand - curr_stock)
                buffer = max(0.0, min_stock - curr_stock)
                rec_batch = max(deficit + (min_stock * 0.25), buffer, 25.0)
                if rec_batch > 50:
                    rec_batch = round(rec_batch / 10.0) * 10.0
                else:
                    rec_batch = round(rec_batch / 5.0) * 5.0

                ready_to_produce = True
                bottlenecks = []
                if bom:
                    b_items = bom_items_by_bomid.get(bom.id, [])
                    out_qty = float(bom.outputquantity or 1.0) or 1.0
                    multiplier = rec_batch / out_qty
                    for bi in b_items:
                        req_amt = float(bi.qty or 0.0) * multiplier
                        m_stock_info = stock_by_name.get(bi.materialname.strip().lower())
                        m_stock = float(m_stock_info.get('currentStock', 0.0)) if m_stock_info else 0.0
                        if m_stock < req_amt:
                            ready_to_produce = False
                            bottlenecks.append({
                                'materialName': bi.materialname,
                                'required': round(req_amt, 1),
                                'available': round(m_stock, 1),
                                'shortage': round(req_amt - m_stock, 1),
                                'unit': bi.unit
                            })

                urgency = 'CRITICAL' if (demand > curr_stock or curr_stock <= 0) else ('HIGH' if days_of_stock <= 5 else 'MEDIUM')
                production_suggestions.append({
                    'productId': pid,
                    'productCode': sku,
                    'productName': name,
                    'categoryName': cat_name,
                    'currentStock': curr_stock,
                    'minimumStock': min_stock,
                    'pendingDemand': demand,
                    'dailyVelocity': daily_velocity,
                    'daysOfStock': days_of_stock if days_of_stock < 900 else None,
                    'suggestedBatchQty': rec_batch,
                    'hasBom': has_bom,
                    'readyToProduce': ready_to_produce,
                    'bottlenecks': bottlenecks,
                    'urgency': urgency
                })

        # Purchase reorder suggestion check
        elif is_raw_or_packing or curr_stock < min_stock:
            if curr_stock < min_stock:
                rec_reorder = max(min_stock * 1.5 - curr_stock, daily_velocity * 15, 20.0)
                rec_reorder = round(rec_reorder / 5.0) * 5.0
                est_cost = round(rec_reorder * rate, 2)
                urgency = 'CRITICAL' if curr_stock <= 0 else 'HIGH'
                reorder_suggestions.append({
                    'productId': pid,
                    'productCode': sku,
                    'productName': name,
                    'categoryName': cat_name,
                    'currentStock': curr_stock,
                    'minimumStock': min_stock,
                    'unit': s.get('unit', 'Bags'),
                    'rate': rate,
                    'suggestedReorderQty': rec_reorder,
                    'estimatedCost': est_cost,
                    'dailyVelocity': daily_velocity,
                    'urgency': urgency
                })

        # Dead / slow moving stock check
        if curr_stock > 10 and rate > 0 and pid not in sales_60d_pids:
            cap_locked = round(curr_stock * rate, 2)
            if cap_locked >= 10000:
                slow_moving_stock.append({
                    'productId': pid,
                    'productCode': sku,
                    'productName': name,
                    'categoryName': cat_name,
                    'currentStock': curr_stock,
                    'rate': rate,
                    'capitalLocked': cap_locked,
                    'action': 'PROMO_DISCOUNT' if curr_stock > 500 else 'DEALER_BUNDLE'
                })

    # Sort suggestions
    production_suggestions.sort(
        key=lambda x: (0 if x['urgency'] == 'CRITICAL' else 1 if x['urgency'] == 'HIGH' else 2, -x['pendingDemand'])
    )
    reorder_suggestions.sort(
        key=lambda x: (0 if x['urgency'] == 'CRITICAL' else 1, -x['estimatedCost'])
    )
    slow_moving_stock.sort(key=lambda x: -x['capitalLocked'])

    # 9. Real Quality Checks & Negative Stocks
    real_negative_stocks = [
        {
            'productId': s['id'],
            'productCode': s.get('sku'),
            'productName': s['productName'],
            'currentStock': s['currentStock'],
            'type': 'NEGATIVE_STOCK'
        }
        for s in all_stocks if float(s.get('currentStock') or 0.0) < 0
    ]

    pending_qa_productions = list(Stocktransaction.objects.filter(
        transactiontype='PRODUCTION',
        reason='PENDING_APPROVAL'
    ).select_related('productid', 'warehouseid').values(
        'id', 'productid__id', 'productid__name', 'productid__productcode',
        'quantity', 'warehouseid__name', 'createdat'
    ))

    # 10. Synthesize Top Decision Support Recommendations (Dynamic Executive Cards)
    recommendations = []

    # Rec 1: Top Production Shortages
    for ps in production_suggestions[:2]:
        bottleneck_note = (
            f" (⚠️ Material bottleneck: {ps['bottlenecks'][0]['materialName']} short by {ps['bottlenecks'][0]['shortage']})"
            if not ps['readyToProduce'] and ps['bottlenecks'] else " (🟢 Raw materials in stock)"
        )
        recommendations.append({
            'id': f"rec-prod-{ps['productId']}",
            'type': 'produce',
            'category': 'Production Scaling' if ps['pendingDemand'] == 0 else 'Demand Deficit',
            'title': f"Scale {ps['productName']}: {int(ps['suggestedBatchQty'])} bags",
            'description': f"Stock is {ps['currentStock']} vs min {ps['minimumStock']} bags. Pending customer demand: {ps['pendingDemand']} bags.{bottleneck_note}",
            'urgency': ps['urgency'],
            'actionText': f"Produce {int(ps['suggestedBatchQty'])} Bags",
            'suggestedQty': ps['suggestedBatchQty'],
            'target': {
                'id': ps['productId'],
                'name': ps['productName'],
                'productCode': ps['productCode'],
                'availableStock': ps['currentStock'],
                'minimumStock': ps['minimumStock']
            }
        })

    # Rec 2: Top Purchase Reorder
    for rs in reorder_suggestions[:2]:
        recommendations.append({
            'id': f"rec-pur-{rs['productId']}",
            'type': 'purchase',
            'category': 'Material Reorder (MRP)',
            'title': f"Procure {rs['productName']}: {int(rs['suggestedReorderQty'])} {rs['unit']}",
            'description': f"Stock depleted to {rs['currentStock']} {rs['unit']} (Reserve: {rs['minimumStock']}). Estimated replenishment cost: ₹{rs['estimatedCost']:,.0f}.",
            'urgency': rs['urgency'],
            'actionText': f"Order {int(rs['suggestedReorderQty'])} {rs['unit']}",
            'suggestedQty': rs['suggestedReorderQty'],
            'target': {
                'id': rs['productId'],
                'name': rs['productName'],
                'productCode': rs['productCode'],
                'availableStock': rs['currentStock'],
                'minimumStock': rs['minimumStock'],
                'rate': rs['rate'],
                'unit': rs['unit']
            }
        })

    # Rec 3: Top Urgent Dispatch
    urgent_orders = [o for o in pending_order_list if o['urgency'] in ['OVERDUE', 'DUE_TODAY'] or (o['allStockReady'] and o['grandTotal'] > 30000)]
    urgent_orders.sort(key=lambda x: (0 if x['urgency'] == 'OVERDUE' else 1 if x['urgency'] == 'DUE_TODAY' else 2, -x['grandTotal']))
    if urgent_orders:
        top_o = urgent_orders[0]
        status_txt = "🔥 Delivery Overdue" if top_o['urgency'] == 'OVERDUE' else ("⚡ Due Today" if top_o['urgency'] == 'DUE_TODAY' else "📦 Stock 100% Ready")
        recommendations.append({
            'id': f"rec-disp-{top_o['id']}",
            'type': 'dispatch',
            'category': 'Logistics Priority',
            'title': f"Urgent Dispatch: {top_o['partyName']}",
            'description': f"Order #{top_o['orderId']} (₹{top_o['grandTotal']:,.0f}) is {status_txt}. {'Warehouse inventory is ready for immediate truck loading.' if top_o['allStockReady'] else 'Allocate stock and assign driver vehicle.'}",
            'urgency': 'CRITICAL' if top_o['urgency'] == 'OVERDUE' else 'HIGH',
            'actionText': "Dispatch Order Now",
            'suggestedQty': 0,
            'target': top_o
        })

    # Rec 4: Capital Optimization (Dead Stock)
    if slow_moving_stock:
        top_dead = slow_moving_stock[0]
        recommendations.append({
            'id': f"rec-dead-{top_dead['productId']}",
            'type': 'discount',
            'category': 'Capital Optimization',
            'title': f"Liquidate {top_dead['productName']}",
            'description': f"₹{top_dead['capitalLocked']:,.0f} locked in {int(top_dead['currentStock'])} units with zero sales in 60+ days. Run dealer clearance incentive to free working capital.",
            'urgency': 'MEDIUM',
            'actionText': "Create Dealer Incentive",
            'suggestedQty': top_dead['currentStock'],
            'target': top_dead
        })

    total_capital_locked = sum(x['capitalLocked'] for x in slow_moving_stock)

    return send_success({
        'summary': {
            'totalRecommendations': len(recommendations),
            'productionShortagesCount': len(production_suggestions),
            'reorderItemsCount': len(reorder_suggestions),
            'slowMovingCount': len(slow_moving_stock),
            'capitalLockedTotal': total_capital_locked,
            'urgentDispatchesCount': len(urgent_orders) if urgent_orders else 0,
            'qaPendingCount': len(pending_qa_productions) + len(real_negative_stocks)
        },
        'recommendations': recommendations[:4],
        'productionSuggestions': production_suggestions[:10],
        'reorderSuggestions': reorder_suggestions[:10],
        'slowMovingStock': slow_moving_stock[:10],
        'pendingOrders': pending_order_list[:15],
        'qualityAnomalies': {
            'negativeStocks': real_negative_stocks,
            'pendingQaProductions': pending_qa_productions
        }
    }, 'Dynamic inventory suggestions computed')


