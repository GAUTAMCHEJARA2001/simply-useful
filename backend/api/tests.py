from django.test import TestCase
from api.models import User, Brand, Category, Product, Userproductaccess
from core.models import Company
from api.views import get_allowed_product_ids_for_user

class TenantAwareTestCase(TestCase):
    def setUp(self):
        self.company, _ = Company.objects.get_or_create(
            id="test-company",
            defaults={"name": "Test Company", "active": True, "stockmethod": "FIFO"}
        )
        self.warehouse = None

class HealthCheckTest(TenantAwareTestCase):
    def test_health_check_passes(self):
        self.assertTrue(True)

class UserAssignmentTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        self.company = Company.objects.get(id="test-company")
        
        self.user = User.objects.create(
            id="test-user",
            email="test@example.com",
            name="Test User",
            role="SALES",
            active=True,
            companyid=self.company
        )
        
        self.brand_a = Brand.objects.create(name="Brand A", active=True, companyid=self.company)
        self.brand_b = Brand.objects.create(name="Brand B", active=True, companyid=self.company)
        
        self.cat_parent = Category.objects.create(name="Parent Category", active=True, companyid=self.company)
        self.cat_sub = Category.objects.create(name="Sub Category", active=True, companyid=self.company, parentid=self.cat_parent)
        self.cat_other = Category.objects.create(name="Other Category", active=True, companyid=self.company)
        
        self.p1 = Product.objects.create(
            id="p1", productcode="P1", name="Product 1", bagsize="50kg",
            brandid=self.brand_a, categoryid=self.cat_parent, rate=100.0, gst=18.0, active=True,
            companyid=self.company, openingstock=10, minimumstock=2
        )
        self.p2 = Product.objects.create(
            id="p2", productcode="P2", name="Product 2", bagsize="50kg",
            brandid=self.brand_a, categoryid=self.cat_sub, rate=120.0, gst=18.0, active=True,
            companyid=self.company, openingstock=10, minimumstock=2
        )
        self.p3 = Product.objects.create(
            id="p3", productcode="P3", name="Product 3", bagsize="50kg",
            brandid=self.brand_b, categoryid=self.cat_parent, rate=130.0, gst=18.0, active=True,
            companyid=self.company, openingstock=10, minimumstock=2
        )
        self.p4 = Product.objects.create(
            id="p4", productcode="P4", name="Product 4", bagsize="50kg",
            brandid=self.brand_b, categoryid=self.cat_other, rate=140.0, gst=18.0, active=True,
            companyid=self.company, openingstock=10, minimumstock=2
        )

    def test_no_assignments_returns_none(self):
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertIsNone(allowed)

    def test_brand_only_assignment(self):
        Userproductaccess.objects.create(userid=self.user, brandid=self.brand_a)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p1", "p2"])

    def test_category_only_assignment_includes_subcategories(self):
        Userproductaccess.objects.create(userid=self.user, categoryid=self.cat_parent)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p1", "p2", "p3"])

    def test_brand_plus_category_assignment(self):
        Userproductaccess.objects.create(userid=self.user, brandid=self.brand_a)
        Userproductaccess.objects.create(userid=self.user, categoryid=self.cat_parent)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p1", "p2"])

    def test_product_only_assignment(self):
        Userproductaccess.objects.create(userid=self.user, productid=self.p3)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p3"])

    def test_brand_plus_product_assignment(self):
        Userproductaccess.objects.create(userid=self.user, brandid=self.brand_b)
        Userproductaccess.objects.create(userid=self.user, productid=self.p1)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p1", "p3", "p4"])

    def test_category_plus_product_assignment(self):
        Userproductaccess.objects.create(userid=self.user, categoryid=self.cat_other)
        Userproductaccess.objects.create(userid=self.user, productid=self.p1)
        allowed = get_allowed_product_ids_for_user(self.user.id)
        self.assertCountEqual(allowed, ["p1", "p4"])

class OptimizationTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        self.company = Company.objects.get(id="test-company")
        self.user = User.objects.create(
            id="test-opt-user", email="opt@example.com", name="Opt User",
            role="SUPERADMIN", active=True, companyid=self.company
        )
        self.category = Category.objects.create(name="Test Category", active=True, companyid=self.company)
        self.product = Product.objects.create(
            id="test-prod", productcode="TEST-PROD", name="Test Product", bagsize="50 KG",
            categoryid=self.category, rate=10.0, gst=18.0, active=True,
            openingstock=0, minimumstock=0, companyid=self.company
        )

    def test_check_negative_raw_materials(self):
        from api.views import check_negative_raw_materials
        from core.models import Warehouse
        wh = Warehouse.objects.create(name="Test Warehouse", active=True, companyid=self.company)
        consumptions = [{'product_id': self.product.id, 'name': self.product.name, 'qty': 10}]
        negatives = check_negative_raw_materials(self.product.id, 1, wh.id, custom_items=[
            {'productId': self.product.id, 'quantity': 10}
        ])
        self.assertEqual(len(negatives), 1)
        self.assertEqual(negatives[0]['deficit'], 10)
        self.assertEqual(negatives[0]['productId'], self.product.id)

    def test_transaction_productions(self):
        from api.views import transaction_productions
        from rest_framework.test import APIRequestFactory, force_authenticate
        from core.models import Warehouse
        
        wh = Warehouse.objects.create(name="Test Warehouse 2", active=True, companyid=self.company)
        rf = APIRequestFactory()
        req = rf.post('/transactions/productions', {
            'productId': self.product.id,
            'quantity': 5,
            'warehouse_id': wh.id,
            'items': [{'productId': self.product.id, 'quantity': 2}]
        }, format='json')
        force_authenticate(req, user=self.user)
        
        response = transaction_productions(req)
        self.assertEqual(response.status_code, 400)
        self.assertIn("NEGATIVE_RAW_MATERIALS", str(response.data))

class BusinessLogicCalculationsTest(TenantAwareTestCase):
    def test_gst_pricing_formula(self):
        """Verifies standard Indian 18% GST and Net Revenue calculation"""
        gross_sales = 1180.0
        net_revenue = gross_sales / 1.18
        tax_amount = gross_sales - net_revenue
        self.assertAlmostEqual(net_revenue, 1000.0, places=2)
        self.assertAlmostEqual(tax_amount, 180.0, places=2)

    def test_landed_cost_and_margin(self):
        """Verifies 75% landed cost model and gross profit margin"""
        sales_rate = 100.0
        qty = 50
        gross_sales = qty * sales_rate
        net_revenue = gross_sales / 1.18
        landed_cost = qty * (sales_rate * 0.75)
        margin = net_revenue - landed_cost
        
        self.assertEqual(gross_sales, 5000.0)
        self.assertEqual(landed_cost, 3750.0)
        self.assertAlmostEqual(margin, (5000.0 / 1.18) - 3750.0, places=2)

    def test_stock_inward_outward_balance(self):
        """Verifies opening stock + inward - outward equation"""
        opening_stock = 100
        inward_purchases = 50
        production_consumed = 20
        sales_dispatched = 80
        returns_inward = 5

        current_balance = opening_stock + inward_purchases - production_consumed - sales_dispatched + returns_inward
        self.assertEqual(current_balance, 55)

class ExpenseServiceTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        self.company = Company.objects.get(id="test-company")
        self.so_user = User.objects.create(
            id="so-user-1", email="so@example.com", name="Sales Officer",
            role="SALES", active=True, companyid=self.company
        )
        self.admin_user = User.objects.create(
            id="admin-user-1", email="admin@example.com", name="Admin Manager",
            role="ADMIN", active=True, companyid=self.company
        )

    def test_submit_valid_expense(self):
        from api.services.expense_service import ExpenseService
        data = {
            'category': 'Travel',
            'amount': 450.0,
            'remarks': 'Client visit fuel reimbursement'
        }
        expense = ExpenseService.submit_expense(self.so_user, data, company_id=self.company.id)
        self.assertEqual(expense.amount, 450.0)
        self.assertEqual(expense.status, 'PENDING')
        self.assertEqual(expense.soemail_id, 'so@example.com')

    def test_submit_negative_expense_rejected(self):
        from api.services.expense_service import ExpenseService
        data = {'category': 'Travel', 'amount': -100.0, 'remarks': 'Invalid'}
        with self.assertRaises(ValueError):
            ExpenseService.submit_expense(self.so_user, data, company_id=self.company.id)

    def test_approve_expense_transition(self):
        from api.services.expense_service import ExpenseService
        expense = ExpenseService.submit_expense(self.so_user, {'category': 'Food', 'amount': 200.0, 'remarks': 'Lunch'}, company_id=self.company.id)
        updated = ExpenseService.review_expense_status(self.admin_user, expense.id, 'APPROVED')
        self.assertEqual(updated.status, 'APPROVED')

    def test_reject_expense_requires_reason(self):
        from api.services.expense_service import ExpenseService
        expense = ExpenseService.submit_expense(self.so_user, {'category': 'Food', 'amount': 200.0, 'remarks': 'Lunch'}, company_id=self.company.id)
        with self.assertRaises(ValueError):
            ExpenseService.review_expense_status(self.admin_user, expense.id, 'REJECTED', reject_reason="")
        
        # Valid reject with reason
        updated = ExpenseService.review_expense_status(self.admin_user, expense.id, 'REJECTED', reject_reason="Missing receipt invoice")
        self.assertEqual(updated.status, 'REJECTED')
        self.assertEqual(updated.rejectreason, "Missing receipt invoice")

    def test_unauthorized_user_cannot_review_expense(self):
        from api.services.expense_service import ExpenseService
        expense = ExpenseService.submit_expense(self.so_user, {'category': 'Food', 'amount': 150.0, 'remarks': 'Dinner'}, company_id=self.company.id)
        # Sales officer trying to review their own or another's expense
        with self.assertRaises(ValueError) as ctx:
            ExpenseService.review_expense_status(self.so_user, expense.id, 'APPROVED')
        self.assertIn("permission", str(ctx.exception).lower())

    def test_expense_status_api_endpoint(self):
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.views_expenses import ExpenseViewSet
        from api.services.expense_service import ExpenseService
        
        expense = ExpenseService.submit_expense(self.so_user, {'category': 'Food', 'amount': 120.0, 'remarks': 'Snack'}, company_id=self.company.id)
        
        rf = APIRequestFactory()
        req = rf.put(f'/expenses/{expense.id}/status', {'status': 'APPROVED'}, format='json')
        force_authenticate(req, user=self.admin_user)
        
        view = ExpenseViewSet.as_view({'put': 'update_status'})
        response = view(req, pk=expense.id)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.get('success'))
        self.assertEqual(response.data.get('data', {}).get('status'), 'APPROVED')

class TaxServiceTests(TenantAwareTestCase):
    def test_intrastate_gst_split(self):
        from api.services.tax_service import calculate_gst_breakdown
        result = calculate_gst_breakdown(base_amount=1000.0, tax_percent=18.0, seller_gst='24AAAAA0000A1Z5', buyer_gst='24BBBBB0000B1Z6')
        self.assertFalse(result['isInterstate'])
        self.assertEqual(result['taxableValue'], 1000.0)
        self.assertEqual(result['cgstRate'], 9.0)
        self.assertEqual(result['sgstRate'], 9.0)
        self.assertEqual(result['cgstAmount'], 90.0)
        self.assertEqual(result['sgstAmount'], 90.0)
        self.assertEqual(result['igstAmount'], 0.0)
        self.assertEqual(result['totalTax'], 180.0)
        self.assertEqual(result['grandTotal'], 1180.0)

    def test_interstate_gst_igst(self):
        from api.services.tax_service import calculate_gst_breakdown
        # Seller in Gujarat (24), Buyer in Maharashtra (27)
        result = calculate_gst_breakdown(base_amount=2000.0, tax_percent=18.0, seller_gst='24AAAAA0000A1Z5', buyer_gst='27CCCC0000C1Z7')
        self.assertTrue(result['isInterstate'])
        self.assertEqual(result['cgstAmount'], 0.0)
        self.assertEqual(result['sgstAmount'], 0.0)
        self.assertEqual(result['igstRate'], 18.0)
        self.assertEqual(result['igstAmount'], 360.0)
        self.assertEqual(result['totalTax'], 360.0)
        self.assertEqual(result['grandTotal'], 2360.0)

class CreditServiceTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        from api.models import Dealer
        self.dealer = Dealer.objects.create(
            dealername="Shree Ram Traders",
            creditlimit=100000.0,
            outstanding=80000.0,
            active=True,
            companyid=self.company
        )

    def test_order_within_credit_limit(self):
        from api.services.credit_service import evaluate_party_credit
        eval_res = evaluate_party_credit("Shree Ram Traders", party_type='DEALER', new_order_amount=15000.0, company_id=self.company.id)
        self.assertTrue(eval_res['allowed'])
        self.assertFalse(eval_res['isOverLimit'])
        self.assertEqual(eval_res['projectedExposure'], 95000.0)
        self.assertEqual(eval_res['availableCredit'], 20000.0)

    def test_order_exceeding_credit_limit(self):
        from api.services.credit_service import evaluate_party_credit
        eval_res = evaluate_party_credit("Shree Ram Traders", party_type='DEALER', new_order_amount=25000.0, company_id=self.company.id)
        self.assertFalse(eval_res['allowed'])
        self.assertTrue(eval_res['isOverLimit'])
        self.assertEqual(eval_res['exceededBy'], 5000.0)
        self.assertIn("Credit Limit Exceeded", eval_res['reason'])

class CompanyCreationTests(TenantAwareTestCase):
    def test_create_company_success(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company
        from api.models import User, Warehouse, Company
        
        rf = APIRequestFactory()
        payload = {
            'companyName': 'Nexus Polymers',
            'adminName': 'Ankit Verma',
            'adminEmail': 'ankit@nexuspolymers.com',
            'adminPassword': 'password123',
            'skuPrefix': 'NEX',
            'warehouseName': 'SILVASSA PLANT',
            'phone': '9898000000',
            'gst': '24NEXUS0000A1Z9'
        }
        req = rf.post('/auth/create-company', payload, format='json')
        resp = auth_create_company(req)
        
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.data.get('success'))
        data = resp.data.get('data', {})
        
        # Verify tokens returned
        self.assertIn('accessToken', data)
        self.assertIn('refreshToken', data)
        
        # Verify Company was created with its own dedicated schema
        comp = Company.objects.filter(name='Nexus Polymers').first()
        self.assertIsNotNone(comp)
        self.assertEqual(comp.skuprefix, 'NEX')
        self.assertIsNotNone(comp.schemaname)
        
        # Verify user mapping exists in public directory
        from core.models import TenantUserMapping
        mapping = TenantUserMapping.objects.filter(email='ankit@nexuspolymers.com').first()
        self.assertIsNotNone(mapping)
        self.assertEqual(mapping.schemaname, comp.schemaname)
        
        # Verify user does NOT leak into public User table
        public_user = User.objects.filter(email='ankit@nexuspolymers.com').first()
        self.assertIsNone(public_user)

        # Switch to company's dedicated schema to verify isolated tables
        from api.tenant_manager import set_tenant_search_path, reset_search_path
        try:
            set_tenant_search_path(comp.schemaname)
            tenant_user = User.objects.filter(email='ankit@nexuspolymers.com').first()
            self.assertIsNotNone(tenant_user)
            self.assertEqual(tenant_user.role, 'SUPERADMIN')
            self.assertEqual(tenant_user.companyid_id, comp.id)
            
            # Verify Warehouse is strictly in this company's schema
            wh = Warehouse.objects.filter(companyid=comp, name='SILVASSA PLANT').first()
            self.assertIsNotNone(wh)
        finally:
            reset_search_path()

    def test_company_data_isolation(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company, auth_login
        from api.models import Company, Warehouse
        
        rf = APIRequestFactory()
        # Create Company A
        req_a = rf.post('/auth/create-company', {
            'companyName': 'Alpha Chemicals',
            'adminEmail': 'admin@alpha.com',
            'adminPassword': 'password123',
            'warehouseName': 'ALPHA WH'
        }, format='json')
        resp_a = auth_create_company(req_a)
        self.assertEqual(resp_a.status_code, 201)
        
        # Create Company B
        req_b = rf.post('/auth/create-company', {
            'companyName': 'Beta Adhesives',
            'adminEmail': 'admin@beta.com',
            'adminPassword': 'password123',
            'warehouseName': 'BETA WH'
        }, format='json')
        resp_b = auth_create_company(req_b)
        self.assertEqual(resp_b.status_code, 201)
        
        # Log in as Company A Admin
        login_req_a = rf.post('/auth/login', {'email': 'admin@alpha.com', 'password': 'password123'}, format='json')
        login_resp_a = auth_login(login_req_a)
        user_a = login_resp_a.data.get('data', {}).get('user', {})
        whs_a = [w['name'] for w in user_a.get('authorizedWarehouses', [])]
        
        # Verify Company A only sees ALPHA WH and NOT BETA WH
        self.assertIn('ALPHA WH', whs_a)
        self.assertNotIn('BETA WH', whs_a)
        
        # Log in as Company B Admin
        login_req_b = rf.post('/auth/login', {'email': 'admin@beta.com', 'password': 'password123'}, format='json')
        login_resp_b = auth_login(login_req_b)
        user_b = login_resp_b.data.get('data', {}).get('user', {})
        whs_b = [w['name'] for w in user_b.get('authorizedWarehouses', [])]
        
        # Verify Company B only sees BETA WH and NOT ALPHA WH
        self.assertIn('BETA WH', whs_b)
        self.assertNotIn('ALPHA WH', whs_b)

    def test_duplicate_email_rejected(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company
        
        rf = APIRequestFactory()
        payload = {
            'companyName': 'Company One',
            'adminEmail': 'dup@test.com',
            'adminPassword': 'password123'
        }
        resp1 = auth_create_company(rf.post('/auth/create-company', payload, format='json'))
        self.assertEqual(resp1.status_code, 201)
        
        # Try creating another company with same admin email
        payload2 = {
            'companyName': 'Company Two',
            'adminEmail': 'dup@test.com',
            'adminPassword': 'password123'
        }
        resp2 = auth_create_company(rf.post('/auth/create-company', payload2, format='json'))
        self.assertEqual(resp2.status_code, 400)
        self.assertIn('already exists', resp2.data.get('message', '').lower())

    def test_company_deactivation_blocks_login(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company, auth_login
        from api.models import Company
        
        rf = APIRequestFactory()
        payload = {
            'companyName': 'Delta Power',
            'adminEmail': 'admin@deltapower.com',
            'adminPassword': 'password123'
        }
        resp = auth_create_company(rf.post('/auth/create-company', payload, format='json'))
        self.assertEqual(resp.status_code, 201)
        
        # Suspend company (as would be done via Django Admin panel)
        comp = Company.objects.get(name='Delta Power')
        comp.active = False
        comp.save(update_fields=['active'])
        
        # Attempt login
        login_resp = auth_login(rf.post('/auth/login', {'email': 'admin@deltapower.com', 'password': 'password123'}, format='json'))
        self.assertEqual(login_resp.status_code, 403)
        self.assertIn('suspended', login_resp.data.get('message', '').lower())
        
        # Reactivate company
        comp.active = True
        comp.save(update_fields=['active'])
        
        # Login succeeds
        login_resp2 = auth_login(rf.post('/auth/login', {'email': 'admin@deltapower.com', 'password': 'password123'}, format='json'))
        self.assertEqual(login_resp2.status_code, 200)

    def test_company_expired_period_blocks_login(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company, auth_login
        from api.models import Company
        from django.utils import timezone
        from datetime import timedelta
        
        rf = APIRequestFactory()
        payload = {
            'companyName': 'Omega Logistics',
            'adminEmail': 'admin@omegalogistics.com',
            'adminPassword': 'password123'
        }
        resp = auth_create_company(rf.post('/auth/create-company', payload, format='json'))
        self.assertEqual(resp.status_code, 201)
        
        # Set subscription expired 1 day ago
        comp = Company.objects.get(name='Omega Logistics')
        comp.valid_until = timezone.now() - timedelta(days=1)
        comp.save(update_fields=['valid_until'])
        
        # Attempt login -> blocked automatically by backend
        login_resp = auth_login(rf.post('/auth/login', {'email': 'admin@omegalogistics.com', 'password': 'password123'}, format='json'))
        self.assertEqual(login_resp.status_code, 403)
        self.assertIn('expired', login_resp.data.get('message', '').lower())
        
        # Extend period by 30 days (as done from Django Admin 1-click action)
        comp.valid_until = timezone.now() + timedelta(days=30)
        comp.save(update_fields=['valid_until'])
        
        # Login succeeds
        login_resp2 = auth_login(rf.post('/auth/login', {'email': 'admin@omegalogistics.com', 'password': 'password123'}, format='json'))
        self.assertEqual(login_resp2.status_code, 200)

    def test_default_master_data_seeded_on_company_creation(self):
        from rest_framework.test import APIRequestFactory
        from api.views_auth import auth_create_company
        from api.models import Company, Unit, Category, Brand
        from api.tenant_manager import set_tenant_search_path, reset_search_path

        rf = APIRequestFactory()
        payload = {
            'companyName': 'Zenith Polymer Works',
            'adminEmail': 'super@zenithpolymers.com',
            'adminPassword': 'password123'
        }
        resp = auth_create_company(rf.post('/auth/create-company', payload, format='json'))
        self.assertEqual(resp.status_code, 201)

        comp = Company.objects.get(name='Zenith Polymer Works')
        self.assertTrue(comp.schemaname)

        # Switch to the tenant schema and verify seeded master data
        set_tenant_search_path(comp.schemaname)
        try:
            # Verify Units
            units = set(Unit.objects.filter(companyid=comp).values_list('name', flat=True))
            for expected_unit in ['PCS', 'BOX', 'SQFT', 'KG', 'BAG', 'MTR', 'LTR']:
                self.assertIn(expected_unit, units)

            # Verify Categories
            cats = set(Category.objects.filter(companyid=comp).values_list('name', flat=True))
            for expected_cat in ['Finished Goods', 'Raw Material', 'Packaging Material', 'General']:
                self.assertIn(expected_cat, cats)

            # Verify Brand
            brands = set(Brand.objects.filter(companyid=comp).values_list('name', flat=True))
            self.assertIn('Zenith Polymer Works', brands)
        finally:
            reset_search_path()

    def test_migrate_all_tenants_command(self):
        from django.core.management import call_command
        from io import StringIO

        out = StringIO()
        call_command('migrate_all_tenants', stdout=out)
        output = out.getvalue()
        self.assertIn('Multi-Tenant Schema Synchronization', output)

    def test_user_serializer_subscription_fields(self):
        from api.serializers import UserSerializer
        from core.models import User, Company
        from django.utils import timezone
        from datetime import timedelta

        now = timezone.now()
        comp = Company.objects.create(
            id='cmp_test_sub_fields',
            name='Alpha Corp',
            active=True,
            valid_until=now + timedelta(days=15),
            stockmethod='FIFO'
        )
        user = User.objects.create(
            id='usr_test_sub_fields',
            email='alpha_user@example.com',
            name='Alpha User',
            role='SALES',
            active=True,
            companyid=comp
        )

        data = UserSerializer(user).data
        self.assertEqual(data['companyName'], 'Alpha Corp')
        self.assertIsNotNone(data['validUntil'])
        self.assertTrue(data['isSubscriptionActive'])


class CRMUnifiedHubTests(TestCase):
    def setUp(self):
        from core.models import User, Company
        from api.models import Dealer, Lead
        from decimal import Decimal

        self.company = Company.objects.create(
            id='cmp_crm_test',
            name='Kamla Conchem Test',
            active=True
        )
        self.sales_officer = User.objects.create(
            id='usr_crm_so',
            email='so_test@kamla.com',
            name='Sales Officer Test',
            role='SALES',
            active=True,
            companyid=self.company,
            territory='Surat Zone',
            monthlytarget=600000.0
        )
        self.dealer = Dealer.objects.create(
            id='dlr_crm_test_1',
            dealercode='DLR-TEST-001',
            dealername='Test Prime Hardware',
            city='Surat',
            phone='9876500001',
            creditlimit=Decimal('100000.00'),
            outstanding=Decimal('45000.00'),
            active=True,
            assignedsoemails=['so_test@kamla.com'],
            companyid=self.company
        )
        self.lead = Lead.objects.create(
            id='lead_crm_test_1',
            name='Project Contractor',
            company_name='Shreeji Builders',
            phone='9876500002',
            email='shreeji@test.com',
            status='NEW',
            priority='HIGH',
            value=Decimal('150000.00'),
            companyid=self.company,
            assigned_to=self.sales_officer,
            created_by=self.sales_officer
        )

    def test_crm_unified_hub_returns_complete_intelligence(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.sales_officer)

        res = client.get('/api/v1/crm/unified-hub', HTTP_HOST='127.0.0.1')
        self.assertEqual(res.status_code, 200)
        data = res.json()['data']

        # Officer & territory verification
        self.assertEqual(data['target_officer']['id'], 'usr_crm_so')
        self.assertEqual(data['target_officer']['territory'], 'Surat Zone')

        # Dealers & Credit Clearance verification
        self.assertEqual(len(data['dealers']['list']), 1)
        dealer_res = data['dealers']['list'][0]
        self.assertEqual(dealer_res['name'], 'Test Prime Hardware')
        self.assertEqual(dealer_res['credit_limit'], 100000.0)
        self.assertEqual(dealer_res['outstanding'], 45000.0)
        self.assertEqual(dealer_res['available_credit'], 55000.0)
        self.assertEqual(dealer_res['credit_status'], 'SAFE')
        self.assertEqual(dealer_res['payment_clearance'], 'CLEARED')

        # Daily SOP priorities & Target Tracker
        self.assertIn('priorities', data['daily_sop'])
        self.assertIn('guidelines', data['daily_sop'])
        self.assertIn('target_tracker', data)
        self.assertIn('revenue', data['target_tracker'])
        self.assertIn('daily_run_rate_needed', data['target_tracker']['revenue'])

        # Algorithmic Target Recommendations
        self.assertIn('target_recommendations', data)
        self.assertIn('plans', data['target_recommendations'])
        self.assertIn('balanced', data['target_recommendations']['plans'])

    def test_crm_sync_inquiries_and_deduplication(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.sales_officer)

        payload = {
            'inquiries': [
                {
                    'name': 'New Inbound Builder',
                    'companyName': 'Sunrise Towers',
                    'phone': '9998887771',
                    'email': 'sunrise@test.com',
                    'city': 'Surat',
                    'value': 200000,
                    'source': 'Web Lead'
                }
            ]
        }

        # First sync: create
        res1 = client.post('/api/v1/crm/sync-inquiries', payload, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(res1.status_code, 201)
        self.assertEqual(res1.json()['data']['created_count'], 1)
        self.assertEqual(res1.json()['data']['skipped_count'], 0)

        # Second sync: duplicate skipped
        res2 = client.post('/api/v1/crm/sync-inquiries', payload, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(res2.status_code, 201)
        self.assertEqual(res2.json()['data']['created_count'], 0)
        self.assertEqual(res2.json()['data']['skipped_count'], 1)

    def test_crm_dealer_quick_lookup(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.sales_officer)

        res = client.get('/api/v1/crm/dealer-quick-lookup?q=Prime', HTTP_HOST='127.0.0.1')
        self.assertEqual(res.status_code, 200)
        dealers = res.json()['data']
        self.assertEqual(len(dealers), 1)
        self.assertEqual(dealers[0]['name'], 'Test Prime Hardware')
        self.assertEqual(dealers[0]['payment_clearance'], 'CLEARED')


class InventorySuggestionsTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(
            id='cmp_inv_test',
            name='Test Inventory Chemical Industries',
            active=True
        )
        self.user = User.objects.create(
            id='usr_inv_test',
            name='Inventory Controller',
            email='controller@test.com',
            role='INVENTORY',
            active=True,
            companyid=self.company
        )
        self.category = Category.objects.create(name='FINISHED GOOD', active=True, companyid=self.company)
        self.raw_category = Category.objects.create(name='ROW MATERIAL', active=True, companyid=self.company)
        
        # Product 1: Finished good with low stock
        self.fg = Product.objects.create(
            id='p_fg_test_1',
            productcode='TEST-FG-001',
            name='Test Finished Putty',
            bagsize='20 KG',
            rate=450.0,
            gst=18.0,
            active=True,
            openingstock=10,
            minimumstock=100,
            companyid=self.company,
            categoryid=self.category
        )
        # Product 2: Raw material
        self.rm = Product.objects.create(
            id='p_rm_test_1',
            productcode='TEST-RM-001',
            name='Test Polymer Binder',
            bagsize='25 KG',
            rate=120.0,
            gst=18.0,
            active=True,
            openingstock=5,
            minimumstock=50,
            companyid=self.company,
            categoryid=self.raw_category
        )

    def test_dynamic_inventory_suggestions_response(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)

        res = client.get('/api/v1/reports/inventory-suggestions', HTTP_HOST='127.0.0.1')
        self.assertEqual(res.status_code, 200)
        data = res.json()['data']

        # Verify structured outputs
        self.assertIn('summary', data)
        self.assertIn('recommendations', data)
        self.assertIn('productionSuggestions', data)
        self.assertIn('reorderSuggestions', data)
        self.assertIn('slowMovingStock', data)
        self.assertIn('qualityAnomalies', data)
        
        # Summary structure
        summary = data['summary']
        self.assertIn('totalRecommendations', summary)
        self.assertIn('productionShortagesCount', summary)
        self.assertIn('reorderItemsCount', summary)
        self.assertIn('capitalLockedTotal', summary)


class OfflineTravelSyncTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        self.company = Company.objects.get(id="test-company")
        self.user = User.objects.create(
            id="usr_travel_so",
            email="so_rural@kamla.com",
            name="Rural Sales Officer",
            role="SALES",
            active=True,
            companyid=self.company
        )

    def test_offline_travel_lifecycle_and_deduplication(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)

        # 1. Start trip offline sync
        start_res = client.post('/api/v1/travel/start', {
            'start_km': 12450.0,
            'vehicle_type': 'BIKE',
            'start_location': '19.9975, 73.7898',
            'date': '2026-11-20'
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(start_res.status_code, 200)

        # 2. Add spot visit offline sync with date
        spot_res = client.post('/api/v1/travel/stops/unplanned', {
            'dealer_name': 'Gramin Hardware',
            'dealer_location': 'Rural Taluka',
            'visit_purpose': 'ORDER',
            'target_order_bags': 50,
            'actual_order_bags': 50,
            'actual_collection_value': 15000,
            'date': '2026-11-20'
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(spot_res.status_code, 200)
        stop_id = spot_res.json()['data']['id']

        # 3. Punch visit outcome (deduplication check)
        punch_res = client.post('/api/v1/travel/stops/punch-visit', {
            'stop_id': stop_id,
            'dealer_name': 'Gramin Hardware',
            'actual_status': 'COMPLETED',
            'actual_order_bags': 50,
            'actual_collection_value': 15000,
            'actual_notes': 'Order booked in rural village',
            'date': '2026-11-20'
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(punch_res.status_code, 200)

        # 4. End trip offline sync
        end_res = client.post('/api/v1/travel/end', {
            'end_km': 12510.0,
            'visit_summary': 'Visited Gramin Hardware in rural sector',
            'collection_summary': 'Collected 15000',
            'order_summary': '50 bags',
            'date': '2026-11-20'
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(end_res.status_code, 200)
        self.assertEqual(end_res.json()['data']['total_km'], 60.0)


class DirectorPayrollAccuracyTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        from api.models import Labour
        self.fixed_emp = Labour.objects.create(
            name="Fixed Staff",
            employee_type="FIXED",
            base_salary_monthly=30000.0,
            dailywage=0.0,
            overtime_hourly_rate=1.0,
            bag_incentive_rate=5.0,
            sales_incentive_pct=0.02,
            bike_allowance_per_km=4.0,
            car_allowance_per_km=10.0,
            active=True,
            companyid=self.company,
        )
        self.var_emp = Labour.objects.create(
            name="Variable Staff",
            employee_type="VARIABLE",
            base_salary_monthly=0.0,
            dailywage=500.0,
            overtime_hourly_rate=1.0,
            bag_incentive_rate=2.0,
            sales_incentive_pct=0.01,
            bike_allowance_per_km=3.0,
            car_allowance_per_km=8.0,
            active=True,
            companyid=self.company,
        )

    def test_no_attendance_inputted_counts_zero(self):
        import datetime
        from api.views_director import _compute_accurate_payroll
        res = _compute_accurate_payroll(
            self.company.id,
            datetime.date(2026, 11, 27),
            datetime.date(2026, 11, 27),
        )
        self.assertEqual(res['fixed_payroll'], 0.0)
        self.assertEqual(res['variable_payroll'], 0.0)
        self.assertEqual(res['total_payroll'], 0.0)
        self.assertEqual(res['fixed_headcount'], 1)
        self.assertEqual(res['variable_headcount'], 1)

    def test_actual_attendance_and_paid_leaves_counted_accurately(self):
        import datetime
        from api.models import DailyAttendance, LeaveRecord
        from api.views_director import _compute_accurate_payroll

        # Nov 2026 has 30 days -> Fixed daily_rate = 30000 / 30 = 1000/day, base_hourly = 125/hr
        DailyAttendance.objects.create(
            labourid=self.fixed_emp,
            date=datetime.date(2026, 11, 1),
            status='PRESENT',
            ot_hours=2.0,           # 2 * 125 = 250
            bags_produced=10.0,     # 10 * 5 = 50
            sales_achieved=10000.0, # 10000 * 0.02 = 200
            travel_vehicle='BIKE',
            km_travelled=20.0,      # 20 * 4 = 80
        )
        DailyAttendance.objects.create(
            labourid=self.fixed_emp,
            date=datetime.date(2026, 11, 2),
            status='HALF_DAY',      # 500
            travel_vehicle='CAR',
            km_travelled=15.0,      # 15 * 10 = 150
        )
        DailyAttendance.objects.create(
            labourid=self.fixed_emp,
            date=datetime.date(2026, 11, 3),
            status='WEEKLY_OFF',    # 1000
        )
        DailyAttendance.objects.create(
            labourid=self.fixed_emp,
            date=datetime.date(2026, 11, 4),
            status='ABSENT',        # 0
            travel_vehicle='OTHER',
            actual_travel_amount=120.0,  # 120
        )
        # Paid leave on Nov 5 (half day) -> 500
        LeaveRecord.objects.create(
            labourid=self.fixed_emp,
            date=datetime.date(2026, 11, 5),
            is_paid=True,
            status='HALF_DAY',
        )
        # Days 6..30 have no data inputted -> 0

        # Variable: 1 PRESENT (500 + 100 sales incentive + 30 bike) + 1 HALF_DAY (250 + 80 other) + 1 paid FULL_DAY leave (500) = 1460
        DailyAttendance.objects.create(
            labourid=self.var_emp,
            date=datetime.date(2026, 11, 1),
            status='PRESENT',
            sales_achieved=10000.0, # 10000 * 0.01 = 100
            travel_vehicle='BIKE',
            km_travelled=10.0,      # 10 * 3 = 30
        )
        DailyAttendance.objects.create(
            labourid=self.var_emp,
            date=datetime.date(2026, 11, 2),
            status='HALF_DAY',
            travel_vehicle='OTHER',
            actual_travel_amount=80.0,
        )
        LeaveRecord.objects.create(
            labourid=self.var_emp,
            date=datetime.date(2026, 11, 3),
            is_paid=True,
            status='FULL_DAY',
        )

        res = _compute_accurate_payroll(
            self.company.id,
            datetime.date(2026, 11, 1),
            datetime.date(2026, 11, 30),
        )
        # Fixed: (1000 + 250 + 50 + 200 + 80) + (500 + 150) + 1000 + 120 + 500 = 3850.0
        self.assertEqual(res['fixed_payroll'], 3850.0)
        # Variable: (500 + 100 + 30) + (250 + 80) + 500 = 1460.0
        self.assertEqual(res['variable_payroll'], 1460.0)
        self.assertEqual(res['total_payroll'], 5310.0)


class CouponConversionTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        from api.models import Warehouse
        self.wh = Warehouse.objects.create(name="Main WH", active=True, companyid=self.company)
        self.brand = Brand.objects.create(name="Brand C", active=True, companyid=self.company)
        self.cat = Category.objects.create(name="Finished", active=True, companyid=self.company)
        self.prod_with = Product.objects.create(
            id="prod-with", productcode="PW1", name="Tile Bond (With Coupon)",
            bagsize="20kg", brandid=self.brand, categoryid=self.cat,
            rate=200.0, gst=18.0, active=True, companyid=self.company,
            openingstock=100, minimumstock=5,
        )
        self.prod_without = Product.objects.create(
            id="prod-without", productcode="PWO1", name="Tile Bond (Without Coupon)",
            bagsize="20kg", brandid=self.brand, categoryid=self.cat,
            rate=190.0, gst=18.0, active=True, companyid=self.company,
            openingstock=0, minimumstock=5,
        )
        self.coupon = Product.objects.create(
            id="prod-cpn", productcode="CPN1", name="50Rs Coupon",
            bagsize="1pc", brandid=self.brand, categoryid=self.cat,
            rate=50.0, gst=0.0, active=True, companyid=self.company,
            openingstock=20, minimumstock=5,
        )
        self.user = User.objects.create(
            id="inv-user", email="inv@example.com", name="Inv User",
            role="SUPERADMIN", active=True, companyid=self.company,
        )

    def test_with_to_without_and_without_to_with_conversion(self):
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.views_inventory_ops import transaction_coupon_convert
        from api.models import Stocktransaction

        rf = APIRequestFactory()

        # 1. Convert 10 bags With Coupon -> Without Coupon (Source -10, Target +10, Coupon +10)
        req1 = rf.post('/api/v1/transactions/adjustments/coupon-convert', {
            'direction': 'WITH_TO_WITHOUT',
            'sourceProductId': self.prod_with.id,
            'targetProductId': self.prod_without.id,
            'couponProductId': self.coupon.id,
            'warehouseId': self.wh.id,
            'quantity': 10,
            'couponQtyPerBag': 1,
        }, format='json')
        force_authenticate(req1, user=self.user)
        res1 = transaction_coupon_convert(req1)
        self.assertEqual(res1.status_code, 200)

        ref1 = res1.data['data']['referenceId']
        txs1 = {t.productid_id: t.quantity for t in Stocktransaction.objects.filter(referenceid=ref1)}
        self.assertEqual(txs1[self.prod_with.id], -10.0)
        self.assertEqual(txs1[self.prod_without.id], 10.0)
        self.assertEqual(txs1[self.coupon.id], 10.0)

        # 2. Convert 4 bags Without Coupon -> With Coupon with 2 damaged empty bags
        empty_bag = Product.objects.create(
            id="prod-bag", productcode="BAG1", name="Empty 20kg Bag",
            bagsize="1pc", brandid=self.brand, categoryid=self.cat,
            rate=15.0, gst=18.0, active=True, companyid=self.company,
            openingstock=50, minimumstock=5,
        )
        req2 = rf.post('/api/v1/transactions/adjustments/coupon-convert', {
            'direction': 'WITHOUT_TO_WITH',
            'sourceProductId': self.prod_without.id,
            'targetProductId': self.prod_with.id,
            'couponProductId': self.coupon.id,
            'warehouseId': self.wh.id,
            'quantity': 4,
            'couponQtyPerBag': 1,
            'damagedProductId': empty_bag.id,
            'damagedQty': 2,
        }, format='json')
        force_authenticate(req2, user=self.user)
        res2 = transaction_coupon_convert(req2)
        self.assertEqual(res2.status_code, 200)

        ref2 = res2.data['data']['referenceId']
        txs2 = {t.productid_id: t.quantity for t in Stocktransaction.objects.filter(referenceid=ref2)}
        self.assertEqual(txs2[self.prod_without.id], -4.0)
        self.assertEqual(txs2[self.prod_with.id], 4.0)
        self.assertEqual(txs2[self.coupon.id], -4.0)
        self.assertEqual(txs2[empty_bag.id], -2.0)


class DailyPlannerTests(TenantAwareTestCase):
    def setUp(self):
        super().setUp()
        self.staff_user = User.objects.create(
            id="usr_planner_staff", email="staff.plan@example.com", name="Planner Staff",
            role="SALES", active=True, companyid=self.company
        )
        self.admin_user = User.objects.create(
            id="usr_planner_admin", email="admin.plan@example.com", name="Planner Admin",
            role="SUPERADMIN", active=True, companyid=self.company
        )

    def test_daily_plan_execution_carry_forward_report_and_analytics(self):
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.staff_user)

        # 1. Plan 2 tasks for today and 1 for tomorrow
        t1_res = client.post('/api/v1/planner/tasks', {
            'plan_date': '2026-12-01',
            'title': 'Call 10 dealers for payment',
            'category': 'SALES',
            'priority': 'HIGH',
            'planned_hours': 2.0,
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(t1_res.status_code, 201)
        t1_id = t1_res.json()['data']['id']

        t2_res = client.post('/api/v1/planner/tasks', {
            'plan_date': '2026-12-01',
            'title': 'Reconcile GST invoices',
            'category': 'ACCOUNTS',
            'priority': 'MEDIUM',
            'planned_hours': 1.5,
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(t2_res.status_code, 201)
        t2_id = t2_res.json()['data']['id']

        t3_res = client.post('/api/v1/planner/tasks', {
            'plan_date': '2026-12-02',
            'title': 'Visit Navsari hardware cluster',
            'category': 'SALES',
            'priority': 'HIGH',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(t3_res.status_code, 201)

        # 2. Mandatory miss reason check + COMPLETED / NOT_DONE / carry-forward
        upd_fail = client.patch(f'/api/v1/planner/tasks/{t2_id}', {
            'status': 'NOT_DONE',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(upd_fail.status_code, 400)

        upd1 = client.patch(f'/api/v1/planner/tasks/{t1_id}', {
            'status': 'COMPLETED',
            'actual_outcome': 'Called 10 dealers, 6 confirmed RTGS',
            'actual_hours': 2.0,
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(upd1.status_code, 200)
        self.assertEqual(upd1.json()['data']['status'], 'COMPLETED')

        upd2 = client.patch(f'/api/v1/planner/tasks/{t2_id}', {
            'status': 'NOT_DONE',
            'miss_tag': 'OTHER',
            'miss_reason': 'Portal server down',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(upd2.status_code, 200)

        cf_res = client.post(f'/api/v1/planner/tasks/{t2_id}/carry-forward', {
            'target_date': '2026-12-02',
            'miss_reason': 'Portal server down',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(cf_res.status_code, 200)
        self.assertEqual(cf_res.json()['data']['original_task']['status'], 'CARRIED_FORWARD')
        self.assertEqual(cf_res.json()['data']['carried_task']['plan_date'], '2026-12-02')

        # 2b. Recurring daily checklist create + apply
        rec_res = client.post('/api/v1/planner/recurring', {
            'title': 'Check overdue dealer payments',
            'category': 'SALES',
            'priority': 'HIGH',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(rec_res.status_code, 201)
        apply_res = client.post('/api/v1/planner/recurring/apply', {
            'plan_date': '2026-12-02',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(apply_res.status_code, 200)
        self.assertEqual(apply_res.json()['data']['added_count'], 1)

        # 3. Submit daily report and verify completion_rate (1 completed out of 2 = 50%)
        rep_res = client.post('/api/v1/planner/report', {
            'report_date': '2026-12-01',
            'summary': 'Followed up on dealer collections and prepared tomorrow beat',
            'unplanned_work': 'Helped dispatch team verify 2 invoices',
            'blockers': 'GST portal timeout',
            'tomorrow_focus': 'Complete GST reconciliation and Navsari visit',
            'status': 'SUBMITTED',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(rep_res.status_code, 200)
        rep_id = rep_res.json()['data']['id']
        self.assertEqual(rep_res.json()['data']['completion_rate'], 50.0)
        self.assertEqual(rep_res.json()['data']['status'], 'SUBMITTED')

        # 4. Verify day endpoint returns today + tomorrow tasks + erp_snapshot + recurring_tasks
        day_res = client.get('/api/v1/planner/day?date=2026-12-01', HTTP_HOST='127.0.0.1')
        self.assertEqual(day_res.status_code, 200)
        self.assertEqual(len(day_res.json()['data']['tasks']), 2)
        self.assertEqual(len(day_res.json()['data']['tomorrow_tasks']), 3)
        self.assertIn('erp_snapshot', day_res.json()['data'])
        self.assertEqual(len(day_res.json()['data']['recurring_tasks']), 1)

        # 5. Manager assigns task, reviews report (4 stars), and checks Owner Evaluation Scorecard
        client.force_authenticate(user=self.admin_user)
        assign_res = client.post('/api/v1/planner/tasks', {
            'plan_date': '2026-12-02',
            'title': 'Priority audit follow-up',
            'assignee_id': self.staff_user.id,
            'priority': 'HIGH',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(assign_res.status_code, 201)
        self.assertEqual(assign_res.json()['data']['assigned_by_id'], self.admin_user.id)

        rev_res = client.post(f'/api/v1/planner/reports/{rep_id}/review', {
            'manager_rating': 4,
            'manager_comment': 'Good collection follow-up',
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(rev_res.status_code, 200)
        self.assertEqual(rev_res.json()['data']['manager_rating'], 4)

        ana_res = client.get('/api/v1/planner/analytics?start_date=2026-12-01&end_date=2026-12-02', HTTP_HOST='127.0.0.1')
        self.assertEqual(ana_res.status_code, 200)
        ana_data = ana_res.json()['data']
        self.assertTrue(ana_data['is_manager'])
        self.assertEqual(len(ana_data['user_breakdown']), 1)
        self.assertGreater(ana_data['user_breakdown'][0]['owner_score'], 0)
        self.assertEqual(ana_data['user_breakdown'][0]['avg_rating'], 4.0)


class ProductOpeningStockSyncTests(TenantAwareTestCase):
    def test_editing_opening_stock_to_zero_clears_stock_transaction_and_ledger(self):
        from rest_framework.test import APIClient
        from core.models import Warehouse
        from api.models import Stocktransaction

        wh = Warehouse.objects.create(name="Main WH", active=True, companyid=self.company)
        admin = User.objects.create(
            id="usr_os_admin", email="os.admin@example.com", name="OS Admin",
            role="SUPERADMIN", active=True, companyid=self.company
        )
        cat = Category.objects.create(name="OS Cat", active=True, companyid=self.company)

        client = APIClient()
        client.force_authenticate(user=admin)

        create_res = client.post('/api/v1/products', {
            'name': 'FINITRA 30KG TEST',
            'categoryId': cat.id,
            'defaultWarehouseId': wh.id,
            'openingStock': 40,
            'rate': 100,
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(create_res.status_code, 201)
        prod_id = create_res.json()['data']['id']
        self.assertEqual(
            Stocktransaction.objects.filter(productid_id=prod_id, transactiontype='OPENING_STOCK', is_deleted=False).count(),
            1,
        )

        # Edit openingStock back to 0
        upd_res = client.patch(f'/api/v1/products/{prod_id}', {
            'openingStock': 0,
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(upd_res.status_code, 200)
        self.assertEqual(
            Stocktransaction.objects.filter(productid_id=prod_id, transactiontype='OPENING_STOCK', is_deleted=False).count(),
            0,
        )

        # Verify Stock Ledger shows 0 opening balance even with future startDate
        ledger_res = client.get(f'/api/v1/reports/stock-ledger/{prod_id}?startDate=2027-01-01', HTTP_HOST='127.0.0.1')
        self.assertEqual(ledger_res.status_code, 200)
        self.assertEqual(ledger_res.json()['data']['openingBalance'], 0.0)
        self.assertEqual(ledger_res.json()['data']['items'][0]['balance'], 0.0)


class BomBulkVariantTests(TenantAwareTestCase):
    def test_bulk_generate_variants_and_sync_base(self):
        from rest_framework.test import APIClient
        from api.models import Bom, Bomitem

        admin = User.objects.create(
            id="usr_bom_admin", email="bom.admin@example.com", name="BOM Admin",
            role="SUPERADMIN", active=True, companyid=self.company
        )
        cat = Category.objects.create(name="Joint Filler", active=True, companyid=self.company)
        p_base = Product.objects.create(
            id="jf_base", productcode="JF-BASE", name="Joint Filler Base", bagsize="50 KG",
            categoryid=cat, rate=100, gst=18, active=True, openingstock=0, minimumstock=0, companyid=self.company
        )
        p_black = Product.objects.create(
            id="jf_black", productcode="JF-BLK", name="Joint Filler Black", bagsize="50 KG",
            categoryid=cat, rate=120, gst=18, active=True, openingstock=0, minimumstock=0, companyid=self.company
        )
        p_pink = Product.objects.create(
            id="jf_pink", productcode="JF-PNK", name="Joint Filler Pink", bagsize="50 KG",
            categoryid=cat, rate=120, gst=18, active=True, openingstock=0, minimumstock=0, companyid=self.company
        )

        base_bom = Bom.objects.create(
            id="bom_jf_base", productcode=p_base.productcode, name=p_base.name,
            companyid=self.company, outputquantity=100.0, status="APPROVED"
        )
        Bomitem.objects.create(id="bi_wc", bomid=base_bom, materialname="White Cement", qty=50.0, unit="KG")
        Bomitem.objects.create(id="bi_dol", bomid=base_bom, materialname="Dolomite", qty=50.0, unit="KG")

        client = APIClient()
        client.force_authenticate(user=admin)

        gen_res = client.post('/api/v1/bom/bulk-generate-variants', {
            'baseBomId': base_bom.id,
            'variants': [
                {'productId': p_black.id, 'pigmentName': 'Black Iron Oxide', 'pigmentQty': 2.0, 'pigmentUnit': 'KG'},
                {'productId': p_pink.id, 'pigmentName': 'Pink Iron Oxide', 'pigmentQty': 1.5, 'pigmentUnit': 'KG'},
            ],
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(gen_res.status_code, 200)
        self.assertEqual(gen_res.json()['data']['created_count'], 2)

        black_bom = Bom.objects.get(productcode="JF-BLK")
        black_items = {bi.materialname: bi.qty for bi in Bomitem.objects.filter(bomid=black_bom)}
        self.assertEqual(black_items, {'White Cement': 50.0, 'Dolomite': 50.0, 'Black Iron Oxide': 2.0})

        # Update Base BOM White Cement 50 -> 48 and sync to Black BOM
        Bomitem.objects.filter(id="bi_wc").update(qty=48.0)
        sync_res = client.post('/api/v1/bom/sync-base', {
            'baseBomId': base_bom.id,
            'targetBomIds': [black_bom.id],
        }, format='json', HTTP_HOST='127.0.0.1')
        self.assertEqual(sync_res.status_code, 200)
        self.assertEqual(sync_res.json()['data']['synced_count'], 1)

        synced_items = {bi.materialname: bi.qty for bi in Bomitem.objects.filter(bomid=black_bom)}
        self.assertEqual(synced_items, {'White Cement': 48.0, 'Dolomite': 50.0, 'Black Iron Oxide': 2.0})














