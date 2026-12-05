# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
import uuid
from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.utils import timezone
from decimal import Decimal
from core.models import Company, User, Warehouse, Userwarehouseaccess, TenantUserMapping



class Bom(models.Model):
    id = models.TextField(primary_key=True)
    productcode = models.TextField(db_column='productCode', unique=True)  # Field name made lowercase.
    name = models.TextField()
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    outputquantity = models.FloatField(db_column='outputQuantity', default=1.0, blank=True, null=True)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)
    status = models.TextField(default='PENDING_APPROVAL')  # PENDING_APPROVAL, APPROVED, REJECTED

    class Meta:
        db_table = 'BOM'


class Bomitem(models.Model):
    id = models.TextField(primary_key=True)
    bomid = models.ForeignKey(Bom, models.DO_NOTHING, db_column='bomId', db_constraint=False)  # Field name made lowercase.
    materialname = models.TextField(db_column='materialName')  # Field name made lowercase.
    qty = models.FloatField()
    unit = models.TextField()

    class Meta:
        db_table = 'BOMItem'


class Brand(models.Model):
    name = models.TextField()
    active = models.BooleanField()
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'Brand'
        unique_together = (('name', 'companyid'),)


class Category(models.Model):
    name = models.TextField()
    active = models.BooleanField()
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    parentid = models.ForeignKey('self', models.DO_NOTHING, db_column='parentId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'Category'
        unique_together = (('name', 'companyid'),)




class Dealer(models.Model):
    id = models.TextField(primary_key=True)
    dealercode = models.TextField(db_column='dealerCode')  # Field name made lowercase.
    dealername = models.TextField(db_column='dealerName')  # Field name made lowercase.
    city = models.TextField()
    assignedsoemails = ArrayField(models.TextField(), db_column='assignedSoEmails', blank=True, null=True, default=list)
    brand = models.TextField(blank=True, null=True)
    distributorname = models.TextField(db_column='distributorName', blank=True, null=True)  # Field name made lowercase.
    creditlimit = models.DecimalField(db_column='creditLimit', max_digits=14, decimal_places=2, default=Decimal('0.00'))  # Field name made lowercase.
    outstanding = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    openingbalance = models.DecimalField(db_column='openingBalance', max_digits=14, decimal_places=2, default=Decimal('0.00'), blank=True, null=True)
    openingbalancedate = models.DateField(db_column='openingBalanceDate', blank=True, null=True)
    active = models.BooleanField()
    territory = models.TextField(blank=True, null=True)
    party_type = models.CharField(max_length=50, default='DEALER', db_column='partyType')
    
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    contact_person = models.CharField(max_length=255, blank=True, null=True)

    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    converted_lead = models.OneToOneField(
        'Lead',
        models.SET_NULL,
        db_column='convertedLeadId',
        blank=True,
        null=True,
        related_name='converted_dealer',
        db_constraint=False
    )
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Dealer'
        constraints = [
            models.UniqueConstraint(fields=['dealercode', 'companyid'], name='unique_dealer_per_company')
        ]
        indexes = [
            models.Index(fields=['warehouseid', 'active'], name='idx_dealer_wh_active'),
        ]


class Distributor(models.Model):
    id = models.TextField(primary_key=True)
    distributorcode = models.TextField(db_column='distributorCode', unique=True, null=True, blank=True)
    distributorname = models.TextField(db_column='distributorName')  # Field name made lowercase.
    area = models.TextField()
    assignedsoemails = ArrayField(models.TextField(), db_column='assignedSoEmails', blank=True, null=True, default=list)
    brand = models.TextField(blank=True, null=True)
    creditlimit = models.DecimalField(db_column='creditLimit', max_digits=14, decimal_places=2, default=Decimal('0.00'))  # Field name made lowercase.
    outstanding = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    openingbalance = models.DecimalField(db_column='openingBalance', max_digits=14, decimal_places=2, default=Decimal('0.00'), blank=True, null=True)
    openingbalancedate = models.DateField(db_column='openingBalanceDate', blank=True, null=True)
    active = models.BooleanField()
    territory = models.TextField(blank=True, null=True)
    
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    contact_person = models.CharField(max_length=255, blank=True, null=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Distributor'
        constraints = [
            models.UniqueConstraint(fields=['distributorname', 'companyid'], name='unique_distributor_per_company')
        ]
        indexes = [
            models.Index(fields=['warehouseid', 'active'], name='idx_distributor_wh_active'),
        ]


class Expense(models.Model):
    id = models.TextField(primary_key=True)
    date = models.DateTimeField()
    soemail = models.ForeignKey('core.User', models.DO_NOTHING, db_column='soEmail', to_field='email', db_constraint=False)  # Field name made lowercase.
    category = models.TextField()
    amount = models.FloatField()
    remarks = models.TextField()
    status = models.TextField()
    photo = models.TextField(blank=True, null=True)
    rejectreason = models.TextField(db_column='rejectReason', blank=True, null=True)  # Field name made lowercase.
    declaration = models.TextField(blank=True, null=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)
    km_travelled = models.FloatField(default=0.0, blank=True, null=True)
    location_tag = models.TextField(blank=True, null=True)
    odometer_start = models.FloatField(blank=True, null=True)
    odometer_end = models.FloatField(blank=True, null=True)
    start_photo = models.TextField(blank=True, null=True)
    verified_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='verifiedBy', blank=True, null=True, related_name='verified_expenses', db_constraint=False)
    verified_at = models.DateTimeField(db_column='verifiedAt', blank=True, null=True)

    class Meta:
        db_table = 'Expense'

class HRDepartment(models.Model):
    name = models.CharField(max_length=100)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)

    class Meta:
        db_table = 'HRDepartment'
        unique_together = (('name', 'companyid'),)

class HRDesignation(models.Model):
    name = models.CharField(max_length=100)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    department = models.ForeignKey(HRDepartment, models.DO_NOTHING, db_column='departmentId', db_constraint=False, null=True, blank=True)

    class Meta:
        db_table = 'HRDesignation'
        unique_together = (('name', 'companyid', 'department'),)

class Labour(models.Model):
    EMPLOYEE_TYPES = [
        ('FIXED', 'Fixed / Monthly'),
        ('VARIABLE', 'Variable / Daily'),
        ('NONE', 'No Salary (Org Chart Only)'),
    ]

    name = models.TextField()
    active = models.BooleanField(default=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    
    # Linked App User
    user = models.OneToOneField('core.User', models.SET_NULL, blank=True, null=True, related_name='employee_profile', db_constraint=False)
    
    # Advanced HR Fields
    employee_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    doj = models.DateField(blank=True, null=True, verbose_name="Date of Joining")
    
    # KYC & Documents
    aadhar_number = models.CharField(max_length=20, blank=True, null=True)
    aadhar_photo = models.FileField(upload_to='hr/documents/', max_length=500, blank=True, null=True)
    pan_number = models.CharField(max_length=20, blank=True, null=True)
    pan_photo = models.FileField(upload_to='hr/documents/', max_length=500, blank=True, null=True)
    employee_photo = models.FileField(upload_to='hr/photos/', max_length=500, blank=True, null=True)
    
    # Bank Details
    bank_name = models.CharField(max_length=100, blank=True, null=True)
    bank_account_number = models.CharField(max_length=50, blank=True, null=True)
    bank_ifsc = models.CharField(max_length=20, blank=True, null=True)
    bank_proof_photo = models.FileField(upload_to='hr/documents/', max_length=500, blank=True, null=True)
    
    # Advanced HR Fields
    employee_type = models.CharField(max_length=20, choices=EMPLOYEE_TYPES, default='VARIABLE')
    base_salary_monthly = models.FloatField(default=0.0)
    dailywage = models.FloatField(db_column='dailyWage', default=0.0)
    overtime_hourly_rate = models.FloatField(default=0.0)
    late_deduction_rate = models.FloatField(default=0.0)
    bike_allowance_per_km = models.FloatField(default=0.0)
    car_allowance_per_km = models.FloatField(default=0.0)
    sales_incentive_pct = models.FloatField(default=0.0)
    bag_incentive_rate = models.FloatField(default=0.0)
    
    # Hierarchy & Eligibility Flags
    department = models.CharField(max_length=100, blank=True, null=True)
    designation = models.CharField(max_length=100, blank=True, null=True)
    reports_to = models.ForeignKey('self', models.SET_NULL, blank=True, null=True, related_name='subordinates')
    is_ot_eligible = models.BooleanField(default=False)
    is_late_deduction_eligible = models.BooleanField(default=False)
    is_km_eligible = models.BooleanField(default=False)
    is_bag_eligible = models.BooleanField(default=False)
    
    contactinfo = models.TextField(db_column='contactInfo', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Labour'
        unique_together = (('name', 'companyid'),)

    def save(self, *args, **kwargs):
        if not self.employee_id:
            # Auto-generate employee ID
            last_emp = Labour.objects.order_by('-id').first()
            next_num = (last_emp.id + 1) if last_emp else 1
            while True:
                candidate = f"EMP-{next_num:04d}"
                if not Labour.objects.filter(employee_id=candidate).exists():
                    self.employee_id = candidate
                    break
                next_num += 1
        super().save(*args, **kwargs)

class LeaveType(models.Model):
    name = models.CharField(max_length=100) # e.g. "Sick Leave", "Privilege Leave"
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)

    class Meta:
        db_table = 'LeaveType'

class EmployeeLeaveBalance(models.Model):
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    leavetypeid = models.ForeignKey(LeaveType, models.DO_NOTHING, db_column='leaveTypeId', db_constraint=False)
    allocated_days = models.FloatField(default=0.0)
    used_days = models.FloatField(default=0.0)

    class Meta:
        db_table = 'EmployeeLeaveBalance'

class LeaveRecord(models.Model):
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    leavetypeid = models.ForeignKey(LeaveType, models.DO_NOTHING, db_column='leaveTypeId', db_constraint=False, null=True, blank=True)
    date = models.DateField()
    is_paid = models.BooleanField(default=False)
    status = models.CharField(max_length=20, default='LEAVE') # FULL_DAY, HALF_DAY
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'LeaveRecord'

class SalaryAdvance(models.Model):
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    amount = models.FloatField()
    deduction_per_month = models.FloatField()
    remaining_balance = models.FloatField()
    date_issued = models.DateField()
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'SalaryAdvance'

class DailyAttendance(models.Model):
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    date = models.DateField()
    status = models.CharField(max_length=20, default='PRESENT') # PRESENT, HALF_DAY, ABSENT, WEEKLY_OFF
    ot_hours = models.FloatField(default=0.0)
    late_hours = models.FloatField(default=0.0)
    
    # Travel
    travel_vehicle = models.CharField(max_length=20, blank=True, null=True) # BIKE, CAR, OTHER
    km_travelled = models.FloatField(default=0.0)
    actual_travel_amount = models.FloatField(default=0.0)
    
    bags_produced = models.FloatField(default=0.0)
    sales_achieved = models.FloatField(default=0.0)
    daily_advance = models.FloatField(default=0.0)
    advance_slip_no = models.CharField(max_length=100, blank=True, null=True)
    advance_medium = models.CharField(max_length=50, blank=True, null=True) # CASH, UPI, BANK
    advance_note = models.TextField(blank=True, null=True)
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'DailyAttendance'
        unique_together = (('labourid', 'date'),)

class SalarySlip(models.Model):
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    month = models.CharField(max_length=7) # YYYY-MM
    basic_pay = models.FloatField(default=0.0)
    hra = models.FloatField(default=0.0)
    allowances = models.FloatField(default=0.0)
    ot_pay = models.FloatField(default=0.0)
    incentives = models.FloatField(default=0.0)
    gross_pay = models.FloatField(default=0.0)
    
    advance_deduction = models.FloatField(default=0.0)
    late_deduction = models.FloatField(default=0.0)
    unpaid_leave_deduction = models.FloatField(default=0.0)
    other_deductions = models.FloatField(default=0.0)
    
    net_pay = models.FloatField(default=0.0)
    
    is_finalized = models.BooleanField(default=False)
    is_paid = models.BooleanField(default=False)
    manual_advance_override = models.FloatField(blank=True, null=True)
    
    slip_data = models.JSONField(null=True, blank=True)
    
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'SalarySlip'
        unique_together = (('labourid', 'month'),)

class EmployeeLedger(models.Model):
    TRANSACTION_TYPES = (
        ('SALARY', 'Salary Payable'),
        ('ADVANCE', 'Salary Advance Given'),
        ('PAYMENT', 'Salary Payment Made'),
        ('ADJUSTMENT', 'Manual Adjustment')
    )
    labourid = models.ForeignKey(Labour, models.DO_NOTHING, db_column='labourId', db_constraint=False)
    date = models.DateField(default=timezone.now)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    description = models.CharField(max_length=255)
    amount = models.FloatField() # Positive = Company Owes Employee (Credit), Negative = Employee Owes Company (Debit)
    reference_id = models.IntegerField(null=True, blank=True) # E.g. SalarySlip ID or Advance ID
    payment_mode = models.CharField(max_length=50, null=True, blank=True)
    payment_reference = models.CharField(max_length=100, null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.CharField(max_length=150, null=True, blank=True)
    delete_reason = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)



class Market(models.Model):
    name = models.TextField(unique=True)
    active = models.BooleanField()
    regionid = models.ForeignKey('Region', models.DO_NOTHING, db_column='regionId', db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'Market'


class Order(models.Model):
    id = models.TextField(primary_key=True)
    orderid = models.TextField(db_column='orderId', unique=True)  # Field name made lowercase.
    date = models.DateTimeField()
    soemail = models.ForeignKey('core.User', models.DO_NOTHING, db_column='soEmail', to_field='email', db_constraint=False)  # Field name made lowercase.
    partytype = models.TextField(db_column='partyType')  # Field name made lowercase.
    partyname = models.TextField(db_column='partyName')  # Field name made lowercase.
    distributor = models.TextField()
    narration = models.TextField(blank=True, null=True)
    status = models.TextField()
    grandtotal = models.FloatField(db_column='grandTotal')  # Field name made lowercase.
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    invoicenumber = models.TextField(db_column='invoiceNumber', blank=True, null=True)
    vehiclenumber = models.TextField(db_column='vehicleNumber', blank=True, null=True)
    drivername = models.TextField(db_column='driverName', blank=True, null=True)
    drivermobile = models.TextField(db_column='driverMobile', blank=True, null=True)
    dispatchwarehouse = models.TextField(db_column='dispatchWarehouse', blank=True, null=True)
    dispatchdate = models.TextField(db_column='dispatchDate', blank=True, null=True)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Order'
        indexes = [
            models.Index(fields=['warehouseid', 'status'], name='idx_order_wh_status'),
            models.Index(fields=['warehouseid', 'date'], name='idx_order_wh_date'),
            models.Index(fields=['companyid', 'soemail'], name='idx_order_company_so'),
        ]


class Orderitem(models.Model):
    id = models.TextField(primary_key=True)
    orderid = models.ForeignKey(Order, models.DO_NOTHING, db_column='orderId', db_constraint=False)  # Field name made lowercase.
    productid = models.ForeignKey('Product', models.DO_NOTHING, db_column='productId', db_constraint=False)  # Field name made lowercase.
    qty = models.IntegerField()
    sentqty = models.IntegerField(db_column='sentQty', default=0)
    returnedqty = models.IntegerField(db_column='returnedQty', default=0)
    price = models.FloatField()
    total = models.FloatField()
    itemremark = models.TextField(db_column='itemRemark', blank=True, null=True)  # Field name made lowercase.

    class Meta:
        db_table = 'OrderItem'
        indexes = [
            models.Index(fields=['orderid', 'productid'], name='idx_orderitem_order_prod'),
        ]


class Dispatchlog(models.Model):
    id = models.TextField(primary_key=True)
    orderid = models.ForeignKey(Order, models.DO_NOTHING, db_column='orderId', db_constraint=False)
    dispatchdate = models.DateTimeField(db_column='dispatchDate', default=timezone.now)
    invoicenumber = models.TextField(db_column='invoiceNumber', blank=True, null=True)
    vehiclenumber = models.TextField(db_column='vehicleNumber', blank=True, null=True)
    drivername = models.TextField(db_column='driverName', blank=True, null=True)
    drivermobile = models.TextField(db_column='driverMobile', blank=True, null=True)
    remarks = models.TextField(blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'DispatchLog'


class Dispatchlogitem(models.Model):
    id = models.TextField(primary_key=True)
    dispatchlogid = models.ForeignKey(Dispatchlog, models.DO_NOTHING, db_column='dispatchLogId', db_constraint=False, related_name='items')
    productid = models.ForeignKey('Product', models.DO_NOTHING, db_column='productId', db_constraint=False)
    qty = models.IntegerField()

    class Meta:
        db_table = 'DispatchLogItem'


class Returnlog(models.Model):
    id = models.TextField(primary_key=True)
    orderid = models.ForeignKey(Order, models.DO_NOTHING, db_column='orderId', db_constraint=False)
    returndate = models.DateTimeField(db_column='returnDate', default=timezone.now)
    remarks = models.TextField(blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'ReturnLog'


class Returnlogitem(models.Model):
    id = models.TextField(primary_key=True)
    returnlogid = models.ForeignKey(Returnlog, models.DO_NOTHING, db_column='returnLogId', db_constraint=False, related_name='items')
    productid = models.ForeignKey('Product', models.DO_NOTHING, db_column='productId', db_constraint=False)
    qty = models.IntegerField()

    class Meta:
        db_table = 'ReturnLogItem'


class Product(models.Model):
    id = models.TextField(primary_key=True)
    productcode = models.TextField(db_column='productCode')  # Field name made lowercase.
    name = models.TextField()
    bagsize = models.TextField(db_column='bagSize')  # Field name made lowercase.
    brandid = models.ForeignKey(Brand, models.DO_NOTHING, db_column='brandId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    unitid = models.ForeignKey('Unit', models.DO_NOTHING, db_column='unitId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    rate = models.FloatField()
    gst = models.FloatField()
    active = models.BooleanField()
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    categoryid = models.ForeignKey(Category, models.DO_NOTHING, db_column='categoryId', db_constraint=False)  # Field name made lowercase.
    openingstock = models.IntegerField(db_column='openingStock')  # Field name made lowercase.
    minimumstock = models.IntegerField(db_column='minimumStock')  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Product'
        constraints = [
            models.UniqueConstraint(fields=['productcode', 'companyid'], name='unique_product_per_company')
        ]
        indexes = [
            models.Index(fields=['companyid', 'active'], name='idx_product_company_active'),
            models.Index(fields=['warehouseid', 'active'], name='idx_product_wh_active'),
        ]


class Purchase(models.Model):
    id = models.TextField(primary_key=True)
    purchaseid = models.TextField(db_column='purchaseId', unique=True)  # Field name made lowercase.
    date = models.DateTimeField()
    vendorname = models.TextField(db_column='vendorName')  # Field name made lowercase.
    grandtotal = models.FloatField(db_column='grandTotal')  # Field name made lowercase.
    status = models.TextField()
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.
    supplierid = models.ForeignKey('Supplier', models.DO_NOTHING, db_column='supplierId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    challannumber = models.TextField(db_column='challanNumber', blank=True, null=True)
    vehiclenumber = models.TextField(db_column='vehicleNumber', blank=True, null=True)
    totaltax = models.FloatField(db_column='totalTax', blank=True, null=True)
    purchaseorderid = models.ForeignKey('Purchaseorder', models.DO_NOTHING, db_column='purchaseOrderId', blank=True, null=True, db_constraint=False)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    narration = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'Purchase'


class Purchaseitem(models.Model):
    id = models.TextField(primary_key=True)
    purchaseid = models.ForeignKey(Purchase, models.DO_NOTHING, db_column='purchaseId', db_constraint=False)  # Field name made lowercase.
    productid = models.ForeignKey('Product', models.DO_NOTHING, db_column='productId', blank=True, null=True, db_constraint=False)
    productname = models.TextField(db_column='productName')  # Field name made lowercase.
    qty = models.IntegerField()
    rate = models.FloatField()
    total = models.FloatField()

    class Meta:
        db_table = 'PurchaseItem'


class Purchaseorder(models.Model):
    id = models.TextField(primary_key=True)
    ponumber = models.TextField(db_column='poNumber', unique=True)  # Field name made lowercase.
    date = models.DateTimeField()
    expecteddate = models.DateTimeField(db_column='expectedDate', blank=True, null=True)  # Field name made lowercase.
    supplierid = models.ForeignKey('Supplier', models.DO_NOTHING, db_column='supplierId', db_constraint=False)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)
    netamount = models.FloatField(db_column='netAmount')  # Field name made lowercase.
    totaltax = models.FloatField(db_column='totalTax')  # Field name made lowercase.
    status = models.TextField()
    remarks = models.TextField(blank=True, null=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.

    class Meta:
        db_table = 'PurchaseOrder'


class Purchaseorderitem(models.Model):
    id = models.TextField(primary_key=True)
    purchaseorderid = models.ForeignKey(Purchaseorder, models.DO_NOTHING, db_column='purchaseOrderId', db_constraint=False)  # Field name made lowercase.
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)  # Field name made lowercase.
    productname = models.TextField(db_column='productName')  # Field name made lowercase.
    quantity = models.IntegerField()
    rate = models.FloatField()
    tax_percent = models.FloatField()
    linetotal = models.FloatField(db_column='lineTotal')  # Field name made lowercase.
    remark = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'PurchaseOrderItem'


class Region(models.Model):
    name = models.TextField()
    active = models.BooleanField()
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'Region'
        unique_together = (('name', 'companyid'),)


class Supplier(models.Model):
    id = models.TextField(primary_key=True)
    name = models.TextField()
    contactperson = models.TextField(db_column='contactPerson', blank=True, null=True)  # Field name made lowercase.
    contactinfo = models.TextField(db_column='contactInfo', blank=True, null=True)  # Field name made lowercase.
    email = models.TextField(blank=True, null=True)
    gstnumber = models.TextField(db_column='gstNumber', blank=True, null=True)  # Field name made lowercase.
    address = models.TextField(blank=True, null=True)
    active = models.BooleanField()
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', db_constraint=False, null=True, blank=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)  # Field name made lowercase.

    class Meta:
        db_table = 'Supplier'


class Unit(models.Model):
    name = models.TextField()
    active = models.BooleanField()
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'Unit'
        unique_together = (('name', 'companyid'),)




class Userproductaccess(models.Model):
    userid = models.ForeignKey(User, models.DO_NOTHING, db_column='userId', db_constraint=False)  # Field name made lowercase.
    brandid = models.ForeignKey(Brand, models.DO_NOTHING, db_column='brandId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    categoryid = models.ForeignKey(Category, models.DO_NOTHING, db_column='categoryId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', blank=True, null=True, db_constraint=False)  # Field name made lowercase.

    class Meta:
        db_table = 'UserProductAccess'


from core.models import Userwarehouseaccess


class Visit(models.Model):
    id = models.TextField(primary_key=True)
    date = models.DateTimeField()
    soemail = models.ForeignKey(User, models.DO_NOTHING, db_column='soEmail', to_field='email', db_constraint=False)  # Field name made lowercase.
    dealername = models.TextField(db_column='dealerName')  # Field name made lowercase.
    remarks = models.TextField()
    nextfollowup = models.DateTimeField(db_column='nextFollowup', blank=True, null=True)  # Field name made lowercase.
    nextvisittime = models.DateTimeField(db_column='nextVisitTime', blank=True, null=True)  # Field name made lowercase.
    gpslocation = models.TextField(db_column='gpsLocation', blank=True, null=True)  # Field name made lowercase.
    photo = models.TextField(blank=True, null=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)  # Field name made lowercase.
    lead = models.ForeignKey('Lead', models.DO_NOTHING, db_column='leadId', blank=True, null=True, db_constraint=False)
    visit_status = models.CharField(db_column='visitStatus', max_length=20, default='PENDING')
    hr_remark = models.TextField(db_column='hrRemark', blank=True, null=True)
    verified_by = models.CharField(db_column='verifiedBy', max_length=100, blank=True, null=True)
    verified_at = models.DateTimeField(db_column='verifiedAt', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)  # Field name made lowercase.
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Visit'




class ActiveLeadManager(models.Manager):
    def get_queryset(self):
        # Override to automatically exclude soft-deleted leads globally
        return super().get_queryset().filter(is_deleted=False)


class Lead(models.Model):
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('CONTACTED', 'Contacted'),
        ('PROPOSAL', 'Proposal'),
        ('NEGOTIATION', 'Negotiation'),
        ('WON', 'Won'),
        ('LOST', 'Lost'),
    ]

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
    ]

    id = models.CharField(primary_key=True, max_length=30)
    name = models.CharField(max_length=255)  # Contact Person Name
    company_name = models.CharField(db_column='companyName', max_length=255, blank=True, null=True)
    email = models.EmailField(blank=True, null=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    source = models.CharField(max_length=100, blank=True, null=True)  # cold call, referral, etc.
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    value = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))  # High-precision financial value
    notes = models.TextField(blank=True, null=True)  # Primary lead requirements/notes
    is_deleted = models.BooleanField(db_column='isDeleted', default=False)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    assigned_to = models.ForeignKey('core.User', models.DO_NOTHING, db_column='assignedTo', blank=True, null=True, related_name='assigned_leads', db_constraint=False)
    created_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='createdBy', related_name='created_leads', db_constraint=False)
    updated_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='updatedBy', related_name='updated_leads', blank=True, null=True, db_constraint=False)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)
    version = models.PositiveIntegerField(default=1, db_index=True)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)

    # Active Manager handles non-archived leads, standard objects manager preserved for raw access
    objects = ActiveLeadManager()
    all_objects = models.Manager()

    class Meta:
        db_table = 'Lead'
        ordering = ['-updatedat']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['assigned_to', 'is_deleted']),  # Composite index for RBAC
            models.Index(fields=['createdat']),
            models.Index(fields=['is_deleted']),
            models.Index(fields=['companyid', 'status', 'priority']),
            models.Index(fields=['companyid', 'assigned_to']),
            models.Index(fields=['companyid', 'updatedat']),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name=''),
                name='lead_name_not_empty'
            ),
            models.CheckConstraint(
                condition=models.Q(version__gte=1),
                name='lead_version_positive'
            ),
            models.CheckConstraint(
                condition=models.Q(value__gte=0),
                name='lead_value_non_negative'
            ),
            models.UniqueConstraint(
                fields=['companyid', 'email'],
                condition=models.Q(is_deleted=False) & ~models.Q(email=None) & ~models.Q(email=''),
                name='unique_active_lead_email_per_company'
            ),
            models.UniqueConstraint(
                fields=['companyid', 'phone'],
                condition=models.Q(is_deleted=False) & ~models.Q(phone=None) & ~models.Q(phone=''),
                name='unique_active_lead_phone_per_company'
            )
        ]


class LeadFollowUp(models.Model):
    FOLLOWUP_TYPES = [
        ('CALL', 'Call'),
        ('EMAIL', 'Email'),
        ('VISIT', 'Visit'),
        ('MEETING', 'Meeting'),
    ]

    id = models.CharField(primary_key=True, max_length=30)
    lead = models.ForeignKey(Lead, models.CASCADE, db_column='leadId', related_name='followups', db_constraint=False)
    type = models.CharField(max_length=20, choices=FOLLOWUP_TYPES)
    notes = models.TextField()  # Activity outcome summary
    next_followup_date = models.DateTimeField(db_column='nextFollowupDate', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    created_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='createdBy', related_name='followup_logs', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'LeadFollowUp'
        ordering = ['-createdat']
        indexes = [
            models.Index(fields=['lead', 'next_followup_date']),
            models.Index(fields=['createdat']),
            models.Index(fields=['next_followup_date'], name='lead_followup_due_idx'),
        ]


class LeadStageHistory(models.Model):
    id = models.CharField(primary_key=True, max_length=30)
    lead = models.ForeignKey(Lead, models.CASCADE, db_column='leadId', related_name='stage_history', db_constraint=False)
    old_status = models.CharField(db_column='oldStatus', max_length=20, choices=Lead.STATUS_CHOICES)
    new_status = models.CharField(db_column='newStatus', max_length=20, choices=Lead.STATUS_CHOICES)
    changed_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='changedBy', db_constraint=False)
    changed_at = models.DateTimeField(db_column='changedAt', default=timezone.now)

    class Meta:
        db_table = 'LeadStageHistory'
        ordering = ['-changed_at']
        indexes = [
            models.Index(fields=['changed_at']),
        ]


class Stocktransaction(models.Model):
    id = models.TextField(primary_key=True)
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', blank=True, null=True, db_constraint=False)
    transactiontype = models.TextField(db_column='transactionType')
    quantity = models.FloatField()
    referenceid = models.TextField(db_column='referenceId', blank=True, null=True)
    reason = models.TextField(blank=True, null=True)
    batches = models.FloatField(blank=True, null=True)
    expected_quantity = models.FloatField(db_column='expectedQuantity', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    created_by = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_stock_transactions', db_column='createdBy')
    approved_by = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_stock_transactions', db_column='approvedBy')
    deleted_by = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='deleted_stock_transactions', db_column='deletedBy')
    delete_reason = models.TextField(db_column='deleteReason', blank=True, null=True)
    is_deleted = models.BooleanField(db_column='isDeleted', default=False)

    class Meta:
        db_table = 'StockTransaction'
        indexes = [
            models.Index(fields=['warehouseid', 'productid'], name='idx_stocktxn_wh_prod'),
            models.Index(fields=['warehouseid', 'reason'], name='idx_stocktxn_wh_reason'),
            models.Index(fields=['transactiontype', 'createdat'], name='idx_st_type_date'),
        ]


class StockLedgerEntry(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    warehouseid = models.ForeignKey('core.Warehouse', models.DO_NOTHING, db_column='warehouseId', db_constraint=False, null=True, blank=True)
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)
    posting_date = models.DateTimeField(db_column='postingDate', default=timezone.now)
    voucher_type = models.CharField(max_length=40, db_column='voucherType')  # OPENING_STOCK, PURCHASE_RECEIPT, SALES_DISPATCH, SALES_RETURN, PRODUCTION_IN, RAW_CONSUMED, PURCHASE_RETURN, ADJUSTMENT
    voucher_id = models.CharField(max_length=64, db_column='voucherId', null=True, blank=True)
    voucher_number = models.CharField(max_length=100, db_column='voucherNumber', null=True, blank=True)
    batch_number = models.CharField(max_length=64, db_column='batchNumber', null=True, blank=True)
    quantity_change = models.DecimalField(max_digits=18, decimal_places=4, db_column='quantityChange')
    balance_after = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='balanceAfter')
    unit_cost = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='unitCost')
    narration = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='createdBy', null=True, blank=True, db_constraint=False)
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)
    is_cancelled = models.BooleanField(default=False, db_column='isCancelled')

    class Meta:
        db_table = 'StockLedgerEntry'
        indexes = [
            models.Index(fields=['companyid', 'posting_date'], name='idx_sle_comp_date'),
            models.Index(fields=['warehouseid', 'productid', 'posting_date'], name='idx_sle_wh_prod_date'),
            models.Index(fields=['productid', 'posting_date'], name='idx_sle_prod_date'),
            models.Index(fields=['voucher_type', 'voucher_id'], name='idx_sle_vtype_vid'),
        ]


class PushSubscription(models.Model):
    user = models.ForeignKey('core.User', models.CASCADE, related_name='push_subscriptions', db_constraint=False)
    endpoint = models.TextField(unique=True)
    p256dh = models.CharField(max_length=100)
    auth = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'PushSubscription'


class UomConversion(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)
    from_uom = models.CharField(max_length=30, db_column='fromUom')
    to_uom = models.CharField(max_length=30, db_column='toUom')
    conversion_factor = models.DecimalField(max_digits=14, decimal_places=6, db_column='conversionFactor')
    is_base_uom = models.BooleanField(default=False, db_column='isBaseUom')
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)

    class Meta:
        db_table = 'UomConversion'
        unique_together = (('productid', 'from_uom', 'to_uom'),)
        indexes = [
            models.Index(fields=['productid', 'from_uom'], name='idx_uom_prod_from'),
        ]


class PaymentAllocation(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    payment_receipt_id = models.CharField(max_length=64, db_column='paymentReceiptId')
    order_id = models.CharField(max_length=64, db_column='orderId')
    invoice_number = models.CharField(max_length=100, db_column='invoiceNumber', blank=True, null=True)
    allocated_amount = models.DecimalField(max_digits=14, decimal_places=2, db_column='allocatedAmount')
    allocated_at = models.DateTimeField(db_column='allocatedAt', default=timezone.now)
    allocated_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='allocatedBy', null=True, blank=True, db_constraint=False)

    class Meta:
        db_table = 'PaymentAllocation'
        indexes = [
            models.Index(fields=['payment_receipt_id'], name='idx_payalloc_rcpt'),
            models.Index(fields=['order_id'], name='idx_payalloc_ord'),
        ]


class ProductBatch(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    productid = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)
    batch_number = models.CharField(max_length=64, db_column='batchNumber')
    mfg_date = models.DateField(db_column='mfgDate')
    expiry_date = models.DateField(db_column='expiryDate', null=True, blank=True)
    mrp = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    cost_price = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal('0.0000'), db_column='costPrice')
    qc_status = models.CharField(max_length=20, default='APPROVED', db_column='qcStatus')  # PENDING_QC, APPROVED, REJECTED, QUARANTINE
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)

    class Meta:
        db_table = 'ProductBatch'
        unique_together = (('productid', 'batch_number'),)
        indexes = [
            models.Index(fields=['productid', 'batch_number'], name='idx_batch_prod_num'),
            models.Index(fields=['qc_status'], name='idx_batch_qc_status'),
        ]


class StockTransfer(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    transfer_number = models.CharField(max_length=64, unique=True, db_column='transferNumber')
    from_warehouse = models.ForeignKey('core.Warehouse', models.DO_NOTHING, related_name='transfers_out', db_column='fromWarehouseId', db_constraint=False)
    to_warehouse = models.ForeignKey('core.Warehouse', models.DO_NOTHING, related_name='transfers_in', db_column='toWarehouseId', db_constraint=False)
    status = models.CharField(max_length=20, default='DRAFT')  # DRAFT, DISPATCHED, RECEIVED, CANCELLED
    vehicle_number = models.CharField(max_length=50, blank=True, null=True, db_column='vehicleNumber')
    driver_name = models.CharField(max_length=100, blank=True, null=True, db_column='driverName')
    driver_mobile = models.CharField(max_length=20, blank=True, null=True, db_column='driverMobile')
    eway_bill_number = models.CharField(max_length=50, blank=True, null=True, db_column='ewayBillNumber')
    dispatched_at = models.DateTimeField(null=True, blank=True, db_column='dispatchedAt')
    received_at = models.DateTimeField(null=True, blank=True, db_column='receivedAt')
    remarks = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='createdBy', null=True, blank=True, db_constraint=False)
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)

    class Meta:
        db_table = 'StockTransfer'
        indexes = [
            models.Index(fields=['companyid', 'status'], name='idx_transfer_comp_status'),
            models.Index(fields=['from_warehouse', 'to_warehouse'], name='idx_transfer_wh_route'),
        ]


class StockTransferItem(models.Model):
    id = models.CharField(primary_key=True, max_length=64)
    transfer = models.ForeignKey(StockTransfer, models.CASCADE, related_name='items', db_column='transferId', db_constraint=False)
    product = models.ForeignKey(Product, models.DO_NOTHING, db_column='productId', db_constraint=False)
    dispatched_qty = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='dispatchedQty')
    received_qty = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='receivedQty')
    shortage_qty = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='shortageQty')
    damage_qty = models.DecimalField(max_digits=18, decimal_places=4, default=Decimal('0.0000'), db_column='damageQty')
    unit_rate = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal('0.0000'), db_column='unitRate')

    class Meta:
        db_table = 'StockTransferItem'
        indexes = [
            models.Index(fields=['transfer', 'product'], name='idx_transferitem_tf_prod'),
        ]



class BusyParty(models.Model):
    code = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    alias = models.CharField(max_length=255, null=True, blank=True)
    last_sync = models.DateTimeField(auto_now=True)

class BusyLedgerEntry(models.Model):
    party = models.ForeignKey(BusyParty, on_delete=models.CASCADE)
    date = models.DateField()
    vch_type = models.IntegerField()
    vch_no = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    short_nar = models.CharField(max_length=500, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class PartyManualLedgerEntry(models.Model):
    id = models.CharField(max_length=64, primary_key=True)
    partytype = models.CharField(max_length=20, db_column='partyType')  # DEALER, DISTRIBUTOR
    partyid = models.CharField(max_length=100, db_column='partyId')
    partyname = models.CharField(max_length=255, db_column='partyName')
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', blank=True, null=True, db_constraint=False)
    date = models.DateField()
    vouchertype = models.CharField(max_length=30, db_column='voucherType')  # SALES, PAYMENT, SALES_RETURN, GENERAL_JV, DISCOUNT, OPENING_BALANCE
    voucherno = models.CharField(max_length=100, db_column='voucherNo', blank=True, null=True)
    debit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    credit = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    narration = models.TextField(blank=True, null=True)
    source = models.CharField(max_length=30, default='MANUAL')  # MANUAL, EXCEL_IMPORT, BUSY
    createdby = models.CharField(max_length=100, db_column='createdBy', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)

    class Meta:
        db_table = 'PartyManualLedgerEntry'



class Activitylog(models.Model):
    id = models.TextField(primary_key=True)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', blank=True, null=True, db_constraint=False)
    user_email = models.TextField(db_column='userEmail', blank=True, null=True)
    user_name = models.TextField(db_column='userName', blank=True, null=True)
    user_role = models.TextField(db_column='userRole', blank=True, null=True)
    log_type = models.TextField(db_column='logType', default='ACTION')  # ACTION, ERROR, PERMISSION, WARN
    feature = models.TextField(default='General')
    action = models.TextField()
    details_json = models.TextField(db_column='detailsJson', blank=True, null=True)
    ip_address = models.TextField(db_column='ipAddress', blank=True, null=True)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)

    class Meta:
        db_table = 'ActivityLog'
        indexes = [
            models.Index(fields=['log_type', 'createdat'], name='idx_actlog_type_date'),
            models.Index(fields=['user_email', 'createdat'], name='idx_actlog_user_date'),
        ]

class LedgerRequest(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('REJECTED', 'Rejected'),
    )
    DOC_CHOICES = (
        ('LEDGER', 'Ledger'),
        ('BILL', 'Bill'),
        ('PRICELIST', 'Latest Price List'),
        ('OTHER', 'Other'),
    )
    
    party_code = models.CharField(max_length=100)
    party_name = models.CharField(max_length=255)
    requested_by = models.ForeignKey('core.User', on_delete=models.SET_NULL, null=True, db_constraint=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # New Document Request Fields
    document_type = models.CharField(max_length=20, choices=DOC_CHOICES, default='LEDGER')
    other_document_name = models.CharField(max_length=255, null=True, blank=True)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    
    requested_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Admin uploads file when fulfilling
    file_url = models.URLField(max_length=500, null=True, blank=True)
    file_name = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'LedgerRequest'


class PaymentReceipt(models.Model):
    id = models.TextField(primary_key=True)
    party_id = models.TextField(db_column='partyId')
    party_name = models.TextField(db_column='partyName')
    party_type = models.CharField(max_length=50, default='DEALER') # DEALER or DISTRIBUTOR
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    payment_mode = models.CharField(max_length=50) # UPI, NEFT, CHEQUE, CASH
    photo_url = models.URLField(max_length=500, null=True, blank=True)
    status = models.CharField(max_length=20, default='PENDING') # PENDING, VERIFIED, REJECTED
    remarks = models.TextField(null=True, blank=True)
    
    submitted_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='submittedById', db_constraint=False, related_name='submitted_payments')
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updated_at = models.DateTimeField(db_column='updatedAt', default=timezone.now)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='verifiedById', db_constraint=False, null=True, blank=True, related_name='verified_payments')

    class Meta:
        db_table = 'PaymentReceipt'


class CreditNoteDiscountRequest(models.Model):
    TYPE_CHOICES = (
        ('CREDIT_NOTE', 'Credit Note'),
        ('DISCOUNT', 'Discount'),
    )
    STATUS_CHOICES = (
        ('PENDING', 'Pending SuperAdmin Approval'),
        ('APPROVED', 'Approved & Synced to Ledger'),
        ('REJECTED', 'Rejected'),
    )

    id = models.TextField(primary_key=True)
    request_id = models.CharField(max_length=100, unique=True)
    party_type = models.CharField(max_length=50, default='DEALER')
    party_id = models.TextField(db_column='partyId')
    party_name = models.TextField(db_column='partyName')
    request_type = models.CharField(max_length=50, choices=TYPE_CHOICES, default='CREDIT_NOTE')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.TextField()
    related_order_id = models.CharField(max_length=100, blank=True, null=True)
    invoice_number = models.CharField(max_length=100, blank=True, null=True)
    photo_url = models.URLField(max_length=500, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')

    requested_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='requestedById', db_constraint=False, related_name='requested_cns')
    requested_at = models.DateTimeField(default=timezone.now)

    reviewed_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='reviewedById', db_constraint=False, null=True, blank=True, related_name='reviewed_cns')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True, null=True)
    accounting_narration = models.TextField(blank=True, null=True)

    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'CreditNoteDiscountRequest'
        indexes = [
            models.Index(fields=['party_id', 'status'], name='idx_cndisc_party_stat'),
            models.Index(fields=['request_type', 'status'], name='idx_cndisc_type_stat'),
        ]

class PartyOnboardingRequest(models.Model):
    id = models.TextField(primary_key=True)
    party_type = models.CharField(max_length=50, default='DEALER') # DEALER or DISTRIBUTOR
    party_name = models.CharField(max_length=255)
    city_or_area = models.CharField(max_length=255)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    address = models.TextField()
    phone = models.CharField(max_length=50)
    email = models.EmailField(blank=True, null=True)
    contact_person = models.CharField(max_length=255)
    
    # Document URLs (Cloudinary)
    doc_aadhaar_front = models.URLField(max_length=500, blank=True, null=True)
    doc_aadhaar_back = models.URLField(max_length=500, blank=True, null=True)
    doc_pan = models.URLField(max_length=500, blank=True, null=True)
    doc_gst = models.URLField(max_length=500, blank=True, null=True)
    doc_address_proof = models.URLField(max_length=500, blank=True, null=True)
    doc_udhyam = models.URLField(max_length=500, blank=True, null=True)
    doc_security_cheques = models.JSONField(default=list, blank=True)
    doc_person_photo = models.URLField(max_length=500, blank=True, null=True)
    doc_showroom_photos = models.JSONField(default=list, blank=True)
    doc_signed_form = models.JSONField(default=list, blank=True, null=True)
    
    status = models.CharField(max_length=20, default='PENDING') # PENDING, APPROVED, REJECTED
    remarks = models.TextField(blank=True, null=True)
    extended_data = models.JSONField(default=dict, blank=True)
    
    created_party_id = models.TextField(blank=True, null=True) # ID of the created Dealer/Distributor after approval
    
    submitted_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='submittedById', db_constraint=False, related_name='submitted_onboardings')
    reviewed_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='reviewedById', db_constraint=False, related_name='reviewed_onboardings', blank=True, null=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    
    created_at = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updated_at = models.DateTimeField(db_column='updatedAt', default=timezone.now)
    reviewed_at = models.DateTimeField(db_column='reviewedAt', blank=True, null=True)

    class Meta:
        db_table = 'PartyOnboardingRequest'


class Estimate(models.Model):
    id = models.TextField(primary_key=True)
    estimateid = models.TextField(db_column='estimateId', unique=True)
    date = models.DateTimeField(default=timezone.now)
    partyname = models.TextField(db_column='partyName', blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    gst = models.CharField(max_length=50, blank=True, null=True)
    contact = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    narration = models.TextField(blank=True, null=True)
    grandtotal = models.FloatField(db_column='grandTotal', default=0.0)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', db_constraint=False)
    soemail = models.ForeignKey('core.User', models.DO_NOTHING, db_column='soEmail', to_field='email', blank=True, null=True, db_constraint=False)

    class Meta:
        db_table = 'Estimate'

class EstimateItem(models.Model):
    id = models.TextField(primary_key=True)
    estimateid = models.ForeignKey(Estimate, models.DO_NOTHING, db_column='estimateId', db_constraint=False, related_name='items')
    productid = models.ForeignKey('Product', models.DO_NOTHING, db_column='productId', db_constraint=False)
    qty = models.IntegerField()
    price = models.FloatField()
    total = models.FloatField()
    itemremark = models.TextField(db_column='itemRemark', blank=True, null=True)

    class Meta:
        db_table = 'EstimateItem'
        indexes = [
            models.Index(fields=['estimateid', 'productid'], name='idx_estitem_est_prod'),
        ]


class LeavePolicy(models.Model):
    FREQUENCY_CHOICES = (
        ('YEARLY', 'Yearly'),
        ('HALF_YEARLY', 'Half Yearly'),
        ('QUARTERLY', 'Quarterly'),
        ('BI_MONTHLY', 'Bi-Monthly'),
        ('MONTHLY', 'Monthly'),
    )
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False, null=True, blank=True)
    leavetype = models.ForeignKey(LeaveType, models.DO_NOTHING, db_column='leaveTypeId', db_constraint=False)
    department = models.ForeignKey(HRDepartment, models.DO_NOTHING, db_column='departmentId', db_constraint=False, null=True, blank=True)
    designation = models.ForeignKey(HRDesignation, models.DO_NOTHING, db_column='designationId', db_constraint=False, null=True, blank=True)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='YEARLY')
    days_to_allocate = models.FloatField(default=0.0)
    is_active = models.BooleanField(default=True)
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'LeavePolicy'


class LeaveAllocationLog(models.Model):
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False, null=True, blank=True)
    policy = models.ForeignKey(LeavePolicy, models.DO_NOTHING, db_column='policyId', db_constraint=False)
    allocation_date = models.DateField()
    period_identifier = models.CharField(max_length=50) # e.g. '2023-01' or '2023-YEAR'
    createdat = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'LeaveAllocationLog'
        unique_together = (('policy', 'period_identifier'),)


class DailyTravelLog(models.Model):
    id = models.TextField(primary_key=True)
    user = models.ForeignKey(User, models.DO_NOTHING, db_column='userId', db_constraint=False)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    date = models.DateField()
    vehicle_type = models.CharField(max_length=20, default='BIKE')  # BIKE, CAR, OTHER
    start_km = models.FloatField(default=0.0)
    end_km = models.FloatField(null=True, blank=True)
    total_km = models.FloatField(default=0.0)
    start_photo = models.TextField(blank=True, null=True)
    end_photo = models.TextField(blank=True, null=True)
    start_time = models.DateTimeField(blank=True, null=True)
    end_time = models.DateTimeField(blank=True, null=True)
    start_location = models.TextField(blank=True, null=True)
    end_location = models.TextField(blank=True, null=True)
    so_notes = models.TextField(blank=True, null=True)
    visit_summary = models.TextField(blank=True, null=True)
    collection_summary = models.TextField(blank=True, null=True)
    order_summary = models.TextField(blank=True, null=True)

    # HR Verification & Correction
    status = models.CharField(max_length=20, default='PENDING')  # PENDING, APPROVED, REJECTED
    approved_km = models.FloatField(null=True, blank=True)
    hr_notes = models.TextField(blank=True, null=True)
    verified_by = models.ForeignKey(User, models.DO_NOTHING, db_column='verifiedBy', db_constraint=False, null=True, blank=True, related_name='verified_travel_logs')
    verified_at = models.DateTimeField(blank=True, null=True)

    # Admin Override & Offline Manual Fallback
    is_admin_edited = models.BooleanField(default=False)
    is_manual_entry = models.BooleanField(default=False)
    admin_notes = models.TextField(blank=True, null=True)
    edited_by_admin_name = models.CharField(max_length=255, blank=True, null=True)

    # Tour Plan vs Actual Auto-Evaluation Metrics
    total_stops_planned = models.IntegerField(default=0)
    total_stops_visited = models.IntegerField(default=0)
    total_target_bags = models.FloatField(default=0.0)
    total_actual_bags = models.FloatField(default=0.0)
    total_target_amount = models.FloatField(default=0.0)
    total_actual_amount = models.FloatField(default=0.0)
    total_target_collection = models.FloatField(default=0.0)
    total_actual_collection = models.FloatField(default=0.0)
    target_achievement_pct = models.FloatField(default=0.0)
    performance_rating = models.CharField(max_length=30, default='PENDING')  # OUTSTANDING, TARGET_ACHIEVED, PARTIAL, UNDERPERFORMED, PENDING

    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)

    class Meta:
        db_table = 'DailyTravelLog'
        unique_together = (('user', 'date'),)


class DailyTourPlanStop(models.Model):
    id = models.TextField(primary_key=True)
    travel_log = models.ForeignKey(DailyTravelLog, models.CASCADE, related_name='stops', null=True, blank=True)
    user = models.ForeignKey(User, models.DO_NOTHING, db_column='userId', db_constraint=False)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    date = models.DateField()
    stop_order = models.IntegerField(default=1)
    is_unplanned = models.BooleanField(default=False)  # Spot visit added on the fly

    # Dealer / Counter details
    dealer_id = models.TextField(blank=True, null=True)
    dealer_name = models.CharField(max_length=255)
    dealer_location = models.CharField(max_length=255, blank=True, null=True)

    # Planned Agenda & Targets
    visit_purpose = models.CharField(max_length=255, default='ORDER')  # e.g. ORDER, PAYMENT, OTHER
    target_order_bags = models.FloatField(default=0.0)
    target_order_value = models.FloatField(default=0.0)
    target_collection_value = models.FloatField(default=0.0)
    plan_notes = models.TextField(blank=True, null=True)

    # Actual Execution & Outcome (Reconciled at Day End)
    visited = models.BooleanField(default=False)
    actual_order_bags = models.FloatField(default=0.0)
    actual_order_value = models.FloatField(default=0.0)
    actual_collection_value = models.FloatField(default=0.0)
    actual_status = models.CharField(max_length=40, default='PENDING')  # COMPLETED, PARTIALLY_FULFILLED, NOT_FULFILLED, CONVERTED_NEW_DEALER, SKIPPED, PENDING
    shortfall_reason = models.CharField(max_length=150, blank=True, null=True)
    actual_notes = models.TextField(blank=True, null=True)
    visit_photo = models.TextField(blank=True, null=True)
    gps_location = models.CharField(max_length=255, blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    next_visit_date = models.DateField(blank=True, null=True)

    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)

    class Meta:
        db_table = 'DailyTourPlanStop'
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['companyid', 'date']),
        ]


class SalesTarget(models.Model):
    id = models.TextField(primary_key=True)
    companyid = models.ForeignKey(Company, models.DO_NOTHING, db_column='companyId', db_constraint=False)
    user = models.ForeignKey('core.User', models.DO_NOTHING, db_column='userId', related_name='sales_targets', db_constraint=False)

    # Periodicity
    period_type = models.CharField(max_length=20, default='MONTHLY')  # 'MONTHLY', 'QUARTERLY', 'YEARLY'
    fiscal_year = models.CharField(max_length=20, default='2026-2027')  # e.g., '2026-2027'
    month = models.IntegerField(default=1)  # 1 to 12 (0 for full year)
    quarter = models.IntegerField(blank=True, null=True)  # 1 to 4

    # Financial & Volume Pillars
    target_revenue = models.FloatField(default=0.0)  # Total sales revenue target in Rs
    target_bags = models.FloatField(default=0.0)     # Total volume target in bags/units
    target_collection = models.FloatField(default=0.0)  # Payment recovery target in Rs

    # Channel Split (Dealer vs Non-Dealer)
    target_dealer_revenue = models.FloatField(default=0.0)
    target_dealer_bags = models.FloatField(default=0.0)
    target_non_dealer_revenue = models.FloatField(default=0.0)
    target_non_dealer_bags = models.FloatField(default=0.0)

    # Field Activity KPIs
    target_visits = models.IntegerField(default=0)          # Dealer/Counter visits target
    target_new_dealers = models.IntegerField(default=0)     # Onboarding target
    target_travel_days = models.IntegerField(default=22)    # Field discipline target

    # Product & Category Breakdown (Structured JSON)
    category_targets = models.JSONField(default=list, blank=True)
    product_targets = models.JSONField(default=list, blank=True)

    # Dynamic Custom Targets with Custom UOMs (e.g. Site Visits, Project Visits, Mason Meets, Epoxy pkts)
    # Format: [{"id": "...", "name": "Site Visits", "uom": "visits", "target_val": 40, "incentive_rate": 50}, ...]
    custom_targets = models.JSONField(default=list, blank=True)

    # Enterprise Tiered Incentive Matrix & Slabs
    # Format: [{"min_pct": 80, "max_pct": 99, "rate_per_bag": 3.0, "label": "Base Tier"}, ...]
    incentive_slabs = models.JSONField(default=list, blank=True)
    new_dealer_bounty = models.FloatField(default=500.0)  # Flat Rs per onboarded dealer
    min_collection_pct_for_incentive = models.FloatField(default=70.0)  # Gatekeeper threshold

    # Legacy / Flat Incentive Commission Rules
    min_achievement_pct_for_incentive = models.FloatField(default=80.0)
    incentive_per_bag = models.FloatField(default=0.0)
    incentive_pct_on_revenue = models.FloatField(default=0.0)


    # Metadata & Tracking
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey('core.User', models.SET_NULL, blank=True, null=True, related_name='created_targets', db_constraint=False)
    createdat = models.DateTimeField(db_column='createdAt', default=timezone.now)
    updatedat = models.DateTimeField(db_column='updatedAt', default=timezone.now)

    class Meta:
        db_table = 'SalesTarget'
        unique_together = (('companyid', 'user', 'period_type', 'fiscal_year', 'month'),)
        indexes = [
            models.Index(fields=['companyid', 'fiscal_year', 'month']),
            models.Index(fields=['user', 'fiscal_year', 'month']),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = str(uuid.uuid4())
        self.updatedat = timezone.now()
        super().save(*args, **kwargs)


class RtgsPaymentRequest(models.Model):
    PAYMENT_MODES = [
        ('RTGS', 'Axis Bank RTGS / NEFT'),
        ('AUTO_DEBIT', 'Direct Bank / Auto-Debit / Portal'),
        ('EXCEPTIONAL_CASH', 'Exceptional Cash Voucher')
    ]

    EXPENSE_HEADS = [
        ('FREIGHT_OUTWARD', 'Outward Freight / Tempo / Transport'),
        ('FREIGHT_INWARD', 'Inward Freight (RM Transport)'),
        ('ELECTRICITY_POWER', 'Electricity & Power (DGVCL)'),
        ('PLANT_MAINTENANCE', 'Machinery Repair, Maintenance & Spares'),
        ('FACTORY_RENT', 'Factory / Godown Rent'),
        ('DIESEL_FUEL', 'Diesel / Generator / Forklift Fuel'),
        ('HAMALI_CONTRACT', 'Loading / Unloading (Hamali) & Contract Labour'),
        ('FACTORY_CONSUMABLES', 'Factory Consumables, Safety & Lab'),
        ('COUPONS_SCHEMES', 'Coupons, Mason Tokens & Dealer Schemes'),
        ('ADMIN_OFFICE', 'Admin, Office, Stationery & Utilities'),
        ('PROFESSIONAL_FEES', 'CA, GST, Legal & Audit Fees'),
        ('INSURANCE_COMPLIANCE', 'Insurance, Licenses & Statutory'),
        ('BANK_INTEREST', 'Bank Charges, CC/OD & Loan Interest'),
        ('RAW_MATERIAL', 'Raw Material / Supplier Payment (Non-P&L)'),
        ('STAFF_SALARY', 'Staff Salary / Advance (Non-P&L)'),
        ('CAPEX_ASSET', 'Capital Asset / Machinery Purchase (CapEx)'),
        ('DEPOSIT_TRANSFER', 'Deposit / Self Transfer / Director Drawing'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Director Approval'),
        ('APPROVED', 'Approved (Ready for Payment / PDF Unlocked)'),
        ('PAID', 'Paid (UTR Confirmed)'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled / Bounced')
    ]

    id = models.TextField(primary_key=True)
    approval_code = models.CharField(max_length=40, unique=True)
    payment_mode = models.CharField(max_length=30, default='RTGS', choices=PAYMENT_MODES)
    payee_category = models.CharField(max_length=30, default='SUPPLIER')
    beneficiary_name = models.CharField(max_length=255)
    bank_name = models.CharField(max_length=255, blank=True, default='')
    account_number = models.CharField(max_length=100, blank=True, default='')
    ifsc_code = models.CharField(max_length=50, blank=True, default='')
    branch = models.CharField(max_length=255, blank=True, default='NAVSARI')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_head = models.CharField(max_length=60, default='RAW_MATERIAL', choices=EXPENSE_HEADS)
    split_lines = models.JSONField(blank=True, default=list)
    bill_date = models.DateField(default=timezone.now)
    payment_date = models.DateField(default=timezone.now)
    bill_number = models.CharField(max_length=120, blank=True, null=True)
    cheque_number = models.CharField(max_length=100, blank=True, null=True)
    narration = models.TextField(blank=True, default='')
    is_emergency_post_approval = models.BooleanField(default=False)
    exception_reason = models.TextField(blank=True, null=True)
    bill_photo_url = models.URLField(max_length=500, blank=True, null=True)
    status = models.CharField(max_length=20, default='PENDING', choices=STATUS_CHOICES)
    utr_number = models.CharField(max_length=120, blank=True, null=True)
    busy_voucher_no = models.CharField(max_length=100, blank=True, null=True)
    source = models.CharField(max_length=40, default='HUB_SINGLE')
    company_account = models.CharField(max_length=100, blank=True, default='')
    company_bank = models.CharField(max_length=100, blank=True, default='AXIS BANK')
    requested_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    review_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    companyid = models.ForeignKey('core.Company', on_delete=models.DO_NOTHING, db_column='companyId', db_constraint=False)
    requested_by = models.ForeignKey('core.User', on_delete=models.DO_NOTHING, db_column='requestedById', related_name='requested_rtgs', db_constraint=False)
    reviewed_by = models.ForeignKey('core.User', on_delete=models.DO_NOTHING, db_column='reviewedById', blank=True, null=True, related_name='reviewed_rtgs', db_constraint=False)

    class Meta:
        db_table = 'RtgsPaymentRequest'
        indexes = [
            models.Index(fields=['companyid', 'status'], name='idx_rtgs_comp_stat'),
            models.Index(fields=['companyid', 'bill_date'], name='idx_rtgs_comp_bdate'),
            models.Index(fields=['expense_head', 'status'], name='idx_rtgs_head_stat'),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.approval_code:
            today_str = timezone.now().strftime('%Y%m%d')
            self.approval_code = f"RTGS-{today_str}-{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)


class DailyPlanTask(models.Model):
    """Per-user daily to-do / next-day plan item with actual execution & miss tracking."""
    id = models.TextField(primary_key=True)
    user = models.ForeignKey('core.User', models.DO_NOTHING, db_column='userId', related_name='daily_plan_tasks', db_constraint=False)
    assigned_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='assignedById', blank=True, null=True, related_name='assigned_plan_tasks', db_constraint=False)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', blank=True, null=True, db_constraint=False)
    plan_date = models.DateField(db_index=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    category = models.CharField(max_length=50, default='GENERAL')
    priority = models.CharField(max_length=20, default='MEDIUM')  # HIGH, MEDIUM, LOW
    planned_hours = models.FloatField(default=1.0)
    status = models.CharField(max_length=30, default='PLANNED')  # PLANNED, IN_PROGRESS, COMPLETED, PARTIAL, NOT_DONE, CARRIED_FORWARD
    actual_outcome = models.TextField(blank=True, null=True)
    miss_tag = models.CharField(max_length=50, blank=True, null=True)
    miss_reason = models.CharField(max_length=255, blank=True, null=True)
    actual_hours = models.FloatField(default=0.0)
    carried_from_id = models.TextField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'DailyPlanTask'
        indexes = [
            models.Index(fields=['user', 'plan_date'], name='idx_dpt_user_date'),
            models.Index(fields=['companyid', 'plan_date'], name='idx_dpt_comp_date'),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = str(uuid.uuid4())
        super().save(*args, **kwargs)


class DailyRecurringTask(models.Model):
    """Recurring daily checklist template that can auto-populate into each day's plan."""
    id = models.TextField(primary_key=True)
    user = models.ForeignKey('core.User', models.DO_NOTHING, db_column='userId', related_name='recurring_plan_tasks', db_constraint=False)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', blank=True, null=True, db_constraint=False)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    category = models.CharField(max_length=50, default='GENERAL')
    priority = models.CharField(max_length=20, default='MEDIUM')
    planned_hours = models.FloatField(default=1.0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'DailyRecurringTask'
        indexes = [
            models.Index(fields=['user', 'active'], name='idx_drt_user_act'),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = str(uuid.uuid4())
        super().save(*args, **kwargs)


class DailyWorkReport(models.Model):
    """End-of-day work report prepared by a user summarizing what they actually did."""
    id = models.TextField(primary_key=True)
    user = models.ForeignKey('core.User', models.DO_NOTHING, db_column='userId', related_name='daily_work_reports', db_constraint=False)
    companyid = models.ForeignKey('core.Company', models.DO_NOTHING, db_column='companyId', blank=True, null=True, db_constraint=False)
    report_date = models.DateField(db_index=True)
    summary = models.TextField(blank=True, null=True)
    unplanned_work = models.TextField(blank=True, null=True)
    blockers = models.TextField(blank=True, null=True)
    tomorrow_focus = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, default='DRAFT')  # DRAFT, SUBMITTED
    submitted_at = models.DateTimeField(blank=True, null=True)
    planned_count = models.IntegerField(default=0)
    completed_count = models.IntegerField(default=0)
    partial_count = models.IntegerField(default=0)
    not_done_count = models.IntegerField(default=0)
    completion_rate = models.FloatField(default=0.0)
    erp_snapshot = models.JSONField(default=dict, blank=True)
    reviewed_by = models.ForeignKey('core.User', models.DO_NOTHING, db_column='reviewedById', blank=True, null=True, related_name='reviewed_work_reports', db_constraint=False)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    manager_rating = models.IntegerField(blank=True, null=True)
    manager_comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'DailyWorkReport'
        unique_together = (('user', 'report_date'),)
        indexes = [
            models.Index(fields=['companyid', 'report_date'], name='idx_dwr_comp_date'),
        ]

    def save(self, *args, **kwargs):
        if not self.id:
            self.id = str(uuid.uuid4())
        super().save(*args, **kwargs)



