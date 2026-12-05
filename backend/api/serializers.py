from rest_framework import serializers
from core.models import Company, User, Warehouse, Broadcast
from api.models import (
    Product, Category, Brand, Unit, Region, Market,
    Dealer, Distributor, Order, Orderitem, Visit, Expense, Bom, Bomitem, Supplier, Labour,
    Purchase, Purchaseitem, Purchaseorder, Purchaseorderitem,
    Lead, LeadFollowUp, LeadStageHistory,
    Dispatchlog, Dispatchlogitem, Returnlog, Returnlogitem, PaymentReceipt,
    Estimate, EstimateItem
)

class CompanySerializer(serializers.ModelSerializer):
    skuPrefix = serializers.CharField(source='skuprefix', required=False, allow_null=True)
    schemaName = serializers.CharField(source='schemaname', required=False, allow_null=True)
    activatedAt = serializers.DateTimeField(source='activated_at', required=False, allow_null=True)
    validUntil = serializers.DateTimeField(source='valid_until', required=False, allow_null=True)
    isExpired = serializers.BooleanField(source='is_expired', read_only=True)
    isSubscriptionActive = serializers.BooleanField(source='is_subscription_active', read_only=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    stockMethod = serializers.CharField(source='stockmethod', default='FIFO')

    class Meta:
        model = Company
        fields = [
            'id', 'name', 'skuPrefix', 'schemaName', 'active',
            'activatedAt', 'validUntil', 'isExpired', 'isSubscriptionActive',
            'createdAt', 'updatedAt', 'stockMethod'
        ]


class UserSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    companyName = serializers.SerializerMethodField(read_only=True)
    validUntil = serializers.SerializerMethodField(read_only=True)
    isSubscriptionActive = serializers.SerializerMethodField(read_only=True)
    skuPrefix = serializers.SerializerMethodField(read_only=True)
    stockMethod = serializers.SerializerMethodField(read_only=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    monthlyTarget = serializers.FloatField(source='monthlytarget', required=False, allow_null=True)
    employeePhoto = serializers.SerializerMethodField(read_only=True)

    def get_employeePhoto(self, obj):
        try:
            from api.models import Labour
            emp = None
            if hasattr(obj, 'employee_profile') and obj.employee_profile:
                emp = obj.employee_profile
            if not emp:
                emp = Labour.objects.filter(user_id=obj.id).first()
            if not emp and obj.email:
                emp = Labour.objects.filter(contactinfo__icontains=obj.email).first()
            if not emp and obj.name:
                emp = Labour.objects.filter(name__iexact=obj.name).first()
            if emp and emp.employee_photo:
                val = str(emp.employee_photo)
                if val.startswith('http://') or val.startswith('https://'):
                    return val
                if hasattr(emp.employee_photo, 'url'):
                    url = emp.employee_photo.url
                    if url.startswith('http://') or url.startswith('https://'):
                        return url
                    req = self.context.get('request')
                    return req.build_absolute_uri(url) if req else url
        except Exception:
            pass
        return None

    def get_companyName(self, obj):
        try:
            return obj.companyid.name if obj.companyid else None
        except Exception:
            return None

    def get_validUntil(self, obj):
        try:
            return obj.companyid.valid_until.isoformat() if (obj.companyid and obj.companyid.valid_until) else None
        except Exception:
            return None

    def get_isSubscriptionActive(self, obj):
        try:
            return obj.companyid.is_subscription_active if obj.companyid else True
        except Exception:
            return True

    def get_skuPrefix(self, obj):
        try:
            return obj.companyid.skuprefix if obj.companyid else None
        except Exception:
            return None

    def get_stockMethod(self, obj):
        try:
            return obj.companyid.stockmethod if obj.companyid else 'FIFO'
        except Exception:
            return 'FIFO'

    class Meta:
        model = User
        fields = [
            'id', 'email', 'name', 'role', 'active', 'monthlyTarget', 
            'companyId', 'companyName', 'validUntil', 'isSubscriptionActive',
            'skuPrefix', 'stockMethod', 'employeePhoto',
            'createdAt', 'updatedAt', 'territory'
        ]



def _auto_assign_int_id(model_cls, validated_data, context=None):
    pk_field = model_cls._meta.pk
    from django.db import models
    if ('id' not in validated_data or not validated_data.get('id')) and not isinstance(pk_field, (models.AutoField, models.BigAutoField, models.SmallAutoField)):
        next_id = (model_cls.objects.order_by('-id').values_list('id', flat=True).first() or 0) + 1
        validated_data['id'] = next_id
    if hasattr(model_cls, 'companyid') and ('companyid_id' not in validated_data or not validated_data.get('companyid_id')):
        req_comp = None
        if context and 'request' in context:
            req = context['request']
            req_comp = req.headers.get('X-Company-ID') or req.headers.get('X-Company-Id')
            if not req_comp and hasattr(req, 'user') and req.user.is_authenticated:
                req_comp = getattr(req.user, 'companyid_id', None) or getattr(req.user, 'companyId', None)
        if req_comp:
            validated_data['companyid_id'] = str(req_comp)
        else:
            from core.models import Company
            first_comp = Company.objects.first()
            validated_data['companyid_id'] = first_comp.id if first_comp else 'cmo75yliq0000wesurjpett1n'
    return validated_data


class CategorySerializer(serializers.ModelSerializer):
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    parentId = serializers.IntegerField(source='parentid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Category
        fields = ['id', 'name', 'active', 'companyId', 'parentId']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class BrandSerializer(serializers.ModelSerializer):
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Brand
        fields = ['id', 'name', 'active', 'companyId']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class UnitSerializer(serializers.ModelSerializer):
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Unit
        fields = ['id', 'name', 'active', 'companyId']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class WarehouseSerializer(serializers.ModelSerializer):
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    gstNumber = serializers.CharField(source='gstnumber', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Warehouse
        fields = ['id', 'name', 'active', 'companyId', 'gstNumber', 'location']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class RegionSerializer(serializers.ModelSerializer):
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Region
        fields = ['id', 'name', 'active', 'companyId']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class MarketSerializer(serializers.ModelSerializer):
    regionId = serializers.IntegerField(source='regionid_id')
    active = serializers.BooleanField(default=True, required=False)

    class Meta:
        model = Market
        fields = ['id', 'name', 'active', 'regionId']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class SupplierSerializer(serializers.ModelSerializer):
    contactPerson = serializers.CharField(source='contactperson', required=False, allow_null=True, allow_blank=True)
    contactInfo = serializers.CharField(source='contactinfo', required=False, allow_null=True, allow_blank=True)
    
    # Support snake_case form keys from frontend forms
    contact_person = serializers.CharField(source='contactperson', required=False, allow_null=True, allow_blank=True)
    contact_info = serializers.CharField(source='contactinfo', required=False, allow_null=True, allow_blank=True)
    
    gstNumber = serializers.CharField(source='gstnumber', required=False, allow_null=True, allow_blank=True)
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    warehouseId = serializers.CharField(source='warehouseid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)

    class Meta:
        model = Supplier
        fields = [
            'id', 'name', 'contactPerson', 'contactInfo', 'contact_person', 'contact_info',
            'email', 'gstNumber', 'address', 'active', 'companyId', 'warehouseId', 'createdAt', 'updatedAt'
        ]

    def to_internal_value(self, data):
        data = data.copy()
        if data.get('warehouseId') == 'GLOBAL' or data.get('warehouseId') == '':
            data['warehouseId'] = None
        if not data.get('id'):
            # Auto-generate a string ID if none provided
            import uuid
            data['id'] = f"sup_{uuid.uuid4().hex[:12]}"
        return super().to_internal_value(data)


class LabourSerializer(serializers.ModelSerializer):
    dailyWage = serializers.FloatField(source='dailywage', default=0.0, required=False)
    contactInfo = serializers.CharField(source='contactinfo', required=False, allow_null=True, allow_blank=True)
    contact_info = serializers.CharField(source='contactinfo', required=False, allow_null=True, allow_blank=True)
    companyId = serializers.CharField(source='companyid_id', required=False, allow_null=True)
    active = serializers.BooleanField(default=True, required=False)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)

    class Meta:
        model = Labour
        fields = ['id', 'name', 'dailyWage', 'contactInfo', 'contact_info', 'active', 'companyId', 'createdAt', 'updatedAt']

    def create(self, validated_data):
        validated_data = _auto_assign_int_id(self.Meta.model, validated_data, getattr(self, 'context', None))
        return super().create(validated_data)


class ProductSerializer(serializers.ModelSerializer):
    productCode = serializers.CharField(source='productcode', required=False)
    productName = serializers.CharField(source='name', read_only=True)
    bagSize = serializers.CharField(source='bagsize', required=False, default='50kg')
    bag_size = serializers.CharField(source='bagsize', read_only=True)
    brandId = serializers.IntegerField(source='brandid_id', required=False, allow_null=True)
    unitId = serializers.IntegerField(source='unitid_id', required=False, allow_null=True)
    companyId = serializers.CharField(source='companyid_id', required=False)
    active = serializers.BooleanField(default=True, required=False)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    categoryId = serializers.IntegerField(source='categoryid_id', required=True)
    openingStock = serializers.IntegerField(source='openingstock', default=0)
    minimumStock = serializers.IntegerField(source='minimumstock', default=0)
    defaultWarehouseId = serializers.IntegerField(source='warehouseid_id', required=False, allow_null=True)
    gst = serializers.FloatField(required=False, default=18.0)
    rate = serializers.FloatField(required=False, default=0.0)
    
    brand = serializers.SerializerMethodField(read_only=True)
    unit = serializers.SerializerMethodField(read_only=True)
    categoryRef = serializers.SerializerMethodField(read_only=True)
    availableStock = serializers.SerializerMethodField(read_only=True)
    stockQty = serializers.SerializerMethodField(read_only=True)
    avgCost = serializers.SerializerMethodField(read_only=True)
    fifoCost = serializers.SerializerMethodField(read_only=True)
    weightedAvgCost = serializers.SerializerMethodField(read_only=True)
    inventoryValue = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'productCode', 'name', 'productName', 'bagSize', 'bag_size', 'brandId', 'unitId', 'rate', 'gst', 
            'active', 'companyId', 'createdAt', 'updatedAt', 'categoryId', 'openingStock', 
            'minimumStock', 'defaultWarehouseId', 'brand', 'unit', 'categoryRef', 'availableStock', 'stockQty',
            'avgCost', 'fifoCost', 'weightedAvgCost', 'inventoryValue'
        ]

    def _is_superadmin(self):
        req = self.context.get('request')
        user = getattr(req, 'user', None)
        role = (getattr(user, 'role', '') or '').upper() if user else ''
        return role == 'SUPERADMIN' or getattr(user, 'is_superuser', False)

    def get_avgCost(self, obj):
        if not self._is_superadmin():
            return 0.0
        cost_map = self.context.get('cost_map', {})
        if obj.id in cost_map:
            return cost_map[obj.id].get('effectiveCost', float(obj.rate or 0.0))
        return float(obj.rate or 0.0)

    def get_fifoCost(self, obj):
        if not self._is_superadmin():
            return 0.0
        cost_map = self.context.get('cost_map', {})
        if obj.id in cost_map:
            return cost_map[obj.id].get('fifoCost', float(obj.rate or 0.0))
        return float(obj.rate or 0.0)

    def get_weightedAvgCost(self, obj):
        if not self._is_superadmin():
            return 0.0
        cost_map = self.context.get('cost_map', {})
        if obj.id in cost_map:
            return cost_map[obj.id].get('weightedAvgCost', float(obj.rate or 0.0))
        return float(obj.rate or 0.0)

    def get_inventoryValue(self, obj):
        if not self._is_superadmin():
            return 0.0
        cost_map = self.context.get('cost_map', {})
        if obj.id in cost_map:
            return cost_map[obj.id].get('stockValue', 0.0)
        return 0.0

    def get_brand(self, obj):
        if self.context.get('skip_stock') or self.context.get('skip_details'):
            return {'id': obj.brandid_id} if obj.brandid_id else None
        try:
            if obj.brandid:
                return {'id': obj.brandid.id, 'name': obj.brandid.name}
        except Exception:
            pass
        return None

    def validate(self, data):
        # Validate unique product code per company
        product_code = data.get('productcode')
        company_id = data.get('companyid_id') or (self.instance.companyid_id if self.instance else None)
        
        # In updates, we need to ignore the current instance
        instance_id = self.instance.id if self.instance else None
        
        if product_code and company_id:
            from api.models import Product
            qs = Product.objects.filter(productcode__iexact=product_code, companyid=company_id)
            if instance_id:
                qs = qs.exclude(id=instance_id)
                
            if qs.exists():
                raise serializers.ValidationError({"productCode": "A product with this SKU already exists."})
                
        return data

    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, 'copy') else dict(data)
        if 'name' not in data and 'productName' in data:
            data['name'] = data['productName']
        if 'productcode' not in data and 'productCode' in data:
            data['productcode'] = data['productCode']
        return super().to_internal_value(data)

    def create(self, validated_data):
        validated_data.pop('defaultwarehouseid', None)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop('defaultwarehouseid', None)
        return super().update(instance, validated_data)

    def get_unit(self, obj):
        if self.context.get('skip_stock') or self.context.get('skip_details'):
            return {'id': obj.unitid_id} if obj.unitid_id else None
        try:
            if obj.unitid:
                return {'id': obj.unitid.id, 'name': obj.unitid.name}
        except Exception:
            pass
        return None

    def get_categoryRef(self, obj):
        if self.context.get('skip_stock') or self.context.get('skip_details'):
            return {'id': obj.categoryid_id} if obj.categoryid_id else None
        try:
            if obj.categoryid:
                parent_data = None
                try:
                    if obj.categoryid.parentid:
                        parent_data = {
                            'id': obj.categoryid.parentid.id,
                            'name': obj.categoryid.parentid.name
                        }
                except Exception:
                    pass
                return {
                    'id': obj.categoryid.id,
                    'name': obj.categoryid.name,
                    'parent': parent_data
                }
        except Exception:
            pass
        return None

    def get_availableStock(self, obj):
        if self.context.get('skip_stock'):
            return 0

        # Fast path: if sku_qty_map was precomputed by the global list endpoint, use it
        if 'sku_qty_map' in self.context and getattr(obj, 'productcode', None):
            return self.context['sku_qty_map'].get(obj.productcode, 0)

        # ── Calculate stock from actual transaction records (mirrors Stock Ledger) ──
        from api.models import Purchaseitem, Orderitem, Stocktransaction, Warehouse
        from api.models import Userwarehouseaccess
        from django.db.models import Sum
        from django.db.utils import ProgrammingError, OperationalError

        try:
            # Determine warehouses in scope
            request = self.context.get('request')
            assigned_wh_ids = None
            if request and request.user:
                user = request.user
                role = (getattr(user, 'role', '') or '').upper()
                if role in ('INVENTORY', 'PRODUCTION'):
                    has_wh = Userwarehouseaccess.objects.filter(userid_id=user.id).exists()
                    if has_wh:
                        assigned_wh_ids = list(
                            Userwarehouseaccess.objects.filter(userid_id=user.id)
                            .values_list('warehouseid_id', flat=True)
                        )

            # Start with the product's opening stock
            total = float(obj.openingstock or 0)

            warehouses = Warehouse.objects.filter(active=True)
            if assigned_wh_ids is not None:
                warehouses = warehouses.filter(id__in=assigned_wh_ids)

            for wh in warehouses:
                # Resolve the local product (by product code)
                from api.models import Product as ProductModel
                local_product = None
                try:
                    local_product = ProductModel.objects.filter(
                        productcode=obj.productcode
                    ).first()
                except Exception:
                    pass
                if not local_product:
                    continue

                # 1. Purchases (inward)
                pur_total = Purchaseitem.objects.filter(
                    productname=local_product.name,
                    purchaseid__status__in=['Completed', 'Approved', 'RECEIVED', 'PARTIALLY_RECEIVED']
                ).aggregate(s=Sum('qty'))['s'] or 0
                total += float(pur_total)

                # Purchase returns (outward)
                pur_ret_total = Purchaseitem.objects.filter(
                    productname=local_product.name,
                    purchaseid__status='Returned'
                ).aggregate(s=Sum('qty'))['s'] or 0
                total -= float(pur_ret_total)

                # 2. Sales / dispatches (outward) — only completed orders
                sal_total = Orderitem.objects.filter(
                    productid_id=local_product.id,
                    orderid__status='Completed'
                ).aggregate(s=Sum('qty'))['s'] or 0
                total -= float(sal_total)

                # Sales returns (inward)
                sal_ret_total = Orderitem.objects.filter(
                    productid_id=local_product.id,
                    orderid__status='Returned'
                ).aggregate(s=Sum('qty'))['s'] or 0
                total += float(sal_ret_total)

                # 3. StockTransactions (production, consumed, adjustments, etc.)
                #    IMPORTANT: Exclude SALE and DISPATCH types because those duplicate
                #    what is already counted via Orderitem(status='Completed') above.
                #    Also exclude pending/rejected entries.
                st_total = Stocktransaction.objects.filter(
                    productid_id=local_product.id
                ).exclude(
                    reason__in=['PENDING_APPROVAL', 'REJECTED']
                ).exclude(
                    transactiontype__in=['SALE', 'DISPATCH']
                ).exclude(
                    is_deleted=True
                ).exclude(
                    referenceid__startswith='REV-'
                ).aggregate(s=Sum('quantity'))['s'] or 0
                total += float(st_total)

            return total
        except (ProgrammingError, OperationalError):
            return 0

    def get_stockQty(self, obj):
        return self.get_availableStock(obj)


class DealerSerializer(serializers.ModelSerializer):
    dealerCode = serializers.CharField(source='dealercode')
    dealerName = serializers.CharField(source='dealername')

    assignedSoEmails = serializers.ListField(
        child=serializers.CharField(), source='assignedsoemails', required=False, allow_empty=True, allow_null=True
    )
    brand = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    distributorName = serializers.CharField(source='distributorname', required=False, allow_blank=True, allow_null=True)
    creditLimit = serializers.FloatField(source='creditlimit', default=0.0)
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    warehouseId = serializers.PrimaryKeyRelatedField(source='warehouseid', queryset=Warehouse.objects.all(), required=False, allow_null=True)

    contactPerson = serializers.CharField(source='contact_person', required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    email = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    gst = serializers.CharField(source='gst_number', required=False, allow_blank=True, allow_null=True)
    partyType = serializers.CharField(source='party_type', required=False, default='DEALER')

    class Meta:
        model = Dealer
        fields = [
            'id', 'dealerCode', 'dealerName', 'city', 'assignedSoEmails', 'brand', 'distributorName',
            'creditLimit', 'outstanding', 'active', 'companyId', 'createdAt', 'updatedAt', 'territory',
            'phone', 'email', 'address', 'gst', 'contactPerson', 'warehouseId', 'partyType'
        ]

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Fix for assignedsoemails stored as text instead of array in db
        emails = instance.assignedsoemails
        if isinstance(emails, str):
            ret['assignedSoEmails'] = [e.strip() for e in emails.split(',') if e.strip()]
        elif isinstance(emails, list):
            ret['assignedSoEmails'] = emails
        else:
            ret['assignedSoEmails'] = []
        return ret



class DistributorSerializer(serializers.ModelSerializer):
    distributorCode = serializers.CharField(source='distributorcode', required=False, allow_blank=True, allow_null=True)
    distributorName = serializers.CharField(source='distributorname')

    assignedSoEmails = serializers.ListField(
        child=serializers.CharField(), source='assignedsoemails', required=False, allow_empty=True, allow_null=True
    )
    brand = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    creditLimit = serializers.FloatField(source='creditlimit', default=0.0)
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    warehouseId = serializers.PrimaryKeyRelatedField(source='warehouseid', queryset=Warehouse.objects.all(), required=False, allow_null=True)

    contactPerson = serializers.CharField(source='contact_person', required=False, allow_blank=True, allow_null=True)
    phone = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    email = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    address = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    gst = serializers.CharField(source='gst_number', required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = Distributor
        fields = [
            'id', 'distributorCode', 'distributorName', 'area', 'assignedSoEmails', 'brand', 'creditLimit',
            'outstanding', 'active', 'companyId', 'createdAt', 'updatedAt', 'territory',
            'phone', 'email', 'address', 'gst', 'contactPerson', 'warehouseId'
        ]

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Fix for assignedsoemails stored as text instead of array in db
        emails = instance.assignedsoemails
        if isinstance(emails, str):
            ret['assignedSoEmails'] = [e.strip() for e in emails.split(',') if e.strip()]
        elif isinstance(emails, list):
            ret['assignedSoEmails'] = emails
        else:
            ret['assignedSoEmails'] = []
        return ret




class OrderitemSerializer(serializers.ModelSerializer):
    id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    orderId = serializers.CharField(source='orderid_id', required=False)
    productId = serializers.CharField(source='productid_id')
    sentQty = serializers.IntegerField(source='sentqty', required=False, default=0)
    returnedQty = serializers.IntegerField(source='returnedqty', required=False, default=0)
    itemRemark = serializers.CharField(source='itemremark', required=False, allow_blank=True, allow_null=True)
    product = ProductSerializer(source='productid', read_only=True)

    class Meta:
        model = Orderitem
        fields = ['id', 'orderId', 'productId', 'qty', 'sentQty', 'returnedQty', 'price', 'total', 'itemRemark', 'product']

    def to_representation(self, instance):
        """Handle cross-database FK failures gracefully.
        
        In multi-tenant setups, order items may reference product IDs from
        a different warehouse DB. When the FK can't resolve, we return a
        minimal product stub instead of null so the frontend shows a name.
        """
        try:
            ret = super().to_representation(instance)
        except Product.DoesNotExist:
            # FK lookup failed — manually build the representation
            ret = {
                'id': instance.id,
                'orderId': instance.orderid_id,
                'productId': instance.productid_id,
                'qty': instance.qty,
                'sentQty': instance.sentqty,
                'returnedQty': instance.returnedqty,
                'price': instance.price,
                'total': instance.total,
                'itemRemark': instance.itemremark,
                'product': None,
            }

        # If product is still None, try to resolve it directly
        if ret.get('product') is None and instance.productid_id:
            try:
                p = Product.objects.filter(id=instance.productid_id).first()
                if p:
                    ret['product'] = {
                        'id': p.id,
                        'productCode': p.productcode,
                        'name': p.name,
                        'productName': p.name,
                        'gst': float(p.gst) if p.gst is not None else 18.0,
                    }
            except Exception:
                pass

        if 'tax_percent' not in ret or ret.get('tax_percent') is None:
            prod_gst = ret['product'].get('gst') if isinstance(ret.get('product'), dict) else None
            if prod_gst is None:
                try:
                    if instance.productid_id and instance.productid:
                        prod_gst = getattr(instance.productid, 'gst', None)
                except Exception:
                    prod_gst = None
            ret['tax_percent'] = float(prod_gst) if prod_gst is not None else 18.0

        return ret


class OrderSerializer(serializers.ModelSerializer):
    orderId = serializers.CharField(source='orderid')
    soEmail = serializers.CharField(source='soemail_id')
    partyType = serializers.CharField(source='partytype')
    partyName = serializers.CharField(source='partyname')
    grandTotal = serializers.FloatField(source='grandtotal')
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    assignedWarehouse = serializers.PrimaryKeyRelatedField(source='warehouseid', queryset=Warehouse.objects.all(), required=False, allow_null=True)
    items = OrderitemSerializer(many=True, required=False, source='orderitem_set')
    partyDetails = serializers.SerializerMethodField(read_only=True)
    
    invoiceNumber = serializers.CharField(source='invoicenumber', required=False, allow_null=True, allow_blank=True)
    vehicleNumber = serializers.CharField(source='vehiclenumber', required=False, allow_null=True, allow_blank=True)
    driverName = serializers.CharField(source='drivername', required=False, allow_null=True, allow_blank=True)
    driverMobile = serializers.CharField(source='drivermobile', required=False, allow_null=True, allow_blank=True)
    driverMobileNumber = serializers.CharField(source='drivermobile', required=False, allow_null=True, allow_blank=True)
    dispatchWarehouse = serializers.CharField(source='dispatchwarehouse', required=False, allow_null=True, allow_blank=True)
    dispatchDate = serializers.CharField(source='dispatchdate', required=False, allow_null=True, allow_blank=True)
    expectedDeliveryDate = serializers.SerializerMethodField(read_only=True)
    warehouseName = serializers.SerializerMethodField(read_only=True)

    def get_warehouseName(self, obj):
        if getattr(obj, 'warehouseid', None):
            return obj.warehouseid.name
        if getattr(obj, 'dispatchwarehouse', None):
            return obj.dispatchwarehouse
        return None

    def get_expectedDeliveryDate(self, obj):
        from api.views import _extract_order_tag
        return _extract_order_tag(obj.narration, 'EXPECTED DELIVERY DATE') or _extract_order_tag(obj.narration, 'EXPECTED DELIVERY') or None

    def to_internal_value(self, data):
        data = data.copy() if hasattr(data, 'copy') else dict(data)
        if 'assignedWarehouse' not in data:
            if data.get('warehouse_id'):
                data['assignedWarehouse'] = data['warehouse_id']
            elif data.get('warehouseId'):
                data['assignedWarehouse'] = data['warehouseId']
        if 'driverMobile' not in data and data.get('driverMobileNumber'):
            data['driverMobile'] = data['driverMobileNumber']
        
        # Capture and tag expectedDeliveryDate into narration
        exp_date = data.get('expectedDeliveryDate') or data.get('expected_delivery_date') or data.get('deliveryDate')
        if exp_date:
            from api.views import _append_order_tags
            raw_narr = data.get('narration') or ''
            data['narration'] = _append_order_tags(raw_narr, {'EXPECTED DELIVERY DATE': str(exp_date).strip()})
        return super().to_internal_value(data)

    createdBy = serializers.SerializerMethodField(read_only=True)
    lastEditedBy = serializers.SerializerMethodField(read_only=True)
    narration = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = Order
        fields = [
            'id', 'orderId', 'date', 'soEmail', 'partyType', 'partyName', 'distributor',
            'narration', 'status', 'grandTotal', 'companyId', 'createdAt', 'updatedAt', 'items',
            'assignedWarehouse', 'partyDetails',
            'invoiceNumber', 'vehicleNumber', 'driverName', 'driverMobile', 'driverMobileNumber', 'dispatchWarehouse', 'dispatchDate', 'expectedDeliveryDate', 'warehouseName',
            'createdBy', 'lastEditedBy'
        ]

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        ret['customerName'] = instance.partyname
        import re
        raw_narr = instance.narration or ''
        from api.views import _extract_order_tag
        ret['expectedDeliveryDate'] = _extract_order_tag(raw_narr, 'EXPECTED DELIVERY DATE') or _extract_order_tag(raw_narr, 'EXPECTED DELIVERY') or None
        clean_narr = re.sub(r'\[CREATED BY:[^\]]+\]\s*', '', raw_narr, flags=re.IGNORECASE)
        clean_narr = re.sub(r'\[EDITED BY:[^\]]+\]\s*', '', clean_narr, flags=re.IGNORECASE)
        clean_narr = re.sub(r'\[EXPECTED DELIVERY DATE:[^\]]+\]\s*', '', clean_narr, flags=re.IGNORECASE)
        clean_narr = re.sub(r'\[EXPECTED DELIVERY:[^\]]+\]\s*', '', clean_narr, flags=re.IGNORECASE)
        ret['narration'] = clean_narr.strip()
        try:
            from api.utils_gst import calculate_gst_split
            from api.models import Company
            company_gst = self.context.get('company_gst') if self.context else None
            if company_gst is None:
                company = Company.objects.filter(id=instance.companyid_id).first()
                company_gst = getattr(company, 'gst_number', '') or ''
                if self.context is not None:
                    self.context['company_gst'] = company_gst
            
            party_gst = ""
            party_details = ret.get('partyDetails')
            if party_details:
                party_gst = party_details.get('gst') or party_details.get('gstNumber') or party_details.get('gst_number') or ""
                
            total_igst = 0
            total_cgst = 0
            total_sgst = 0
            tax_type = "IGST"
            
            for item in ret.get('items', []):
                base_amount = item.get('total', 0)
                product = item.get('product') or {}
                tax_p = product.get('gst', 18.0)
                
                split = calculate_gst_split(company_gst, party_gst, base_amount, tax_p)
                item['tax_split'] = split
                total_igst += split['igst']
                total_cgst += split['cgst']
                total_sgst += split['sgst']
                tax_type = split['type']
            
            ret['taxSummary'] = {
                'igst': total_igst,
                'cgst': total_cgst,
                'sgst': total_sgst,
                'type': tax_type
            }
        except Exception as e:
            ret['taxSummary'] = {'igst': 0, 'cgst': 0, 'sgst': 0, 'type': 'IGST'}
        return ret

    def get_createdBy(self, obj):
        from api.views import _parse_user_audit_tags
        tags = _parse_user_audit_tags(obj.narration)
        if tags['createdBy']:
            return tags['createdBy']
        if obj.soemail_id:
            return {'name': obj.soemail_id, 'email': obj.soemail_id, 'role': 'SALES', 'at': obj.createdat.isoformat() if obj.createdat else None}
        return None

    def get_lastEditedBy(self, obj):
        from api.views import _parse_user_audit_tags
        tags = _parse_user_audit_tags(obj.narration)
        return tags['lastEditedBy']

    def get_partyDetails(self, obj):
        from api.models import Dealer, Distributor
        p_type = str(obj.partytype).upper()
        
        if not hasattr(self, '_party_cache'):
            pre = self.context.get('preloaded_party_cache') if self.context else None
            self._party_cache = pre.copy() if pre else {}
            
        party_name_clean = (obj.partyname or '').strip().lower()
        cache_key = (p_type, party_name_clean)
        if cache_key in self._party_cache:
            return self._party_cache[cache_key]
        
        result = None
        if p_type == 'DEALER':
            dealer = Dealer.objects.filter(dealername=obj.partyname).first()
            if dealer:
                result = DealerSerializer(dealer).data
        elif p_type == 'DISTRIBUTOR':
            distributor = Distributor.objects.filter(distributorname=obj.partyname).first()
            if distributor:
                result = DistributorSerializer(distributor).data
                
        self._party_cache[cache_key] = result
        return result


    def create(self, validated_data):
        validated_data.pop('assigned_warehouse', None)
        # source='orderitem_set' means DRF stores nested items under 'orderitem_set' key
        items_data = validated_data.pop('orderitem_set', [])
        order = Order.objects.create(**validated_data)
        for item_data in items_data:
            import uuid
            if 'id' not in item_data or not item_data['id']:
                item_data['id'] = 'c' + uuid.uuid4().hex[:23]
            # Remove non-model fields
            item_data.pop('product', None)
            item_data.pop('orderId', None)
            item_data.pop('order_id', None)
            Orderitem.objects.create(orderid=order, **item_data)
        return order

    def update(self, instance, validated_data):
        validated_data.pop('assigned_warehouse', None)
        # Pop the reverse relationship set to avoid setattr assignment errors
        items_data = validated_data.pop('orderitem_set', None)
        
        # Update scalar fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if items_data is not None:
            # Build maps of existing items by ID and by product ID for upsert
            old_items = list(instance.orderitem_set.all())
            old_by_id = {item.id: item for item in old_items if item.id}
            old_by_pid = {item.productid_id: item for item in old_items if item.productid_id}
            
            # Track which item IDs are in the new items
            seen_ids = set()
            
            for item_data in items_data:
                import uuid
                
                # Resolve product ID
                p_id = item_data.get('productid') or item_data.get('productid_id')
                if hasattr(p_id, 'id'):
                    p_id = p_id.id
                
                if not p_id:
                    continue
                
                # Remove non-model fields before create/update
                item_data.pop('product', None)
                item_data.pop('orderId', None)
                item_data.pop('order_id', None)
                
                item_id = item_data.get('id')
                target_item = None
                if item_id and item_id in old_by_id:
                    target_item = old_by_id[item_id]
                elif p_id in old_by_pid:
                    target_item = old_by_pid[p_id]
                
                if target_item:
                    # UPDATE existing item - preserve sentqty/returnedqty
                    seen_ids.add(target_item.id)
                    item_data.pop('sentqty', None)
                    item_data.pop('returnedqty', None)
                    item_data.pop('id', None)
                    for attr, val in item_data.items():
                        setattr(target_item, attr, val)
                    target_item.save()
                else:
                    # CREATE new item
                    if not item_id:
                        item_id = 'c' + uuid.uuid4().hex[:23]
                    item_data['id'] = item_id
                    Orderitem.objects.create(orderid=instance, **item_data)
                    seen_ids.add(item_id)
            
            # Delete items that were removed from the order
            for old_id, old_item in old_by_id.items():
                if old_id not in seen_ids:
                    old_item.delete()
                
        return instance


class VisitSerializer(serializers.ModelSerializer):
    soEmail = serializers.CharField(source='soemail_id')
    dealerName = serializers.CharField(source='dealername')
    nextFollowup = serializers.DateTimeField(source='nextfollowup', required=False, allow_null=True)
    nextVisitTime = serializers.DateTimeField(source='nextvisittime', required=False, allow_null=True)
    gpsLocation = serializers.CharField(source='gpslocation', required=False, allow_null=True, allow_blank=True)
    companyId = serializers.CharField(source='companyid_id')
    leadId = serializers.CharField(source='lead_id', required=False, allow_null=True, allow_blank=True)
    visitStatus = serializers.CharField(source='visit_status', read_only=True)
    hrRemark = serializers.CharField(source='hr_remark', read_only=True)
    verifiedBy = serializers.CharField(source='verified_by', read_only=True)
    verifiedAt = serializers.DateTimeField(source='verified_at', read_only=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)

    class Meta:
        model = Visit
        fields = [
            'id', 'date', 'soEmail', 'dealerName', 'remarks', 'nextFollowup',
            'nextVisitTime', 'gpsLocation', 'photo', 'companyId', 'leadId', 
            'visitStatus', 'hrRemark', 'verifiedBy', 'verifiedAt', 'createdAt'
        ]

    def to_internal_value(self, data):
        # Coerce empty string datetime fields and foreign keys to None to avoid format validation errors
        mutable = data.copy() if hasattr(data, 'copy') else dict(data)
        for field in ('nextFollowup', 'nextVisitTime', 'nextfollowup', 'nextvisittime', 'leadId', 'lead_id'):
            if field in mutable and (mutable[field] == '' or mutable[field] == 'none' or mutable[field] is None):
                mutable[field] = None
        return super().to_internal_value(mutable)




class ExpenseSerializer(serializers.ModelSerializer):
    soEmail = serializers.CharField(source='soemail_id')
    soName = serializers.SerializerMethodField()
    rejectReason = serializers.CharField(source='rejectreason', required=False, allow_null=True, allow_blank=True)
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    verifiedBy = serializers.SerializerMethodField()
    verifiedAt = serializers.DateTimeField(source='verified_at', read_only=True, default=None)
    kmTravelled = serializers.FloatField(source='km_travelled', required=False, default=0.0)
    remarks = serializers.CharField(required=False, allow_blank=True, default='')

    def get_soName(self, obj):
        try:
            if obj.soemail_id and obj.soemail and obj.soemail.name:
                return obj.soemail.name
        except Exception:
            pass
        raw = (getattr(obj, 'soemail_id', None) or '').strip()
        if not raw:
            return ''
        cache = getattr(self, '_labour_name_cache', None)
        if cache is None:
            cache = {}
            try:
                from api.models import Labour
                qs = Labour.objects.all()
                if getattr(obj, 'companyid_id', None):
                    qs = qs.filter(companyid_id=obj.companyid_id)
                for emp in qs.only('id', 'employee_id', 'name'):
                    if emp.employee_id:
                        cache[str(emp.employee_id).strip().lower()] = emp.name
                    cache[str(emp.id).strip().lower()] = emp.name
            except Exception:
                pass
            self._labour_name_cache = cache
        return cache.get(raw.lower(), '')

    def get_verifiedBy(self, obj):
        try:
            return obj.verified_by.name if obj.verified_by_id and obj.verified_by else None
        except Exception:
            return None

    class Meta:
        model = Expense
        fields = [
            'id', 'date', 'soEmail', 'soName', 'category', 'amount', 'remarks', 'status',
            'photo', 'rejectReason', 'declaration', 'companyId', 'createdAt',
            'verifiedBy', 'verifiedAt', 'kmTravelled'
        ]


class BomitemSerializer(serializers.ModelSerializer):
    id = serializers.CharField(required=False)
    bomId = serializers.CharField(source='bomid_id', required=False)
    materialName = serializers.CharField(source='materialname', required=False)
    productName = serializers.CharField(source='materialname', required=False, allow_null=True, allow_blank=True)
    qty = serializers.FloatField(required=False)
    quantity = serializers.FloatField(source='qty', required=False)
    productId = serializers.SerializerMethodField(read_only=True)
    unitCost = serializers.SerializerMethodField(read_only=True)
    lineCost = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Bomitem
        fields = ['id', 'bomId', 'materialName', 'productName', 'qty', 'quantity', 'unit', 'productId', 'unitCost', 'lineCost']

    def get_productId(self, obj):
        product_map = self.context.get('product_map', {})
        prod = product_map.get(obj.materialname)
        return prod.id if prod else ""

    def _is_superadmin(self):
        req = self.context.get('request')
        user = getattr(req, 'user', None)
        role = (getattr(user, 'role', '') or '').upper() if user else ''
        return role == 'SUPERADMIN' or getattr(user, 'is_superuser', False)

    def get_unitCost(self, obj):
        if not self._is_superadmin():
            return 0.0
        val_map = self.context.get('val_by_name', {})
        mat_name = (obj.materialname or '').strip().lower()
        if mat_name in val_map:
            return val_map[mat_name].get('effectiveCost', 0.0)
        pmap = self.context.get('product_map', {})
        prod = pmap.get(mat_name) or pmap.get(obj.materialname)
        if not prod:
            from api.models import Product
            prod = Product.objects.filter(name__iexact=obj.materialname).first()
        return float(prod.rate or 0.0) if prod else 0.0

    def get_lineCost(self, obj):
        if not self._is_superadmin():
            return 0.0
        unit_cost = self.get_unitCost(obj)
        return round(float(obj.qty or 0.0) * unit_cost, 2)

    def validate(self, data):
        # If materialname is not set, try to get it from materialname, productName, or product_name
        if not data.get('materialname'):
            prod_name = self.initial_data.get('productName') or self.initial_data.get('product_name') or self.initial_data.get('materialName')
            if prod_name:
                data['materialname'] = prod_name
            else:
                raise serializers.ValidationError({"materialName": "This field is required."})

        # Resolve qty from qty or quantity
        if data.get('qty') is None:
            qty_val = self.initial_data.get('quantity') or self.initial_data.get('qty')
            if qty_val is not None:
                try:
                    data['qty'] = float(qty_val)
                except ValueError:
                    raise serializers.ValidationError({"qty": "Must be a valid number"})
            else:
                raise serializers.ValidationError({"qty": "This field is required."})

        return data


class BomListSerializer(serializers.ModelSerializer):
    id = serializers.CharField(required=False)
    productCode = serializers.CharField(source='productcode', required=False)
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    outputQuantity = serializers.FloatField(source='outputquantity', required=False, default=1.0)
    items = BomitemSerializer(source='bomitem_set', many=True, required=False)
    productId = serializers.SerializerMethodField(read_only=True)
    productName = serializers.SerializerMethodField(read_only=True)
    itemCount = serializers.SerializerMethodField(read_only=True)
    status = serializers.CharField(required=False)
    assignedWarehouse = serializers.CharField(source='warehouseid_id', required=False, allow_null=True)
    assignedWarehouseName = serializers.SerializerMethodField(read_only=True)
    unitCost = serializers.SerializerMethodField(read_only=True)
    batchCost = serializers.SerializerMethodField(read_only=True)
    sellingRate = serializers.SerializerMethodField(read_only=True)
    grossMargin = serializers.SerializerMethodField(read_only=True)
    marginPct = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Bom
        fields = [
            'id', 'productCode', 'name', 'companyId', 'createdAt', 'updatedAt', 'items', 'outputQuantity',
            'productId', 'productName', 'itemCount', 'status', 'assignedWarehouse', 'assignedWarehouseName',
            'unitCost', 'batchCost', 'sellingRate', 'grossMargin', 'marginPct'
        ]

    def get_assignedWarehouseName(self, obj):
        return obj.warehouseid.name if obj.warehouseid else None

    def get_itemCount(self, obj):
        return getattr(obj, 'item_count', 0) or 0

    def get_productId(self, obj):
        product_map = self.context.get('product_map', {})
        prod = product_map.get(obj.productcode)
        return prod.id if prod else ""

    def get_productName(self, obj):
        product_map = self.context.get('product_map', {})
        prod = product_map.get(obj.productcode)
        return prod.name if prod else ""

    def get_bomCost(self, obj):
        req = self.context.get('request')
        user = getattr(req, 'user', None)
        role = (getattr(user, 'role', '') or '').upper() if user else ''
        if role != 'SUPERADMIN' and not getattr(user, 'is_superuser', False):
            return {}
        bom_cost_map = self.context.get('bom_cost_map', {})
        if obj.id in bom_cost_map:
            return bom_cost_map[obj.id]
        try:
            from api.services.costing_service import compute_bom_cost_breakdown
            val_by_id = self.context.get('val_by_id')
            val_by_name = self.context.get('val_by_name')
            return compute_bom_cost_breakdown(obj, valuation_by_id=val_by_id, valuation_by_name=val_by_name)
        except Exception:
            return {}

    def get_unitCost(self, obj):
        return self.get_bomCost(obj).get('unitCost', 0.0)

    def get_batchCost(self, obj):
        return self.get_bomCost(obj).get('totalBatchCost', 0.0)

    def get_sellingRate(self, obj):
        return self.get_bomCost(obj).get('sellingRate', 0.0)

    def get_grossMargin(self, obj):
        return self.get_bomCost(obj).get('grossMargin', 0.0)

    def get_masterRate(self, obj):
        return self.get_bomCost(obj).get('masterRate', 0.0)

    def get_avgSellingRate(self, obj):
        return self.get_bomCost(obj).get('avgSellingRate', 0.0)

    def get_sellingRateSource(self, obj):
        return self.get_bomCost(obj).get('sellingRateSource', 'MASTER_CATALOG_RATE')

    def get_marginPct(self, obj):
        return self.get_bomCost(obj).get('marginPct', 0.0)


class BomSerializer(serializers.ModelSerializer):
    id = serializers.CharField(required=False)
    productCode = serializers.CharField(source='productcode', required=False)
    companyId = serializers.CharField(source='companyid_id')
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    items = BomitemSerializer(source='bomitem_set', many=True, required=False)
    outputQuantity = serializers.FloatField(source='outputquantity', required=False, default=1.0)
    productId = serializers.SerializerMethodField(read_only=True)
    productName = serializers.SerializerMethodField(read_only=True)
    status = serializers.CharField(required=False)
    assignedWarehouse = serializers.CharField(source='warehouseid_id', required=False, allow_null=True)
    assignedWarehouseName = serializers.SerializerMethodField(read_only=True)
    unitCost = serializers.SerializerMethodField(read_only=True)
    batchCost = serializers.SerializerMethodField(read_only=True)
    sellingRate = serializers.SerializerMethodField(read_only=True)
    masterRate = serializers.SerializerMethodField(read_only=True)
    avgSellingRate = serializers.SerializerMethodField(read_only=True)
    sellingRateSource = serializers.SerializerMethodField(read_only=True)
    grossMargin = serializers.SerializerMethodField(read_only=True)
    marginPct = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Bom
        fields = [
            'id', 'productCode', 'name', 'companyId', 'createdAt', 'updatedAt', 'items', 'outputQuantity',
            'productId', 'productName', 'status', 'assignedWarehouse', 'assignedWarehouseName',
            'unitCost', 'batchCost', 'sellingRate', 'masterRate', 'avgSellingRate', 'sellingRateSource',
            'grossMargin', 'marginPct'
        ]

    def get_assignedWarehouseName(self, obj):
        return obj.warehouseid.name if obj.warehouseid else None

    def get_productId(self, obj):
        product_map = self.context.get('product_map', {})
        prod = product_map.get(obj.productcode)
        return prod.id if prod else ""

    def get_productName(self, obj):
        product_map = self.context.get('product_map', {})
        prod = product_map.get(obj.productcode)
        return prod.name if prod else ""

    def get_bomCost(self, obj):
        req = self.context.get('request')
        user = getattr(req, 'user', None)
        role = (getattr(user, 'role', '') or '').upper() if user else ''
        if role != 'SUPERADMIN' and not getattr(user, 'is_superuser', False):
            return {}
        bom_cost_map = self.context.get('bom_cost_map', {})
        if obj.id in bom_cost_map:
            return bom_cost_map[obj.id]
        try:
            from api.services.costing_service import compute_bom_cost_breakdown
            val_by_id = self.context.get('val_by_id')
            val_by_name = self.context.get('val_by_name')
            return compute_bom_cost_breakdown(obj, valuation_by_id=val_by_id, valuation_by_name=val_by_name)
        except Exception:
            return {}

    def get_unitCost(self, obj):
        return self.get_bomCost(obj).get('unitCost', 0.0)

    def get_batchCost(self, obj):
        return self.get_bomCost(obj).get('totalBatchCost', 0.0)

    def get_sellingRate(self, obj):
        return self.get_bomCost(obj).get('sellingRate', 0.0)

    def get_grossMargin(self, obj):
        return self.get_bomCost(obj).get('grossMargin', 0.0)

    def get_masterRate(self, obj):
        return self.get_bomCost(obj).get('masterRate', 0.0)

    def get_avgSellingRate(self, obj):
        return self.get_bomCost(obj).get('avgSellingRate', 0.0)

    def get_sellingRateSource(self, obj):
        return self.get_bomCost(obj).get('sellingRateSource', 'MASTER_CATALOG_RATE')

    def get_marginPct(self, obj):
        return self.get_bomCost(obj).get('marginPct', 0.0)

    def validate(self, data):
        product_id = self.initial_data.get('productId') or self.initial_data.get('product_id')
        if product_id:
            try:
                from api.models import Product
                prod = Product.objects.get(id=product_id)
                data['productcode'] = prod.productcode
            except Exception:
                raise serializers.ValidationError({"productId": "Product not found"})
        elif not data.get('productcode'):
            raise serializers.ValidationError({"productCode": "This field is required."})
            
        product_code = data.get('productcode')
        if product_code:
            qs = Bom.objects.filter(productcode=product_code)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError({"productId": "A recipe for this product already exists."})
                
        return data

    def create(self, validated_data):
        from django.utils import timezone
        now = timezone.now()
        validated_data['createdat'] = now
        validated_data['updatedat'] = now

        items_data = validated_data.pop('bomitem_set', validated_data.pop('items', []))
        bom = Bom.objects.create(**validated_data)
        for item_data in items_data:
            item_data.pop('productName', None)
            item_data.pop('quantity', None)
            item_data.pop('id', None)
            item_data.pop('bomid_id', None)
            item_data.pop('bomid', None)
            import uuid
            item_id = 'c' + uuid.uuid4().hex[:23]
            Bomitem.objects.create(id=item_id, bomid=bom, **item_data)
        return bom

    def update(self, instance, validated_data):
        from django.utils import timezone
        now = timezone.now()
        validated_data['updatedat'] = now

        items_data = validated_data.pop('bomitem_set', validated_data.pop('items', None))
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if items_data is not None:
            Bomitem.objects.filter(bomid=instance).delete()
            for item_data in items_data:
                item_data.pop('productName', None)
                item_data.pop('quantity', None)
                item_data.pop('id', None)
                item_data.pop('bomid_id', None)
                item_data.pop('bomid', None)
                import uuid
                item_id = 'c' + uuid.uuid4().hex[:23]
                Bomitem.objects.create(id=item_id, bomid=instance, **item_data)
        return instance


class PurchaseorderitemSerializer(serializers.ModelSerializer):
    purchaseOrderId = serializers.CharField(source='purchaseorderid_id', required=False)
    productId = serializers.CharField(source='productid_id', required=False)
    product_id = serializers.CharField(source='productid_id', required=False)
    
    productName = serializers.CharField(source='productname', required=False)
    product_name = serializers.CharField(source='productname', required=False)
    
    lineTotal = serializers.FloatField(source='linetotal', required=False)
    line_total = serializers.FloatField(source='linetotal', required=False)
    
    tax_percent = serializers.FloatField(required=False)
    
    product = ProductSerializer(source='productid', read_only=True)
    unit_name = serializers.SerializerMethodField()
    unitName = serializers.SerializerMethodField()
    receivedQuantity = serializers.SerializerMethodField()
    received_quantity = serializers.SerializerMethodField()
    pendingQuantity = serializers.SerializerMethodField()
    pending_quantity = serializers.SerializerMethodField()
    extraReceivedQuantity = serializers.SerializerMethodField()
    extra_received_quantity = serializers.SerializerMethodField()
    receiptStatus = serializers.SerializerMethodField()
    receipt_status = serializers.SerializerMethodField()

    class Meta:
        model = Purchaseorderitem
        fields = [
            'id', 'purchaseOrderId', 'productId', 'product_id', 'productName', 'product_name',
            'quantity', 'rate', 'tax_percent', 'lineTotal', 'line_total', 'remark', 'product',
            'unit_name', 'unitName',
            'receivedQuantity', 'received_quantity', 'pendingQuantity', 'pending_quantity',
            'extraReceivedQuantity', 'extra_received_quantity', 'receiptStatus', 'receipt_status'
        ]

    def get_unit_name(self, obj):
        try:
            if obj.productid and obj.productid.unitid:
                return obj.productid.unitid.name
        except Exception:
            pass
        return None

    def get_unitName(self, obj):
        return self.get_unit_name(obj)

    def _received_quantity(self, obj):
        linked_purchase_ids = Purchase.objects.filter(purchaseorderid_id=obj.purchaseorderid_id).values_list('id', flat=True)
        if not linked_purchase_ids:
            return 0

        product_name = obj.productname or ''
        return sum(
            item.qty
            for item in Purchaseitem.objects.filter(
                purchaseid_id__in=linked_purchase_ids,
                productname=product_name
            )
        )

    def get_receivedQuantity(self, obj):
        return self._received_quantity(obj)

    def get_received_quantity(self, obj):
        return self._received_quantity(obj)

    def get_pendingQuantity(self, obj):
        return max((obj.quantity or 0) - self._received_quantity(obj), 0)

    def get_pending_quantity(self, obj):
        return self.get_pendingQuantity(obj)

    def get_extraReceivedQuantity(self, obj):
        return max(self._received_quantity(obj) - (obj.quantity or 0), 0)

    def get_extra_received_quantity(self, obj):
        return self.get_extraReceivedQuantity(obj)

    def get_receiptStatus(self, obj):
        received = self._received_quantity(obj)
        ordered = obj.quantity or 0
        if received > ordered:
            return 'OVER_RECEIVED'
        if received == ordered and ordered > 0:
            return 'RECEIVED'
        if received > 0:
            return 'PARTIALLY_RECEIVED'
        return 'PENDING'

    def get_receipt_status(self, obj):
        return self.get_receiptStatus(obj)


class PurchaseorderSerializer(serializers.ModelSerializer):
    poNumber = serializers.CharField(source='ponumber', required=False)
    po_number = serializers.CharField(source='ponumber', required=False)
    
    expectedDate = serializers.DateTimeField(source='expecteddate', required=False, allow_null=True)
    expected_date = serializers.DateTimeField(source='expecteddate', required=False, allow_null=True)
    
    supplierId = serializers.CharField(source='supplierid_id', required=False)
    supplier_id = serializers.CharField(source='supplierid_id', required=False)
    
    warehouseId = serializers.CharField(source='warehouseid_id', required=False, allow_null=True)
    warehouse_id = serializers.CharField(source='warehouseid_id', required=False, allow_null=True)
    
    netAmount = serializers.FloatField(source='netamount', required=False)
    net_amount = serializers.FloatField(source='netamount', required=False)
    
    totalTax = serializers.FloatField(source='totaltax', required=False)
    total_tax = serializers.FloatField(source='totaltax', required=False)
    
    companyId = serializers.CharField(source='companyid_id', required=False)
    company_id = serializers.CharField(source='companyid_id', required=False)
    
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    items = PurchaseorderitemSerializer(source='purchaseorderitem_set', many=True, required=False)
    
    supplier = serializers.SerializerMethodField(read_only=True)
    supplier_name = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Purchaseorder
        fields = [
            'id', 'poNumber', 'po_number', 'date', 'expectedDate', 'expected_date',
            'supplierId', 'supplier_id', 'warehouseId', 'warehouse_id',
            'netAmount', 'net_amount', 'totalTax', 'total_tax', 'status', 'remarks',
            'companyId', 'company_id', 'createdAt', 'updatedAt', 'items',
            'supplier', 'supplier_name'
        ]

    def get_supplier(self, obj):
        try:
            if obj.supplierid:
                return {
                    'id': obj.supplierid.id,
                    'name': obj.supplierid.name,
                    'address': obj.supplierid.address,
                    'gst_number': obj.supplierid.gstnumber,
                    'contact_info': obj.supplierid.contactinfo or obj.supplierid.contactperson
                }
        except Exception:
            pass
        return None

    def get_supplier_name(self, obj):
        try:
            if obj.supplierid:
                return obj.supplierid.name
        except Exception:
            pass
        return None


import re

class LeadFollowUpSerializer(serializers.ModelSerializer):
    leadId = serializers.CharField(source='lead_id')
    nextFollowupDate = serializers.DateTimeField(source='next_followup_date', required=False, allow_null=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    createdBy = serializers.CharField(source='created_by.name', read_only=True)

    class Meta:
        model = LeadFollowUp
        fields = ['id', 'leadId', 'type', 'notes', 'nextFollowupDate', 'createdAt', 'createdBy']


class LeadStageHistorySerializer(serializers.ModelSerializer):
    oldStatus = serializers.CharField(source='old_status')
    newStatus = serializers.CharField(source='new_status')
    changedBy = serializers.CharField(source='changed_by.name', read_only=True)
    changedAt = serializers.DateTimeField(source='changed_at', read_only=True)

    class Meta:
        model = LeadStageHistory
        fields = ['id', 'oldStatus', 'newStatus', 'changedBy', 'changedAt']


class LeadSerializer(serializers.ModelSerializer):
    companyName = serializers.CharField(source='company_name', required=False, allow_blank=True, allow_null=True)
    companyId = serializers.CharField(source='companyid_id', required=False)
    assignedTo = serializers.SerializerMethodField()
    assigned_to_id = serializers.CharField(required=False, allow_null=True)
    createdBy = serializers.CharField(source='created_by.name', read_only=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    history = LeadFollowUpSerializer(many=True, source='followups', read_only=True)
    stageHistory = LeadStageHistorySerializer(many=True, source='stage_history', read_only=True)
    version = serializers.IntegerField(default=1, required=False)

    class Meta:
        model = Lead
        fields = [
            'id', 'name', 'companyName', 'email', 'phone', 'status', 'priority', 'source', 
            'city', 'state', 'pincode',
            'value', 'notes', 'companyId', 'assignedTo', 'assigned_to_id', 'createdBy', 'createdAt', 'updatedAt',
            'version', 'history', 'stageHistory'
        ]

    def get_assignedTo(self, obj):
        try:
            if obj.assigned_to:
                return obj.assigned_to.email
        except Exception:
            pass
        return None

    def to_internal_value(self, data):
        mutable_data = data.copy() if hasattr(data, 'copy') else dict(data)
        if 'assignedTo' in mutable_data:
            val = mutable_data.pop('assignedTo')
            if val in (None, '', 'none', 'Null', 'null'):
                mutable_data['assigned_to_id'] = None
            else:
                user_obj = User.objects.filter(email__iexact=val.strip()).first()
                if user_obj:
                    mutable_data['assigned_to_id'] = user_obj.id
                else:
                    user_by_id = User.objects.filter(pk=val).first()
                    if user_by_id:
                        mutable_data['assigned_to_id'] = user_by_id.id
                    else:
                        mutable_data['assigned_to_id'] = None
        return super().to_internal_value(mutable_data)

    # Serializer Validation
    def validate_version(self, value):
        if value < 1:
            raise serializers.ValidationError("Invalid version number.")
        return value

    def validate_status(self, value):
        valid = [x[0] for x in Lead.STATUS_CHOICES]
        if value not in valid:
            raise serializers.ValidationError("Invalid status.")
        return value

    def validate_phone(self, value):
        if not value or not value.strip():
            return None
        PHONE_REGEX = r'^\+?[0-9]{10,15}$'
        val = value.strip()
        if not re.match(PHONE_REGEX, val):
            raise serializers.ValidationError("Invalid phone number format.")
        return val

    def validate_email(self, value):
        if value and value.strip():
            return value.strip().lower()
        return None

    def validate_value(self, value):
        if value < 0:
            raise serializers.ValidationError("Deal value cannot be negative.")
        return value


class BroadcastSerializer(serializers.ModelSerializer):
    targetRole = serializers.CharField(source='target_role')
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    companyId = serializers.CharField(source='company_id', required=False)

    class Meta:
        model = Broadcast
        fields = ['id', 'message', 'targetRole', 'author', 'companyId', 'createdAt', 'active']


class DispatchlogitemSerializer(serializers.ModelSerializer):
    productId = serializers.CharField(source='productid_id')
    product = ProductSerializer(source='productid', read_only=True)

    class Meta:
        model = Dispatchlogitem
        fields = ['id', 'productId', 'qty', 'product']


class DispatchlogSerializer(serializers.ModelSerializer):
    orderId = serializers.CharField(source='orderid_id')
    dispatchDate = serializers.DateTimeField(source='dispatchdate', read_only=True)
    invoiceNumber = serializers.CharField(source='invoicenumber', required=False, allow_null=True)
    vehicleNumber = serializers.CharField(source='vehiclenumber', required=False, allow_null=True)
    driverName = serializers.CharField(source='drivername', required=False, allow_null=True)
    driverMobile = serializers.CharField(source='drivermobile', required=False, allow_null=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    items = DispatchlogitemSerializer(many=True, read_only=True)

    class Meta:
        model = Dispatchlog
        fields = [
            'id', 'orderId', 'dispatchDate', 'invoiceNumber', 'vehicleNumber',
            'driverName', 'driverMobile', 'remarks', 'createdAt', 'items'
        ]


class ReturnlogitemSerializer(serializers.ModelSerializer):
    productId = serializers.CharField(source='productid_id')
    product = ProductSerializer(source='productid', read_only=True)

    class Meta:
        model = Returnlogitem
        fields = ['id', 'productId', 'qty', 'product']


class ReturnlogSerializer(serializers.ModelSerializer):
    orderId = serializers.CharField(source='orderid_id')
    returnDate = serializers.DateTimeField(source='returndate', read_only=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    items = ReturnlogitemSerializer(many=True, read_only=True)

    class Meta:
        model = Returnlog
        fields = ['id', 'orderId', 'returnDate', 'remarks', 'createdAt', 'items']


class PaymentReceiptSerializer(serializers.ModelSerializer):
    partyId = serializers.CharField(source='party_id')
    partyName = serializers.CharField(source='party_name')
    partyType = serializers.CharField(source='party_type', required=False)
    paymentMode = serializers.CharField(source='payment_mode')
    photoUrl = serializers.CharField(source='photo_url', required=False, allow_null=True)
    companyId = serializers.CharField(source='companyid_id', read_only=True)
    submittedBy = UserSerializer(source='submitted_by', read_only=True)
    verifiedBy = UserSerializer(source='verified_by', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    verifiedAt = serializers.DateTimeField(source='verified_at', read_only=True)

    class Meta:
        model = PaymentReceipt
        fields = [
            'id', 'partyId', 'partyName', 'partyType', 'amount', 'paymentMode', 
            'photoUrl', 'status', 'remarks', 'submittedBy', 'companyId', 
            'createdAt', 'updatedAt', 'verifiedAt', 'verifiedBy'
        ]


class PartyOnboardingSerializer(serializers.ModelSerializer):
    partyType = serializers.CharField(source='party_type', required=False)
    partyName = serializers.CharField(source='party_name')
    cityOrArea = serializers.CharField(source='city_or_area')
    gstNumber = serializers.CharField(source='gst_number', required=False, allow_null=True, allow_blank=True)
    contactPerson = serializers.CharField(source='contact_person')
    
    docAadhaarFront = serializers.CharField(source='doc_aadhaar_front', required=False, allow_null=True)
    docAadhaarBack = serializers.CharField(source='doc_aadhaar_back', required=False, allow_null=True)
    docPan = serializers.CharField(source='doc_pan', required=False, allow_null=True)
    docGst = serializers.CharField(source='doc_gst', required=False, allow_null=True)
    docAddressProof = serializers.CharField(source='doc_address_proof', required=False, allow_null=True)
    docUdhyam = serializers.CharField(source='doc_udhyam', required=False, allow_null=True)
    docSecurityCheques = serializers.JSONField(source='doc_security_cheques', required=False, allow_null=True)
    docPersonPhoto = serializers.CharField(source='doc_person_photo', required=False, allow_null=True)
    docShowroomPhotos = serializers.JSONField(source='doc_showroom_photos', required=False, allow_null=True)
    docSignedForm = serializers.CharField(source='doc_signed_form', required=False, allow_null=True)
    
    extendedData = serializers.JSONField(source='extended_data', required=False, allow_null=True)
    
    createdPartyId = serializers.CharField(source='created_party_id', required=False, allow_null=True)
    
    submittedBy = UserSerializer(source='submitted_by', read_only=True)
    reviewedBy = UserSerializer(source='reviewed_by', read_only=True)
    
    companyId = serializers.CharField(source='companyid_id', read_only=True)
    createdAt = serializers.DateTimeField(source='created_at', read_only=True)
    updatedAt = serializers.DateTimeField(source='updated_at', read_only=True)
    reviewedAt = serializers.DateTimeField(source='reviewed_at', read_only=True)

    class Meta:
        from api.models import PartyOnboardingRequest
        model = PartyOnboardingRequest
        fields = [
            'id', 'partyType', 'partyName', 'cityOrArea', 'gstNumber', 'address', 'phone', 'email', 'contactPerson',
            'docAadhaarFront', 'docAadhaarBack', 'docPan', 'docGst', 'docAddressProof', 'docUdhyam', 
            'docSecurityCheques', 'docPersonPhoto', 'docShowroomPhotos', 'docSignedForm',
            'status', 'remarks', 'extendedData', 'createdPartyId', 'submittedBy', 'reviewedBy', 'companyId', 'createdAt', 'updatedAt', 'reviewedAt'
        ]


class EstimateItemSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(source='productid', queryset=Product.objects.all())

    class Meta:
        model = EstimateItem
        fields = ['id', 'product', 'qty', 'price', 'total', 'itemremark']

class EstimateSerializer(serializers.ModelSerializer):
    estimateId = serializers.CharField(source='estimateid', required=False, allow_blank=True, allow_null=True)
    partyName = serializers.CharField(source='partyname', required=False, allow_blank=True, allow_null=True)
    grandTotal = serializers.FloatField(source='grandtotal', required=False, default=0.0)
    companyId = serializers.PrimaryKeyRelatedField(source='companyid', queryset=Company.objects.all(), required=False, allow_null=True)
    soEmail = serializers.CharField(source='soemail_id', required=False, allow_null=True, allow_blank=True)
    createdAt = serializers.DateTimeField(source='createdat', read_only=True)
    updatedAt = serializers.DateTimeField(source='updatedat', read_only=True)
    items = EstimateItemSerializer(many=True, required=False)

    class Meta:
        model = Estimate
        fields = [
            'id', 'estimateId', 'date', 'partyName', 'address', 'gst', 'contact', 'email', 'narration', 'grandTotal',
            'companyId', 'soEmail', 'createdAt', 'updatedAt', 'items'
        ]
        
    def to_representation(self, instance):
        repr_dict = super().to_representation(instance)
        # Fetch items
        items = EstimateItem.objects.filter(estimateid=instance)
        repr_dict['items'] = EstimateItemSerializer(items, many=True).data
        return repr_dict


class RtgsPaymentRequestSerializer(serializers.ModelSerializer):
    requested_by_name = serializers.SerializerMethodField()
    reviewed_by_name = serializers.SerializerMethodField()

    class Meta:
        from api.models import RtgsPaymentRequest
        model = RtgsPaymentRequest
        fields = [
            'id', 'approval_code', 'payment_mode', 'payee_category',
            'beneficiary_name', 'bank_name', 'account_number', 'ifsc_code', 'branch',
            'amount', 'expense_head', 'split_lines', 'bill_date', 'payment_date',
            'bill_number', 'cheque_number', 'narration', 'is_emergency_post_approval',
            'exception_reason', 'bill_photo_url', 'status', 'utr_number', 'busy_voucher_no',
            'source', 'company_account', 'company_bank', 'requested_at', 'reviewed_at',
            'review_notes', 'companyid', 'requested_by', 'reviewed_by',
            'requested_by_name', 'reviewed_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'approval_code', 'companyid', 'requested_by', 'reviewed_by', 'requested_at', 'reviewed_at', 'created_at', 'updated_at']

    def get_requested_by_name(self, obj):
        if obj.requested_by:
            return getattr(obj.requested_by, 'name', None) or getattr(obj.requested_by, 'username', None) or obj.requested_by.email
        return None

    def get_reviewed_by_name(self, obj):
        if obj.reviewed_by:
            return getattr(obj.reviewed_by, 'name', None) or getattr(obj.reviewed_by, 'username', None) or obj.reviewed_by.email
        return None

