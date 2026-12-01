from django.db import migrations


def sync_stale_opening_stock(apps, schema_editor):
    """
    Soft-delete any active OPENING_STOCK Stocktransaction rows where the product's
    primary warehouse openingstock is 0 (fixes legacy edits before ProductViewSet.update
    synced Stocktransaction).
    """
    Stocktransaction = apps.get_model('api', 'Stocktransaction')
    stale_txs = Stocktransaction.objects.filter(
        transactiontype='OPENING_STOCK',
        is_deleted=False,
    ).select_related('productid')

    to_delete_ids = []
    for tx in stale_txs:
        prod = tx.productid
        if not prod:
            continue
        if (prod.openingstock or 0) <= 0 and (
            tx.warehouseid_id is None or tx.warehouseid_id == prod.warehouseid_id
        ):
            to_delete_ids.append(tx.id)

    if to_delete_ids:
        Stocktransaction.objects.filter(id__in=to_delete_ids).update(
            is_deleted=True,
            delete_reason='Auto-synced stale OPENING_STOCK where Product.openingstock=0',
        )


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0053_daily_planner_models'),
    ]

    operations = [
        migrations.RunPython(sync_stale_opening_stock, migrations.RunPython.noop),
    ]
