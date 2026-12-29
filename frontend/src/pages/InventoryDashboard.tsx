import React, { useState, useEffect, useMemo } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useData } from '@/contexts/DataContext';
import apiClient, { api } from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '@/components/ui/dialog';
import { Package, CheckCircle, AlertTriangle, Truck, ShoppingBag, XCircle, Users, Star, Warehouse, Search, ChevronDown, ChevronRight, Clock, Eye, Trash2, X } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { motion } from 'framer-motion';
import { useToast } from '@/hooks/use-toast';
import { usePermissions } from '@/hooks/usePermissions';
import { Navigate, Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useWarehouse } from '@/contexts/WarehouseContext';
import { useStocksByWarehouse } from '@/hooks/inventory/useStock';
import { OrderStatus, Order } from '@/types';
import { orderService } from '@/api/services/order.service';
import { PDFGenerator } from '@/components/PDF/PDFGenerator';
import { UserAuditTag } from '@/components/UserAuditTag';
import { ViewOrderModal } from '@/components/ViewOrderModal';
import { DeleteOrderModal } from '@/components/DeleteOrderModal';
import { ProductDemandDetailModal, DemandProductInfo } from '@/components/ProductDemandDetailModal';

const statusStyles: Record<string, string> = {
  Pending: 'bg-yellow-100 text-yellow-700 border-yellow-200',
  Approved: 'bg-blue-100 text-blue-700 border-blue-200',
  'Partially Dispatched': 'bg-violet-100 text-violet-700 border-violet-200',
  Dispatched: 'bg-purple-100 text-purple-700 border-purple-200',
  Completed: 'bg-green-100 text-green-700 border-green-200',
  Cancelled: 'bg-red-100 text-red-700 border-red-200',
  Returned: 'bg-orange-100 text-orange-700 border-orange-200',
  'Partially Returned': 'bg-amber-100 text-amber-700 border-amber-200',
};

const getDeliveryUrgency = (dateStr?: string) => {
  if (!dateStr) return null;
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const target = new Date(dateStr);
  target.setHours(0, 0, 0, 0);
  const diffTime = target.getTime() - today.getTime();
  const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  
  const formattedDate = target.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });

  if (diffDays < 0) {
    return {
      label: `🔥 Overdue by ${Math.abs(diffDays)}d (${formattedDate})`,
      shortLabel: `🔥 Overdue ${Math.abs(diffDays)}d`,
      days: diffDays,
      status: 'overdue' as const,
      color: 'bg-rose-100 text-rose-800 dark:bg-rose-950/40 dark:text-rose-300 border-rose-300 animate-pulse',
      badge: 'Overdue'
    };
  }
  if (diffDays === 0) {
    return {
      label: `🔥 Deliver Today (${formattedDate})`,
      shortLabel: `🔥 Due Today`,
      days: diffDays,
      status: 'today' as const,
      color: 'bg-rose-100 text-rose-800 dark:bg-rose-950/40 dark:text-rose-300 border-rose-300 font-bold',
      badge: 'Today'
    };
  }
  if (diffDays <= 3) {
    return {
      label: `⚡ Due in ${diffDays}d (${formattedDate})`,
      shortLabel: `⚡ Due in ${diffDays}d`,
      days: diffDays,
      status: 'urgent' as const,
      color: 'bg-amber-100 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border-amber-300 font-semibold',
      badge: 'Urgent'
    };
  }
  return {
    label: `📅 ${formattedDate} (${diffDays}d)`,
    shortLabel: `📅 ${formattedDate}`,
    days: diffDays,
    status: 'normal' as const,
    color: 'bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300 border-blue-200',
    badge: 'Scheduled'
  };
};

const InventoryDashboard: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { activeWarehouseId } = useWarehouse();
  const { data: stocksByWarehouse = {} } = useStocksByWarehouse();
  const { orders, products, warehouses, updateOrderStatus, dispatchOrder, updateOrderItems, deleteOrder, dealers, loading: dataLoading, refreshAll } = useData();
  const { can } = usePermissions();
  const { toast } = useToast();

  const handleAssignWarehouse = async (orderId: string, warehouseId: string) => {
    try {
      const wh = warehouseMaps.byId.get(String(warehouseId));
      await updateOrderItems(orderId, { assignedWarehouse: Number(warehouseId) });
      toast({
        title: 'Warehouse Assigned',
        description: `Order ${orderId} allocated to warehouse "${wh?.name || warehouseId}".`,
      });
    } catch (err: any) {
      toast({
        title: 'Allocation Failed',
        description: err.message || 'An error occurred.',
        variant: 'destructive',
      });
    }
  };
  const [confirmOrder, setConfirmOrder] = useState<{
    id: string;
    action: OrderStatus;
    reason?: string;
    action_date?: string;
    action_time?: string;
    invoiceDetails?: string;
    warehouseDetails?: string;
    vehicleDetails?: string;
    driverName?: string;
    driverMobile?: string;
    subAction?: 'Reject' | 'Cancel';
  } | null>(null);

  const [viewOrder, setViewOrder] = useState<Order | null>(null);
  const [selectedDemandProduct, setSelectedDemandProduct] = useState<DemandProductInfo | null>(null);
  const [deletingOrder, setDeletingOrder] = useState<{ id: string; orderId: string; partyName?: string } | null>(null);
  
  const [dispatchItems, setDispatchItems] = useState<Record<string, number>>({});
  const [returnItems, setReturnItems] = useState<Record<string, number>>({});

  const [boms, setBoms] = useState<any[]>([]);
  const [loadingBoms, setLoadingBoms] = useState<boolean>(true);
  const [orderSearchTerm, setOrderSearchTerm] = useState('');
  const [searchParams] = useSearchParams();
  const [orderStatusFilter, setOrderStatusFilter] = useState<'ALL' | 'URGENT' | 'APPROVED' | 'UNAPPROVED' | 'DISPATCHED'>(() => {
    const tab = searchParams.get('tab');
    if (tab && ['ALL', 'URGENT', 'APPROVED', 'UNAPPROVED', 'DISPATCHED'].includes(tab)) {
      return tab as any;
    }
    return 'ALL';
  });

  useEffect(() => {
    const tab = searchParams.get('tab');
    if (tab && ['ALL', 'URGENT', 'APPROVED', 'UNAPPROVED', 'DISPATCHED'].includes(tab)) {
      setOrderStatusFilter(tab as any);
    }
  }, [searchParams]);
  const [productSearchTerm, setProductSearchTerm] = useState('');
  const [productDemandFilter, setProductDemandFilter] = useState<'ALL' | 'DEFICIT' | 'READY'>('ALL');
  const [expandedOrders, setExpandedOrders] = useState<Set<string>>(new Set());

  useEffect(() => {
    let active = true;
    const fetchBoms = async () => {
      try {
        const res = await api.get<any>('/bom');
        if (active) {
          const list = res && res.data && res.data.data ? res.data.data : (res && res.data ? res.data : (Array.isArray(res) ? res : []));
          setBoms(list);
        }
      } catch (err) {
        console.error('Failed to load BOMs:', err);
      } finally {
        if (active) {
          setLoadingBoms(false);
        }
      }
    };
    fetchBoms();
    return () => {
      active = false;
    };
  }, []);

  const productMaps = React.useMemo(() => {
    const byId = new Map();
    const byCode = new Map();
    const byName = new Map();
    for (const p of products) {
      if (p.id) byId.set(p.id, p);
      if (p.productCode) byCode.set(p.productCode, p);
      if (p.product_code) byCode.set(p.product_code, p);
      if (p.name) byName.set(p.name, p);
      if (p.productName) byName.set(p.productName, p);
      if (p.product_name) byName.set(p.product_name, p);
    }
    return { byId, byCode, byName };
  }, [products]);

  const warehouseMaps = React.useMemo(() => {
    const byId = new Map();
    const byName = new Map();
    for (const w of warehouses) {
      if (w.id) byId.set(String(w.id), w);
      if (w.name) byName.set(w.name, w);
    }
    return { byId, byName };
  }, [warehouses]);

  const bomMaps = React.useMemo(() => {
    const byProductId = new Map();
    const byProductCode = new Map();
    const byName = new Map();
    for (const b of boms) {
      if (b.productId) byProductId.set(b.productId, b);
      if (b.productCode) byProductCode.set(b.productCode, b);
      if (b.name) {
        byName.set(b.name, b);
        if (b.name.startsWith('BOM for ')) {
          byName.set(b.name.substring(8), b);
        }
      }
      if (b.productName) byName.set(b.productName, b);
    }
    return { byProductId, byProductCode, byName };
  }, [boms]);

  // Helper to check stock shortage for an order (scoped to assigned warehouse if allocated)
  const getWhAvailableStock = React.useCallback((prod: any, prodId: any, prodName: any, orderWh: any) => {
    let targetWhId = null;
    if (orderWh && orderWh !== 'GLOBAL') {
      const whObj = warehouseMaps.byId.get(String(orderWh)) || warehouseMaps.byName.get(String(orderWh));
      targetWhId = whObj ? String(whObj.id) : String(orderWh);
    } else if (activeWarehouseId && activeWarehouseId !== 'GLOBAL') {
      targetWhId = String(activeWarehouseId);
    }

    const pId = prod?.id || prodId;
    const pName = prod?.name || prod?.productName || prodName;
    const pSku = prod?.productCode || prod?.sku;

    if (stocksByWarehouse && Object.keys(stocksByWarehouse).length > 0) {
      if (targetWhId) {
        const whMap = stocksByWarehouse[targetWhId] || (orderWh ? stocksByWarehouse[String(orderWh)] : null);
        if (whMap) {
          if (pId && whMap[pId] !== undefined) return whMap[pId];
          if (pSku && whMap[pSku] !== undefined) return whMap[pSku];
          if (pName && whMap[pName] !== undefined) return whMap[pName];
          return 0;
        }
      } else {
        // Global stock: sum across all warehouses
        let total = 0;
        for (const whId in stocksByWarehouse) {
          const whMap = stocksByWarehouse[whId];
          if (pId && whMap[pId] !== undefined) {
            total += whMap[pId];
          } else if (pSku && whMap[pSku] !== undefined) {
            total += whMap[pSku];
          } else if (pName && whMap[pName] !== undefined) {
            total += whMap[pName];
          }
        }
        return total;
      }
    }

    return prod
      ? (prod.availableStock !== undefined ? prod.availableStock : (prod.stockQty !== undefined ? prod.stockQty : 0))
      : 0;
  }, [warehouseMaps, activeWarehouseId, stocksByWarehouse]);

  const checkOrderShortage = React.useCallback((order: any) => {
    const shortages: {
      productId: string;
      productName: string;
      productCode: string;
      requiredQty: number;
      availableStock: number;
      shortageQty: number;
      sourceWarehouse: string;
    }[] = [];
    const finishedGoods: {
      productId: string;
      productName: string;
      requiredQty: number;
      availableStock: number;
      shortageQty: number;
    }[] = [];

    const items = order.items || [];
    let hasFgShortage = false;

    for (const item of items) {
      // Find product by id
      const itemProductId = item.productId || (typeof item.product === 'object' ? item.product?.id : item.product);
      const finishedGood = productMaps.byId.get(itemProductId) 
        || productMaps.byCode.get(item.product) 
        || productMaps.byName.get(item.product);
      
      const fgAvailable = getWhAvailableStock(finishedGood, itemProductId, item.productName || item.product, order.assignedWarehouse);

      const fgRequired = item.qty || 0;
      const fgShortage = Math.max(0, fgRequired - fgAvailable);
      finishedGoods.push({
        productId: finishedGood?.id || itemProductId || '',
        productName: finishedGood?.name || finishedGood?.productName || item.productName || (typeof item.product === 'object' ? item.product?.name || item.product?.productName : item.product) || 'Unknown Product',
        requiredQty: fgRequired,
        availableStock: fgAvailable,
        shortageQty: fgShortage,
      });

      if (finishedGood && fgAvailable >= item.qty) {
        // Stock of finished good is sufficient
        continue;
      }

      hasFgShortage = true;

      // Stock of finished good is NOT sufficient. Check if there's a BOM recipe
      const bom = finishedGood ? (
        bomMaps.byProductId.get(finishedGood.id) ||
        bomMaps.byProductCode.get(finishedGood.productCode) ||
        bomMaps.byProductCode.get(finishedGood.product_code) ||
        bomMaps.byName.get(finishedGood.name)
      ) : null;

      if (bom && bom.items && bom.items.length > 0) {
        // Resolve raw materials from BOM recipe
        for (const bomItem of bom.items) {
          const bomItemQty = bomItem.quantity || bomItem.qty || 0;
          const outputQty = bom.outputQuantity || 1;
          const rawRequired = item.qty * (bomItemQty / outputQty);

          // Find the raw material product in our products list
          const rawMaterialName = bomItem.productName || bomItem.materialName || bomItem.materialname;
          const rawMaterial = productMaps.byId.get(bomItem.productId) 
            || productMaps.byName.get(rawMaterialName);

          const rmAvailable = getWhAvailableStock(rawMaterial, bomItem.productId, rawMaterialName, order.assignedWarehouse);

          const rmShortage = Math.max(0, rawRequired - rmAvailable);

          // Get default warehouse for raw material
          let whName = '—';
          if (rawMaterial && rawMaterial.defaultWarehouseId) {
            const wh = warehouseMaps.byId.get(String(rawMaterial.defaultWarehouseId));
            if (wh) whName = wh.name;
          }

          shortages.push({
            productId: rawMaterial?.id || bomItem.productId || '',
            productName: rawMaterialName || 'Unknown Material',
            productCode: rawMaterial?.productCode || rawMaterial?.product_code || '',
            requiredQty: rawRequired,
            availableStock: rmAvailable,
            shortageQty: rmShortage,
            sourceWarehouse: whName,
          });
        }
      } else {
        // No BOM defined, show the finished good itself
        const shortageQty = item.qty - fgAvailable;

        let whName = '—';
        if (finishedGood && finishedGood.defaultWarehouseId) {
          const wh = warehouseMaps.byId.get(String(finishedGood.defaultWarehouseId));
          if (wh) whName = wh.name;
        }

        shortages.push({
          productId: finishedGood?.id || itemProductId || '',
          productName: finishedGood?.name || finishedGood?.productName || item.productName || (typeof item.product === 'object' ? item.product?.name || item.product?.productName : item.product) || 'Unknown Product',
          productCode: finishedGood?.productCode || finishedGood?.product_code || '',
          requiredQty: item.qty,
          availableStock: fgAvailable,
          shortageQty: shortageQty,
          sourceWarehouse: whName,
        });
      }
    }

    // Determine status
    let status: 'Available' | 'Partial' | 'Unavailable' = 'Available';
    if (hasFgShortage) {
      // If we have shortages of raw materials
      const totalShortageQty = shortages.reduce((acc, s) => acc + s.shortageQty, 0);
      if (totalShortageQty === 0) {
        status = 'Partial'; // Finished goods are short, but we have enough raw materials to make them
      } else {
        // We have raw material shortages. Check if we have at least some stock of short items
        const anyAvailableStock = shortages.some(s => s.availableStock > 0);
        status = anyAvailableStock ? 'Partial' : 'Unavailable';
      }
    }

    return {
      status,
      shortages,
      finishedGoods,
    };
  }, [productMaps, bomMaps, warehouseMaps, getWhAvailableStock]);

  // Only show full-screen loader on initial mount when there is no data loaded yet
  if ((dataLoading || loadingBoms) && orders.length === 0 && products.length === 0) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!can('view_inventory_dashboard')) {
    return <Navigate to="/" replace />;
  }

  const isInventory = user?.role === 'INVENTORY' || user?.role === 'SUPERADMIN' || user?.role === 'ADMIN' || user?.role === 'PRODUCTION';

  // Show orders assigned to the active warehouse, OR unassigned orders so inventory users can view and fulfill them
  const assignedOrders = orders.filter(o => 
    !activeWarehouseId || 
    activeWarehouseId === 'GLOBAL' ||
    o.assignedWarehouse == null || 
    String(o.assignedWarehouse) === String(activeWarehouseId)
  );

  // Actionable orders for pack and dispatch queue (Completed, Cancelled, and Rejected orders are strictly excluded)
  const activeOrders = assignedOrders.filter(o => 
    !['Completed', 'Cancelled', 'Rejected', 'Returned'].includes(o.status)
  );

  const urgentOrders = activeOrders.filter(o => {
    const dDate = o.expectedDeliveryDate || (o as any).expected_delivery_date;
    const urg = getDeliveryUrgency(dDate);
    return urg?.status === 'overdue' || urg?.status === 'today' || urg?.status === 'urgent';
  });

  const approvedOrders = activeOrders.filter(o => o.status === 'Approved');
  const dispatchedOrders = activeOrders.filter(o => ['Dispatched', 'Partially Dispatched', 'Partially Returned'].includes(o.status));
  const unapprovedOrders = activeOrders.filter(o => o.status === 'Pending');

  const urgentOrdersCount = urgentOrders.length;
  const unapprovedOrdersCount = unapprovedOrders.length;
  const approvedOrdersCount = approvedOrders.length;
  const dispatchedOrdersCount = dispatchedOrders.length;
  const activeOrdersCount = activeOrders.length;

  const filterTabs = [
    { key: 'ALL' as const, label: 'All Active', count: activeOrdersCount },
    ...(urgentOrdersCount > 0 ? [{ key: 'URGENT' as const, label: '🔥 Urgent', count: urgentOrdersCount }] : []),
    { key: 'APPROVED' as const, label: 'Approved', count: approvedOrdersCount },
    { key: 'UNAPPROVED' as const, label: 'Unapproved', count: unapprovedOrdersCount },
    { key: 'DISPATCHED' as const, label: 'Dispatched (In Delivery)', count: dispatchedOrdersCount },
  ];

  let filteredQueueOrders = activeOrders;
  if (orderStatusFilter === 'URGENT') {
    filteredQueueOrders = urgentOrders;
  } else if (orderStatusFilter === 'APPROVED') {
    filteredQueueOrders = approvedOrders;
  } else if (orderStatusFilter === 'UNAPPROVED') {
    filteredQueueOrders = unapprovedOrders;
  } else if (orderStatusFilter === 'DISPATCHED') {
    filteredQueueOrders = dispatchedOrders;
  }

  if (orderSearchTerm.trim()) {
    const term = orderSearchTerm.toLowerCase();
    filteredQueueOrders = filteredQueueOrders.filter(o => {
      const oId = (o.orderId || (o as any).order_id || o.id || '').toLowerCase();
      const pName = (o.partyName || (o as any).party_name || '').toLowerCase();
      const sEmail = (o.soEmail || (o as any).so_email || '').toLowerCase();
      const status = (o.status || '').toLowerCase();
      return oId.includes(term) || pName.includes(term) || sEmail.includes(term) || status.includes(term);
    });
  }

  // Prioritize urgent orders at the top of the queue
  filteredQueueOrders = [...filteredQueueOrders].sort((a, b) => {
    const urgA = getDeliveryUrgency(a.expectedDeliveryDate || (a as any).expected_delivery_date);
    const urgB = getDeliveryUrgency(b.expectedDeliveryDate || (b as any).expected_delivery_date);
    const scoreA = urgA ? (urgA.status === 'overdue' ? 3 : urgA.status === 'today' ? 2 : urgA.status === 'urgent' ? 1 : 0) : -1;
    const scoreB = urgB ? (urgB.status === 'overdue' ? 3 : urgB.status === 'today' ? 2 : urgB.status === 'urgent' ? 1 : 0) : -1;
    if (scoreA !== scoreB) return scoreB - scoreA;
    return new Date(b.createdAt || b.date || 0).getTime() - new Date(a.createdAt || a.date || 0).getTime();
  });

  const productDemand = (activeOrders || [])
    .reduce((acc, o) => {
      const oId = o.orderId || (o as any).order_id || o.id || 'Unknown';
      const pName = o.partyName || (o as any).party_name || 'Party';
      const pType = o.partyType || (o as any).party_type || 'Party';
      const oStatus = o.status || 'Pending';
      const so = o.soEmail || (o as any).so_email || '';
      const orderDate = o.date || (o as any).createdAt || '';

      (o.items || []).forEach((item: any) => {
        const itAny = item as any;
        const itemProductId = itAny.productId || itAny.productid_id || (typeof itAny.product === 'object' ? itAny.product?.id : itAny.product);
        const pObj = products.find((p: any) => 
          (itemProductId && (String(p.id) === String(itemProductId) || String(p.productCode) === String(itemProductId))) ||
          (p.name && (p.name === itAny.productName || p.name === itAny.product_name))
        );
        let productName = pObj?.name || pObj?.productName || itAny.productName || itAny.product_name || itAny.name;
        
        if (!productName && itAny.product) {
          if (typeof itAny.product === 'object') {
            productName = itAny.product.name || itAny.product.productName;
          } else if (typeof itAny.product === 'string') {
            productName = itAny.product;
          }
        }
        
        if (typeof productName === 'object' && productName !== null) {
          productName = (productName as any).name || (productName as any).productName || 'Unknown Product';
        }
        
        // Final fallback to ensure it is always a string
        if (!productName || typeof productName !== 'string') {
          productName = String(productName || 'Unknown Product');
        }

        const ordered = Number(item.qty ?? itAny.quantity ?? 0);
        const sent = Number(item.sentQty ?? itAny.sentqty ?? itAny.sent_qty ?? 0);
        const returned = Number(item.returnedQty ?? itAny.returnedqty ?? itAny.returned_qty ?? 0);
        const netSent = Math.max(0, sent - returned);
        const pendingQty = Math.max(0, ordered - netSent);
        if (pendingQty <= 0) return;

        const breakdownEntry = {
          orderId: oId,
          orderDbId: o.id,
          partyName: pName,
          partyType: pType,
          qtyNeeded: pendingQty,
          orderedQty: ordered,
          sentQty: sent,
          status: oStatus,
          soEmail: so,
          date: orderDate,
          rawOrder: o
        };

        const existing = acc.find(a => a.product === productName);
        if (existing) {
          existing.qty += pendingQty;
          existing.orders++;
          existing.orderBreakdown.push(breakdownEntry);
        } else {
          acc.push({
            product: productName,
            qty: pendingQty,
            orders: 1,
            orderBreakdown: [breakdownEntry]
          });
        }
      });
      return acc;
    }, [] as Array<{
      product: string;
      qty: number;
      orders: number;
      orderBreakdown: Array<{
        orderId: string;
        orderDbId?: string;
        partyName: string;
        partyType?: string;
        qtyNeeded: number;
        orderedQty: number;
        sentQty: number;
        status: string;
        soEmail?: string;
        date?: string;
        rawOrder?: any;
      }>;
    }>)
    .sort((a, b) => b.qty - a.qty);

  const enrichedProductDemand = productDemand.map(p => {
    const pObj = products.find((pr: any) => pr.name === p.product || pr.productName === p.product || pr.productCode === p.product);
    const pId = pObj?.id;
    const readyQty = getWhAvailableStock(pObj, pId, p.product, activeWarehouseId);
    const deficit = Math.max(0, p.qty - readyQty);
    return { ...p, readyQty, deficit };
  });

  const deficitDemandCount = enrichedProductDemand.filter(p => p.deficit > 0).length;
  const readyDemandCount = enrichedProductDemand.filter(p => p.deficit === 0).length;

  let filteredProductDemand = enrichedProductDemand;
  if (productSearchTerm.trim()) {
    const term = productSearchTerm.toLowerCase();
    filteredProductDemand = filteredProductDemand.filter(p => p.product.toLowerCase().includes(term));
  }
  if (productDemandFilter === 'DEFICIT') {
    filteredProductDemand = filteredProductDemand.filter(p => p.deficit > 0);
  } else if (productDemandFilter === 'READY') {
    filteredProductDemand = filteredProductDemand.filter(p => p.deficit === 0);
  }

  // Debug log as requested by user
  console.log('Product Demand Data:', enrichedProductDemand);

  const setFormConfirmField = (field: string, value: any) => {
    if (!confirmOrder) return;
    setConfirmOrder({ ...confirmOrder, [field]: value });
  };

  const handleAction = async () => {
    if (!confirmOrder) return;

    if (confirmOrder.action === 'Returned' && !confirmOrder.reason?.trim()) {
      toast({ title: 'Reason required', description: 'Please provide a return reason.', variant: 'destructive' });
      return;
    }

    if (confirmOrder.action === 'Cancelled') {
      if (!confirmOrder.reason?.trim()) {
        toast({
          title: 'Reason required',
          description: `Please provide a reason for order ${confirmOrder.subAction === 'Reject' ? 'rejection' : 'cancellation'}.`,
          variant: 'destructive',
        });
        return;
      }
      if (!confirmOrder.action_date) {
        toast({ title: 'Date required', description: 'Please select a date.', variant: 'destructive' });
        return;
      }
    }

    if (confirmOrder.action === 'Dispatched') {
      if (!confirmOrder.invoiceDetails?.trim()) {
        toast({ title: 'Invoice Details required', description: 'Please provide the Invoice/Challan details.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.warehouseDetails?.trim()) {
        toast({ title: 'Warehouse required', description: 'Please select the dispatch warehouse.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.vehicleDetails?.trim()) {
        toast({ title: 'Vehicle Details required', description: 'Please provide the Vehicle details.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.driverName?.trim()) {
        toast({ title: 'Driver Name required', description: 'Please provide the Driver name.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.driverMobile?.trim()) {
        toast({ title: 'Driver Mobile required', description: 'Please provide the Driver mobile number.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.action_date) {
        toast({ title: 'Date required', description: 'Please select a dispatch date.', variant: 'destructive' });
        return;
      }
      if (!confirmOrder.action_time) {
        toast({ title: 'Time required', description: 'Please select a dispatch time.', variant: 'destructive' });
        return;
      }
    } else if (confirmOrder.action === 'Returned') {
      if (!confirmOrder.action_date) {
        toast({ title: 'Date required', description: 'Please select a return date.', variant: 'destructive' });
        return;
      }
    }

    try {
      if (confirmOrder.action === 'Dispatched') {
        const invoice = (confirmOrder.invoiceDetails || '').trim();
        const warehouse = (confirmOrder.warehouseDetails || '').trim();
        const vehicle = (confirmOrder.vehicleDetails || '').trim();
        const driver = (confirmOrder.driverName || '').trim();
        const driverMob = (confirmOrder.driverMobile || '').trim();
        
        const itemsPayload = Object.entries(dispatchItems)
          .map(([productId, qty]) => ({ productId, qty: Number(qty) }))
          .filter(item => item.qty > 0);

        if (itemsPayload.length === 0) {
          toast({ title: 'Error', description: 'Enter at least one dispatch quantity.', variant: 'destructive' });
          return;
        }
        
        await dispatchOrder(confirmOrder.id, {
          items: itemsPayload,
          invoiceNumber: invoice,
          vehicleNumber: vehicle,
          driverName: driver,
          driverMobile: driverMob,
          remarks: confirmOrder.reason || '',
        });
        
        // Also update warehouse if changed
        if (warehouse) {
          const whObj = warehouses.find(w => w.name === warehouse);
          if (whObj) await updateOrderItems(confirmOrder.id, { assignedWarehouse: Number(whObj.id) });
        }
      } else if (confirmOrder.action === 'Returned') {
        const itemsPayload = Object.entries(returnItems)
          .map(([productId, qty]) => ({ productId, qty: Number(qty) }))
          .filter(item => item.qty > 0);

        if (itemsPayload.length === 0) {
          toast({ title: 'Error', description: 'Enter at least one return quantity.', variant: 'destructive' });
          return;
        }

        await orderService.partialReturn(confirmOrder.id, {
          items: itemsPayload,
          remarks: confirmOrder.reason || '',
        });
      } else {
        const narrationStr = confirmOrder.reason || '';
        await updateOrderStatus(confirmOrder.id, confirmOrder.action, narrationStr, confirmOrder.action_date);
      }
    } catch (err: any) {
      toast({ title: 'Error', description: err.response?.data?.message || err.message || 'Operation failed.', variant: 'destructive' });
      return;
    }
    const label = confirmOrder.action === 'Dispatched' 
      ? 'dispatched' 
      : confirmOrder.action === 'Returned' 
      ? 'returned' 
      : confirmOrder.action === 'Approved'
      ? 'approved'
      : confirmOrder.action === 'Cancelled'
      ? (confirmOrder.subAction === 'Reject' ? 'rejected' : 'cancelled')
      : 'completed';

    toast({
      title: `Order ${label}`,
      description: `Order ${confirmOrder.id} marked as ${confirmOrder.action}. SO and Admin have been notified in the system.`,
    });
    refreshAll(true);
    setConfirmOrder(null);
  };

  const actionLabel = (o: any) => {
    if (user?.role === 'PRODUCTION') {
      return null;
    }
    const status = o.status;
    let hasRemainingToDispatch = false;
    
    if (o.items) {
      hasRemainingToDispatch = o.items.some((item: any) => {
        const ordered = Number(item.qty || 0);
        const sent = Number(item.sentQty || (item as any).sentqty || 0);
        const returned = Number(item.returnedQty || (item as any).returnedqty || 0);
        return (ordered - (sent - returned)) > 0;
      });
    }

    const actions = [];
    
    // Only approved or partially dispatched/returned orders can be sent out.
    // Unapproved (Pending) orders strictly require Admin approval first.
    if (status === 'Approved' || status === 'Partially Dispatched' || (status === 'Partially Returned' && hasRemainingToDispatch)) {
      actions.push({ next: 'Dispatched' as OrderStatus, label: 'Send Out Now', icon: Truck, color: 'bg-purple-600 hover:bg-purple-700 text-white' });
    }

    if (status === 'Partially Dispatched' || status === 'Partially Returned' || status === 'Dispatched') {
      actions.push({ next: 'Returned' as OrderStatus, label: status === 'Partially Returned' ? 'Return More' : 'Return Items', icon: AlertTriangle, color: 'bg-red-600 hover:bg-red-700 text-white' });
    }

    if (status === 'Dispatched' || status === 'Partially Returned') {
      actions.push({ next: 'Completed' as OrderStatus, label: 'Confirm Delivery', icon: CheckCircle, color: 'bg-green-600 hover:bg-green-700 text-white' });
    }

    return actions.length > 0 ? actions : null;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-header">My Order Room</h1>
          <p className="page-subheader">Track your products and send out orders</p>
        </div>
        <Link to="/inventory/manage">
          <button className="px-4 py-2 bg-primary text-primary-foreground rounded-xl text-sm font-semibold hover:bg-primary/90 transition-colors flex items-center gap-2">
            <Package className="w-4 h-4" /> Manage Order and Dispatch Room →
          </button>
        </Link>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Unapproved', value: unapprovedOrdersCount, icon: Clock, color: 'bg-amber-500/10 text-amber-600' },
          { label: 'Ready to Send', value: approvedOrdersCount, icon: ShoppingBag, color: 'bg-blue-500/10 text-blue-600' },
          { label: 'Sent Out', value: dispatchedOrdersCount, icon: Truck, color: 'bg-purple-500/10 text-purple-600' },
          { label: 'Total Items', value: products.length, icon: Package, color: 'bg-primary/10 text-primary' },
        ].map((kpi, i) => (
          <motion.div key={kpi.label} initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}>
            <div className="kpi-card">
              <div className={`w-10 h-10 rounded-lg ${kpi.color} flex items-center justify-center mb-3`}><kpi.icon className="w-5 h-5" /></div>
              <p className="text-xl xl:text-2xl font-bold text-foreground truncate" title={String(kpi.value)}>{kpi.value}</p>
              <p className="text-xs text-muted-foreground mt-1 truncate" title={kpi.label}>{kpi.label}</p>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Product Demand Table */}
        <Card className="shadow-sm border-border flex flex-col h-[740px] xl:h-[780px]">
          <CardHeader className="p-4 border-b bg-muted/10 space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <CardTitle className="text-sm font-semibold flex items-center gap-2 flex-wrap">
                What Customers Need
                <span className="text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider bg-blue-100 text-blue-700">
                  {filteredProductDemand.length} {filteredProductDemand.length === 1 ? 'Product' : 'Products'}
                </span>
              </CardTitle>
              <div className="flex items-center gap-2">
                <div className="relative w-full sm:w-auto">
                  <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
                  <input 
                    type="text" 
                    placeholder="Search products..." 
                    value={productSearchTerm}
                    onChange={(e) => setProductSearchTerm(e.target.value)}
                    className="pl-8 pr-7 h-8 w-full sm:w-[200px] rounded-md border border-input bg-background text-xs shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                  />
                  {productSearchTerm && (
                    <button
                      type="button"
                      onClick={() => setProductSearchTerm('')}
                      className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* Quick Filter Tabs for Demand */}
            <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5 pt-0.5 scrollbar-thin">
              {[
                { key: 'ALL' as const, label: 'All Products', count: enrichedProductDemand.length },
                { key: 'DEFICIT' as const, label: '🔥 Deficit', count: deficitDemandCount },
                { key: 'READY' as const, label: 'In Stock', count: readyDemandCount },
              ].map(tab => {
                const isActive = productDemandFilter === tab.key;
                return (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setProductDemandFilter(tab.key)}
                    className={`px-2.5 py-1 text-xs rounded-full font-medium transition-all shrink-0 flex items-center gap-1.5 border cursor-pointer ${
                      isActive 
                        ? 'bg-primary text-primary-foreground border-primary shadow-sm font-semibold' 
                        : 'bg-background hover:bg-muted text-muted-foreground hover:text-foreground border-border/80'
                    }`}
                  >
                    <span>{tab.label}</span>
                    <span className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                      isActive 
                        ? 'bg-white/25 text-white' 
                        : tab.key === 'DEFICIT' && tab.count > 0 ? 'bg-red-100 text-red-700' : 'bg-muted text-foreground'
                    }`}>
                      {tab.count}
                    </span>
                  </button>
                );
              })}
            </div>
          </CardHeader>
          <CardContent className="p-0 flex-1 overflow-y-auto min-h-0 scrollbar-thin">
            <div className="overflow-x-auto w-full">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-muted/95 backdrop-blur z-10 border-b border-border shadow-xs">
                  <tr className="text-[10px] text-muted-foreground font-semibold">
                    <th className="text-left px-3 py-2.5 font-semibold">Product</th>
                    <th className="text-right px-3 py-2.5 font-semibold">Qty Needed</th>
                    <th className="text-right px-3 py-2.5 font-semibold text-green-700">Ready Qty</th>
                    <th className="text-right px-3 py-2.5 font-semibold text-red-600">Deficit</th>
                    <th className="text-right px-3 py-2.5 font-semibold">Orders</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredProductDemand.map((p, index) => (
                    <tr 
                      key={`${p.product || 'unknown-product'}-${index}`} 
                      className="border-b border-border/50 hover:bg-primary/5 cursor-pointer transition-colors group select-none"
                      onClick={() => setSelectedDemandProduct(p)}
                      title="Click to view which customers & orders need this product"
                    >
                      <td className="px-3 py-2.5 font-medium">
                        <div className="flex items-center justify-between gap-1">
                          <span className="group-hover:text-primary font-semibold transition-colors">{p.product}</span>
                          <span className="text-[10px] text-primary opacity-0 group-hover:opacity-100 transition-opacity font-bold shrink-0">View Orders &rarr;</span>
                        </div>
                      </td>
                      <td className="px-3 py-2.5 text-right font-bold text-primary">{p.qty.toLocaleString()}</td>
                      <td className="px-3 py-2.5 text-right text-green-700 font-semibold">{p.readyQty.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                      <td className={`px-3 py-2.5 text-right font-bold ${p.deficit > 0 ? 'text-red-600' : 'text-muted-foreground'}`}>{p.deficit > 0 ? p.deficit.toLocaleString(undefined, { maximumFractionDigits: 2 }) : '—'}</td>
                      <td className="px-3 py-2.5 text-right font-bold text-foreground">
                        <span className="inline-flex items-center justify-center px-1.5 py-0.5 rounded bg-muted group-hover:bg-primary/10 group-hover:text-primary text-xs transition-colors">
                          {p.orders}
                        </span>
                      </td>
                    </tr>
                  ))}
                  {filteredProductDemand.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-3 py-12 text-center text-muted-foreground">
                        <p className="text-sm font-medium text-foreground">No products found</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          {productSearchTerm ? `No products matching "${productSearchTerm}"` : 'No active orders demand in this filter'}
                        </p>
                        {(productDemandFilter !== 'ALL' || productSearchTerm) && (
                          <Button 
                            variant="outline" 
                            size="sm" 
                            onClick={() => { setProductDemandFilter('ALL'); setProductSearchTerm(''); }}
                            className="text-xs mt-3 h-7"
                          >
                            Reset Filter
                          </Button>
                        )}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        {/* Orders Queue with Actions */}
        <Card className="shadow-sm border-border flex flex-col h-[740px] xl:h-[780px]">
          <CardHeader className="p-4 border-b bg-muted/10 space-y-3">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <CardTitle className="text-sm font-semibold flex items-center gap-2 flex-wrap">
                Orders to Pack & Send
                <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                  orderStatusFilter === 'URGENT' ? 'bg-rose-100 text-rose-700 border border-rose-300' :
                  orderStatusFilter === 'APPROVED' ? 'bg-blue-100 text-blue-700' :
                  orderStatusFilter === 'UNAPPROVED' ? 'bg-yellow-100 text-yellow-800' :
                  orderStatusFilter === 'DISPATCHED' ? 'bg-purple-100 text-purple-700' :
                  'bg-blue-100 text-blue-700'
                }`}>
                  {filteredQueueOrders.length} {orderStatusFilter === 'APPROVED' ? 'READY' : orderStatusFilter}
                </span>
              </CardTitle>
              <div className="flex items-center gap-2">
                <div className="relative w-full sm:w-auto">
                  <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-muted-foreground" />
                  <input 
                    type="text" 
                    placeholder="Search orders, party, SO..." 
                    value={orderSearchTerm}
                    onChange={(e) => setOrderSearchTerm(e.target.value)}
                    className="pl-8 pr-3 h-8 w-full sm:w-[220px] rounded-md border border-input bg-background text-xs shadow-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                  />
                </div>
              </div>
            </div>

            {/* Quick Status Filter Tabs */}
            <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5 pt-0.5 scrollbar-thin">
              {filterTabs.map(tab => {
                const isActive = orderStatusFilter === tab.key;
                return (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setOrderStatusFilter(tab.key)}
                    className={`px-2.5 py-1 text-xs rounded-full font-medium transition-all shrink-0 flex items-center gap-1.5 border cursor-pointer ${
                      isActive 
                        ? 'bg-primary text-primary-foreground border-primary shadow-sm font-semibold' 
                        : 'bg-background hover:bg-muted text-muted-foreground hover:text-foreground border-border/80'
                    }`}
                  >
                    <span>{tab.label}</span>
                    <span className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                      isActive 
                        ? 'bg-white/25 text-white' 
                        : 'bg-muted text-foreground'
                    }`}>
                      {tab.count}
                    </span>
                  </button>
                );
              })}
            </div>
          </CardHeader>
          <CardContent className="p-3 flex-1 overflow-y-auto min-h-0 space-y-3 bg-muted/5 scrollbar-thin">
            {filteredQueueOrders.length === 0 && (
              <div className="text-center py-10 space-y-2">
                <p className="text-sm font-medium text-foreground">No orders found</p>
                <p className="text-xs text-muted-foreground">
                  {orderSearchTerm ? `No orders matching "${orderSearchTerm}" in this filter` : `No orders in ${orderStatusFilter.toLowerCase()} status`}
                </p>
                {(orderStatusFilter !== 'ALL' || orderSearchTerm) && (
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={() => { setOrderStatusFilter('ALL'); setOrderSearchTerm(''); }}
                    className="text-xs mt-2 h-7"
                  >
                    Reset Filter
                  </Button>
                )}
              </div>
            )}
            {filteredQueueOrders.map(o => {
              const action = actionLabel(o);
              const orderId = o.orderId || (o as any).order_id || o.id || 'Unknown ID';
              const partyName = o.partyName || (o as any).party_name || 'Party';
              const soEmail = o.soEmail || (o as any).so_email || 'SO';
              const grandTotal = o.grandTotal ?? (o as any).grand_total ?? 0;
              const displayStatus = o.status || 'Pending';
              const checkResult = ['Pending', 'Approved', 'Partially Dispatched', 'Partially Returned'].includes(o.status || 'Pending') ? checkOrderShortage(o) : null;
              
              const badgeStyles: Record<string, string> = {
                Available: 'bg-green-100 text-green-700 border-green-200',
                Partial: 'bg-yellow-100 text-yellow-700 border-yellow-200',
                Unavailable: 'bg-red-100 text-red-700 border-red-200',
              };

              const badgeTexts: Record<string, string> = {
                Available: 'Stock Available',
                Partial: 'Partial Stock',
                Unavailable: 'Stock Shortage',
              };

              const deliveryDate = o.expectedDeliveryDate || (o as any).expected_delivery_date;
              const urgency = getDeliveryUrgency(deliveryDate);
              const urgencyBorder = urgency?.status === 'overdue' || urgency?.status === 'today'
                ? 'border-l-4 border-l-rose-500 bg-rose-500/[0.03]'
                : urgency?.status === 'urgent'
                ? 'border-l-4 border-l-amber-500 bg-amber-500/[0.02]'
                : '';

              const isExpanded = expandedOrders.has(orderId);
              const toggleExpand = (e: React.MouseEvent) => {
                e.stopPropagation();
                setExpandedOrders(prev => {
                  const next = new Set(prev);
                  if (next.has(orderId)) next.delete(orderId);
                  else next.add(orderId);
                  return next;
                });
              };

              return (
                <div key={orderId} className={`group flex flex-col bg-card hover:bg-accent/5 transition-colors border border-border/60 rounded-lg overflow-hidden shadow-sm hover:shadow-md ${urgencyBorder}`}>
                  {/* Accordion Header */}
                  <div 
                    className="p-3 flex items-center justify-between cursor-pointer select-none"
                    onClick={toggleExpand}
                  >
                    <div className="flex items-center gap-1.5 min-w-0 flex-1 mr-2">
                      <button className="p-0.5 hover:bg-muted rounded-full transition-colors shrink-0">
                        {isExpanded ? <ChevronDown className="w-4 h-4 text-muted-foreground" /> : <ChevronRight className="w-4 h-4 text-muted-foreground" />}
                      </button>
                      <span className="font-bold text-foreground text-xs tracking-tight truncate max-w-[130px] sm:max-w-[200px]" title={partyName}>{partyName}</span>
                      <span className="text-muted-foreground text-[10px] whitespace-nowrap shrink-0">({orderId})</span>
                      <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold uppercase tracking-wider whitespace-nowrap shrink-0 ${statusStyles[displayStatus]}`}>{displayStatus}</span>
                      {urgency && (
                        <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold border whitespace-nowrap shrink-0 flex items-center gap-1 ${urgency.color}`} title={urgency.label}>
                          {urgency.shortLabel}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2 sm:gap-4 ml-2">
                      {/* Admin Quick Approvals */}
                      {(o.status === 'Pending' || o.status === 'Approved') && (user?.role === 'SUPERADMIN' || user?.role === 'ADMIN') && (
                        <div className="flex items-center gap-1.5 shrink-0">
                          {o.status === 'Pending' && (
                            <Button 
                              size="icon"
                              title="Approve"
                              className="bg-green-600 hover:bg-green-700 text-white h-6 w-6 rounded-full shadow-sm"
                              onClick={(e) => {
                                e.stopPropagation();
                                setConfirmOrder({
                                  id: orderId,
                                  action: 'Approved',
                                  action_date: new Date().toISOString().split('T')[0],
                                  reason: ''
                                });
                              }}
                            >
                              <CheckCircle className="w-3 h-3" />
                            </Button>
                          )}
                          <Button 
                            size="icon"
                            title={o.status === 'Approved' ? 'Cancel' : 'Reject'}
                            variant="destructive"
                            className="h-6 w-6 rounded-full shadow-sm"
                            onClick={(e) => {
                              e.stopPropagation();
                              setConfirmOrder({
                                id: orderId,
                                action: 'Cancelled',
                                subAction: o.status === 'Approved' ? 'Cancel' : 'Reject',
                                action_date: new Date().toISOString().split('T')[0],
                                reason: ''
                              });
                            }}
                          >
                            <XCircle className="w-3 h-3" />
                          </Button>
                        </div>
                      )}

                      {/* Inventory Quick Actions */}
                      {isInventory && action && (
                        <div className="flex items-center gap-1.5 shrink-0">
                          {action.map((a: any) => (
                            <Button
                              key={a.next}
                              size="icon"
                              title={a.label}
                              className={`h-6 w-6 rounded-full shadow-sm ${a.color}`}
                              onClick={(e) => {
                                e.stopPropagation();
                                if (a.next === 'Dispatched') {
                                  navigate(`/inventory/dispatch/${orderId}`);
                                  return;
                                }

                                const now = new Date();
                                setConfirmOrder({ 
                                  id: orderId, 
                                  action: a.next, 
                                  action_date: now.toISOString().split('T')[0],
                                  action_time: now.toTimeString().split(' ')[0].slice(0, 5),
                                  invoiceDetails: '',
                                  warehouseDetails: warehouses[0]?.name || '',
                                  vehicleDetails: '',
                                  driverName: '',
                                  driverMobile: '',
                                  reason: ''
                                });

                                if (a.next === 'Returned') {
                                  const initialQtys: Record<string, number> = {};
                                  (o.items || []).forEach((item: any) => {
                                    const pId = item.productId || item.productid_id || (typeof item.product === 'object' ? item.product?.id : item.product);
                                    if (pId) {
                                      const dispatched = item.sentQty || item.qty || 0;
                                      const alreadyReturned = item.returnedQty || 0;
                                      const returnable = dispatched - alreadyReturned;
                                      initialQtys[pId] = returnable > 0 ? returnable : 0;
                                    }
                                  });
                                  setReturnItems(initialQtys);
                                }
                              }}
                            >
                              <a.icon className="w-3 h-3" />
                            </Button>
                          ))}
                        </div>
                      )}

                      {/* Informative indicator when order is pending approval */}
                      {o.status === 'Pending' && user?.role === 'INVENTORY' && (
                        <span className="text-[10px] text-amber-700 bg-amber-50 border border-amber-200/80 px-2 py-0.5 rounded-full font-medium flex items-center gap-1 shrink-0" title="This order requires Admin approval before dispatch">
                          <Clock className="w-3 h-3 text-amber-600" /> Awaiting Approval
                        </span>
                      )}

                      {user?.role !== 'INVENTORY' && (
                        <span className="font-bold text-primary text-sm whitespace-nowrap">₹{grandTotal.toLocaleString()}</span>
                      )}

                      <Button
                        size="icon"
                        variant="ghost"
                        title="View Order Details"
                        className="h-6 w-6 rounded-full hover:bg-primary/10 text-muted-foreground hover:text-primary shrink-0"
                        onClick={(e) => {
                          e.stopPropagation();
                          setViewOrder(o);
                        }}
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </Button>

                      {user?.role === 'SUPERADMIN' && (
                        <Button
                          size="icon"
                          variant="ghost"
                          title="Delete Order (Super Admin)"
                          className="h-6 w-6 rounded-full hover:bg-destructive/10 text-destructive/80 hover:text-destructive shrink-0"
                          onClick={(e) => {
                            e.stopPropagation();
                            setDeletingOrder({ id: o.id || orderId, orderId: orderId, partyName: partyName });
                          }}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      )}
                    </div>
                  </div>

                  {/* Expandable Content Area */}
                  {isExpanded && (
                    <div className="border-t border-border/40">
                      {/* Clickable Order Details Area */}
                      <div 
                        className="p-3 cursor-pointer hover:bg-muted/10"
                        onClick={() => setViewOrder(o)}
                      >

                        <div className="flex justify-between items-start text-xs text-muted-foreground mb-1.5">
                          <div className="flex-1 flex items-center gap-2 flex-wrap">
                             <p className="font-medium text-foreground text-[10px] uppercase" title={`${soEmail} · ${o.date}`}>Rep: {soEmail} · {o.date}</p>
                             {(o.expectedDeliveryDate || (o as any).expected_delivery_date) && (
                               <span className="inline-flex items-center gap-1 text-[9px] font-bold text-primary bg-primary/10 px-1.5 py-0.2 rounded border border-primary/20">
                                 <Clock className="w-3 h-3 text-primary" /> Delivery: {new Date(o.expectedDeliveryDate || (o as any).expected_delivery_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' })}
                               </span>
                             )}
                          </div>
                          <div className="text-right">
                             <span className="text-[10px] text-primary hover:underline">Click for full details →</span>
                          </div>
                        </div>

                    <p className="text-[10px] text-muted-foreground truncate mb-1" title={o.items.map(i => {
                      const iAny = i as any;
                      const itemProductId = iAny.productId || iAny.productid_id || (typeof iAny.product === 'object' ? iAny.product?.id : iAny.product);
                      const pObj = products.find((p: any) => p.id === itemProductId || p.productCode === itemProductId || p.name === itemProductId);
                      const pName = pObj?.name || pObj?.productName || iAny.productName || iAny.product || 'Unknown Product';
                      const ordered = iAny.qty || 0;
                      const sent = iAny.sentQty || 0;
                      const pending = Math.max(0, ordered - sent);
                      if (pending > 0 && sent > 0) return `${pName} (${pending} left of ${ordered})`;
                      return `${pName} ×${ordered}`;
                    }).join(', ')}>
                      {o.items.map(i => {
                        const iAny = i as any;
                        const itemProductId = iAny.productId || iAny.productid_id || (typeof iAny.product === 'object' ? iAny.product?.id : iAny.product);
                        const pObj = products.find((p: any) => p.id === itemProductId || p.productCode === itemProductId || p.name === itemProductId);
                        const pName = pObj?.name || pObj?.productName || iAny.productName || iAny.product || 'Unknown Product';
                        const ordered = iAny.qty || 0;
                        const sent = iAny.sentQty || 0;
                        const pending = Math.max(0, ordered - sent);
                        if (pending > 0 && sent > 0) return `${pName} (${pending} left of ${ordered})`;
                        return `${pName} ×${ordered}`;
                      }).join(' | ')}
                    </p>

                    {checkResult && (
                      <div className="flex flex-col gap-1.5 border-t pt-2 border-border/40 mt-1.5">
                        <div className="flex items-center justify-between text-[10px]">
                          <span className="font-semibold text-muted-foreground">Stock Status:</span>
                          <span className={`text-[9px] px-1.5 py-0.5 rounded-full border font-semibold uppercase tracking-wider ${badgeStyles[checkResult.status]}`}>
                            {badgeTexts[checkResult.status]}
                          </span>
                        </div>
                        
                        {/* Show Finished Goods stock info */}
                        {checkResult.finishedGoods && checkResult.finishedGoods.length > 0 && (
                          <div className="bg-primary/5 rounded-lg p-2.5 border border-primary/10 space-y-1.5 mt-1 text-[10px]">
                            <p className="font-bold text-primary flex items-center gap-1">📦 Finished Goods Stock Status:</p>
                            <div className="divide-y divide-border/20">
                              {checkResult.finishedGoods.map((fg: any, idx: number) => (
                                <div key={idx} className="flex flex-col py-1 gap-0.5 first:pt-0 last:pb-0">
                                  <div className="flex justify-between items-center text-[10px]">
                                    <span className="text-foreground truncate max-w-[150px] font-bold" title={fg.productName}>{fg.productName}</span>
                                    <span className={`font-semibold ${fg.shortageQty > 0 ? 'text-destructive font-extrabold' : 'text-green-600'}`}>
                                      {fg.shortageQty > 0 ? `Shortage: ${fg.shortageQty.toFixed(1)}` : 'In Stock'}
                                    </span>
                                  </div>
                                  <div className="flex justify-between items-center text-[9px] text-muted-foreground">
                                    <span>Required: {fg.requiredQty.toFixed(1)}</span>
                                    <span>Available: {fg.availableStock.toFixed(1)}</span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Show specific shortages and required raw materials */}
                        {checkResult.status !== 'Available' && checkResult.shortages && checkResult.shortages.length > 0 && (() => {
                          const hasAnyShortage = checkResult.shortages.some((s: any) => s.shortageQty > 0);
                          return (
                          <div className={`${hasAnyShortage ? 'bg-destructive/5 border-destructive/10' : 'bg-green-500/5 border-green-500/10'} rounded-lg p-2.5 border space-y-1.5 mt-1 text-[10px]`}>
                            <p className={`font-bold flex items-center gap-1 ${hasAnyShortage ? 'text-destructive' : 'text-green-600'}`}>{hasAnyShortage ? '⚠️' : '✅'} Deficit / Required Raw Materials:</p>
                            <div className="divide-y divide-border/20">
                              {checkResult.shortages.map((s: any, idx: number) => (
                                <div key={idx} className={`flex flex-col py-1 gap-0.5 first:pt-0 last:pb-0`}>
                                  <div className="flex justify-between items-center text-[10px]">
                                    <span className="text-foreground truncate max-w-[150px] font-bold" title={s.productName}>{s.productName}</span>
                                    <span className={`font-semibold ${s.shortageQty > 0 ? 'text-destructive' : 'text-green-600'}`}>
                                      {s.shortageQty > 0 ? `Shortage: ${s.shortageQty.toFixed(1)}` : '✓ Available'}
                                    </span>
                                  </div>
                                  <div className="flex justify-between items-center text-[9px] text-muted-foreground">
                                    <span>Required: {s.requiredQty.toFixed(1)}</span>
                                    <span>Available: {s.availableStock.toFixed(1)}</span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                          );
                        })()}
                      </div>
                    )}

                    {o.narration && (
                      <p className="text-[10px] text-yellow-700 bg-yellow-500/10 px-2 py-1 rounded-md mt-1.5 border border-yellow-500/20 truncate">
                        📝 <span className="font-medium">Narration:</span> {o.narration}
                      </p>
                    )}
                  </div>

                  {/* Action Bar */}
                  <div className="bg-secondary/30 p-2 border-t border-border/50 flex flex-col gap-2 mt-auto">
                    <div className="flex flex-col gap-2 w-full sm:flex-row sm:items-center sm:justify-between">
                      {/* Warehouse Assignment */}
                      <div className="flex items-center gap-1.5">
                        <span className="font-semibold text-foreground/80 text-[10px] flex items-center gap-1"><Warehouse className="w-3.5 h-3.5" /> WH:</span>
                        {(user?.role === 'ADMIN' || user?.role === 'SUPERADMIN') ? (
                          warehouses.length > 0 ? (
                            <Select
                              value={String((o as any).assignedWarehouse || '')}
                              onValueChange={(val) => handleAssignWarehouse(orderId, val)}
                            >
                              <SelectTrigger className="h-7.5 py-0 px-2 text-[10px] w-full sm:w-[130px] bg-background border border-border rounded-md shadow-sm">
                                <SelectValue placeholder="Assign Warehouse" />
                              </SelectTrigger>
                              <SelectContent>
                                {warehouses.map(wh => (
                                  <SelectItem key={wh.id} value={String(wh.id)} className="text-xs">
                                    {wh.name}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          ) : (
                            <span className="text-[10px] text-muted-foreground italic">No warehouses</span>
                          )
                        ) : (
                          <span className="text-[10px] text-muted-foreground">
                            {(() => {
                              const whId = (o as any).assignedWarehouse;
                              const wh = warehouseMaps.byId.get(String(whId));
                              return wh?.name || `Warehouse #${whId}`;
                            })()}
                          </span>
                        )}
                      </div>

                      {/* Display a quick action trigger if dispatch/complete is allowed */}
                      {isInventory && action && (
                        <div className="grid grid-cols-2 gap-2 w-full sm:flex sm:w-auto shrink-0">
                          {action.map((a: any) => (
                            <Button
                              key={a.next}
                              size="sm"
                              className={`h-7.5 px-2 text-[10px] shadow-sm flex items-center justify-center ${a.color}`}
                              onClick={() => {
                                if (a.next === 'Dispatched') {
                                  navigate(`/inventory/dispatch/${orderId}`);
                                  return;
                                }

                                const now = new Date();
                                setConfirmOrder({ 
                                  id: orderId, 
                                  action: a.next, 
                                  action_date: now.toISOString().split('T')[0],
                                  action_time: now.toTimeString().split(' ')[0].slice(0, 5),
                                  invoiceDetails: '',
                                  warehouseDetails: warehouses[0]?.name || '',
                                  vehicleDetails: '',
                                  driverName: '',
                                  driverMobile: '',
                                  reason: ''
                                });

                                // Initialize items for partial return
                                if (a.next === 'Returned') {
                                  const initialQtys: Record<string, number> = {};
                                  (o.items || []).forEach((item: any) => {
                                    const pId = item.productId || item.productid_id || (typeof item.product === 'object' ? item.product?.id : item.product);
                                    if (pId) {
                                      const dispatched = item.sentQty || item.qty || 0;
                                      const alreadyReturned = item.returnedQty || 0;
                                      const returnable = dispatched - alreadyReturned;
                                      initialQtys[pId] = returnable > 0 ? returnable : 0;
                                    }
                                  });
                                  setReturnItems(initialQtys);
                                }
                              }}
                            >
                              <a.icon className="w-3.5 h-3.5 mr-1" /> {a.label}
                            </Button>
                          ))}
                        </div>
                      )}

                      {/* Admin Quick Approvals on the card itself */}
                      {(o.status === 'Pending' || o.status === 'Approved') && (user?.role === 'SUPERADMIN' || user?.role === 'ADMIN') && (
                        <div className="grid grid-cols-2 gap-2 w-full sm:flex sm:w-auto shrink-0">
                          {o.status === 'Pending' && (
                            <Button 
                              size="sm"
                              className="bg-green-600 hover:bg-green-700 text-white h-7.5 px-2 shadow-sm text-[10px] flex items-center justify-center"
                              onClick={() => {
                                setConfirmOrder({
                                  id: orderId,
                                  action: 'Approved',
                                  action_date: new Date().toISOString().split('T')[0],
                                  reason: ''
                                });
                              }}
                            >
                              <CheckCircle className="w-3.5 h-3.5 mr-1" /> Approve
                            </Button>
                          )}
                          <Button 
                            size="sm"
                            variant="destructive"
                            className="h-7.5 px-2 shadow-sm text-[10px] flex items-center justify-center"
                            onClick={() => {
                              setConfirmOrder({
                                id: orderId,
                                action: 'Cancelled',
                                subAction: o.status === 'Approved' ? 'Cancel' : 'Reject',
                                action_date: new Date().toISOString().split('T')[0],
                                reason: ''
                              });
                            }}
                          >
                            <XCircle className="w-3.5 h-3.5 mr-1" /> {o.status === 'Approved' ? 'Cancel' : 'Reject'}
                          </Button>
                        </div>
                      )}
                    </div>
                  </div>
                  {/* End Expandable Content Area */}
                  </div>
                  )}
                </div>
              );
            })}
          </CardContent>
        </Card>

      {/* View Full Order Details Dialog */}
      <Dialog open={!!viewOrder} onOpenChange={() => setViewOrder(null)}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto p-4 sm:p-6" aria-describedby="full-order-desc">
          <DialogHeader className="pb-2 border-b">
            <DialogTitle className="flex items-center gap-1.5 text-lg">
              📦 Order Details
              {viewOrder && <span className={`text-[9px] px-2 py-0.5 rounded-full font-semibold uppercase tracking-wider ${statusStyles[viewOrder.status || 'Pending']}`}>{viewOrder.status || 'Pending'}</span>}
            </DialogTitle>
            <DialogDescription id="full-order-desc" className="sr-only">Detailed view of the selected order including party, sales officer, items and stock status.</DialogDescription>
          </DialogHeader>

          {viewOrder && (() => {
            const orderId = viewOrder.orderId || viewOrder.order_id || viewOrder.id || 'Unknown ID';
            const partyName = typeof viewOrder.partyName === 'object' ? (viewOrder.partyName as any)?.dealerName : viewOrder.partyName;
            const soEmail = viewOrder.soEmail || viewOrder.so_email || '—';
            const grandTotal = viewOrder.grandTotal ?? viewOrder.grand_total ?? 0;
            const date = new Date(viewOrder.createdAt || viewOrder.date || new Date()).toLocaleDateString('en-IN', { year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' });
            
            const wh = warehouseMaps.byId.get(String((viewOrder as any).assignedWarehouse));
            const dealer = dealers.find(d => d.dealerName === partyName || d.dealer_name === partyName);
            
            // Check stock status for this order
            const checkResult = ['Pending', 'Approved', 'Partially Dispatched', 'Partially Returned'].includes(viewOrder.status || 'Pending') ? checkOrderShortage(viewOrder) : null;
            const action = actionLabel(viewOrder.status);

            const badgeStyles: Record<string, string> = {
              Available: 'bg-green-100 text-green-700 border-green-200',
              Partial: 'bg-yellow-100 text-yellow-700 border-yellow-200',
              Unavailable: 'bg-red-100 text-red-700 border-red-200',
            };

            const badgeTexts: Record<string, string> = {
              Available: 'Stock Available',
              Partial: 'Partial Stock',
              Unavailable: 'Stock Shortage',
            };

            return (
              <div className="space-y-4 mt-2">
                {/* Audit Attribution Tag */}
                <UserAuditTag 
                  createdBy={(viewOrder as any).createdBy || viewOrder.soEmail} 
                  createdAt={viewOrder.createdAt || viewOrder.date} 
                  lastEditedBy={(viewOrder as any).lastEditedBy} 
                />

                {/* Header Info */}
                <div className="grid grid-cols-2 md:grid-cols-5 gap-4 p-4 bg-muted/20 border-y border-border">
                    <div>
                      <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-0.5">Order Date</p>
                      <p className="font-medium text-sm">{date}</p>
                    </div>
                    <div>
                      <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-0.5">Exp. Delivery</p>
                      <p className="font-bold text-sm text-primary">
                        {(viewOrder.expectedDeliveryDate || (viewOrder as any).expected_delivery_date) ? (
                          new Date(viewOrder.expectedDeliveryDate || (viewOrder as any).expected_delivery_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
                        ) : (
                          <span className="text-muted-foreground font-normal">Immediate</span>
                        )}
                      </p>
                    </div>
                    <div>
                      <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-0.5">Status</p>
                      <span className={`inline-flex items-center text-[10px] px-2 py-0.5 rounded-full font-semibold uppercase tracking-wider mt-0.5 ${statusStyles[viewOrder.status || 'Pending']}`}>
                        {viewOrder.status || 'Pending'}
                      </span>
                    </div>
                    <div>
                      <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-0.5">Warehouse</p>
                      <p className="font-semibold">{wh ? wh.name : '—'}</p>
                    </div>
                    {user?.role !== 'INVENTORY' && (
                      <div>
                        <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-0.5">Total Amount</p>
                        <p className="font-bold text-primary text-base">₹{grandTotal.toLocaleString()}</p>
                      </div>
                    )}
                </div>

                {/* People Info */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div className="border border-border rounded-xl p-3 text-xs">
                    <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold flex items-center gap-1 mb-1.5"><Users className="w-3.5 h-3.5" /> Party Details</p>
                    <p className="font-semibold text-sm">{partyName}</p>
                    {dealer && (
                      <div className="mt-1 text-muted-foreground space-y-0.5 text-[11px]">
                        <p>{dealer.address}</p>
                        <p>{dealer.city}{dealer.state ? `, ${dealer.state}` : ''}</p>
                        <p>{dealer.phone}</p>
                      </div>
                    )}
                  </div>
                  <div className="border border-border rounded-xl p-3 text-xs">
                    <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold flex items-center gap-1 mb-1.5"><Star className="w-3.5 h-3.5" /> Sales Officer / Submitter</p>
                    <p className="font-semibold text-sm">{soEmail}</p>
                  </div>
                </div>

                {/* Items List */}
                <div>
                  <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold mb-1.5">Order Items ({viewOrder.items.length})</p>
                  <div className="border border-border rounded-xl overflow-x-auto overflow-y-auto max-h-[40vh] w-full">
                    <table className="min-w-full divide-y divide-border text-xs">
                      <thead className="bg-secondary/40 text-muted-foreground font-semibold text-[10px]">
                        <tr>
                          <th className="px-3 py-2 text-left">Product</th>
                          <th className="px-3 py-2 text-center">Qty</th>
                          <th className="px-3 py-2 text-right">Rate</th>
                          <th className="px-3 py-2 text-right">Total</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border bg-card">
                        {viewOrder.items.map((it, idx) => {
                          const itAny = it as any;
                          const itemProductId = itAny.productId || itAny.productid_id || (typeof itAny.product === 'object' ? itAny.product?.id : itAny.product);
                          const pObj = products.find((p: any) => p.id === itemProductId || p.productCode === itemProductId || p.name === itemProductId);
                          const pName = pObj?.name || pObj?.productName || itAny.productName || itAny.product || 'Unknown Product';
                          return (
                            <tr key={idx} className="hover:bg-accent/5 transition-colors">
                              <td className="px-3 py-2 font-medium">
                                {pName}
                                {it.itemRemark && <p className="text-[10px] text-muted-foreground font-normal mt-0.5">Note: {it.itemRemark}</p>}
                              </td>
                              <td className="px-3 py-2 text-center">{it.qty}</td>
                              <td className="px-3 py-2 text-right">₹{(it.price || 0).toLocaleString()}</td>
                              <td className="px-3 py-2 text-right font-medium">₹{((it.qty) * (it.price || 0)).toLocaleString()}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Shortage and Finished Goods table */}
                {checkResult && (
                  <div className="border border-border rounded-xl p-3 space-y-3.5 text-xs">
                    <div className="flex items-center justify-between">
                      <p className="text-[9px] text-muted-foreground uppercase tracking-wider font-bold">Stock Availability Analysis</p>
                      <span className={`text-[9px] px-2 py-0.5 rounded-full border font-semibold uppercase tracking-wider ${badgeStyles[checkResult.status]}`}>
                        {badgeTexts[checkResult.status]}
                      </span>
                    </div>

                    {/* Finished Goods Stock Table */}
                    {checkResult.finishedGoods && checkResult.finishedGoods.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="text-[10px] font-bold text-primary flex items-center gap-1">📦 Finished Goods Stock Status:</p>
                        <div className="overflow-x-auto border border-border/40 rounded-xl">
                          <table className="w-full text-xs text-left border-collapse">
                            <thead className="bg-secondary/40 text-muted-foreground font-semibold border-b border-border/40 text-[10px]">
                              <tr>
                                <th className="px-2 py-1.5 text-left">Finished Good</th>
                                <th className="px-2 py-1.5 text-right">Req Qty</th>
                                <th className="px-2 py-1.5 text-right">Available</th>
                                <th className="px-2 py-1.5 text-right">Shortage</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-border/20 bg-card text-[11px]">
                              {checkResult.finishedGoods.map((fg: any, idx: number) => (
                                <tr key={idx} className={fg.shortageQty > 0 ? "bg-red-500/5" : "bg-green-500/5"}>
                                  <td className="px-2 py-1.5 font-medium" title={fg.productName}>{fg.productName}</td>
                                  <td className="px-2 py-1.5 text-right font-medium">{fg.requiredQty.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                                  <td className="px-2 py-1.5 text-right">{fg.availableStock.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                                  <td className={`px-2 py-1.5 text-right font-bold ${fg.shortageQty > 0 ? 'text-red-600 font-extrabold' : 'text-green-600'}`}>
                                    {fg.shortageQty > 0 ? fg.shortageQty.toLocaleString(undefined, { maximumFractionDigits: 2 }) : 'In Stock'}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* Raw Material Shortages Table */}
                    {checkResult.status !== 'Available' && checkResult.shortages && checkResult.shortages.length > 0 && (
                      <div className="space-y-1.5">
                        <p className="text-[10px] font-bold text-destructive flex items-center gap-1">⚠️ Deficit / Required Raw Materials:</p>
                        <div className="overflow-x-auto border border-border/40 rounded-xl">
                          <table className="w-full text-xs text-left border-collapse">
                            <thead className="bg-secondary/40 text-muted-foreground font-semibold border-b border-border/40 text-[10px]">
                              <tr>
                                <th className="px-2 py-1.5 text-left">Material/Product</th>
                                <th className="px-2 py-1.5 text-right">Req Qty</th>
                                <th className="px-2 py-1.5 text-right">Available</th>
                                <th className="px-2 py-1.5 text-right">Shortage</th>
                                <th className="px-2 py-1.5 text-left">Source Wh</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-border/20 bg-card text-[11px]">
                              {checkResult.shortages.map((s, idx) => (
                                <tr key={idx} className={s.shortageQty > 0 ? "bg-red-500/5" : ""}>
                                  <td className="px-2 py-1.5 font-medium" title={s.productName}>{s.productName}</td>
                                  <td className="px-2 py-1.5 text-right font-medium">{s.requiredQty.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                                  <td className="px-2 py-1.5 text-right">{s.availableStock.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                                  <td className={`px-2 py-1.5 text-right font-bold ${s.shortageQty > 0 ? 'text-red-600' : 'text-green-600'}`}>
                                    {s.shortageQty > 0 ? s.shortageQty.toLocaleString(undefined, { maximumFractionDigits: 2 }) : '—'}
                                  </td>
                                  <td className="px-2 py-1.5 text-muted-foreground" title={s.sourceWarehouse}>{s.sourceWarehouse}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {viewOrder.narration && (
                  <div className="p-2.5 bg-yellow-500/10 border border-yellow-500/20 rounded-xl text-xs">
                    <p className="text-[9px] text-yellow-700 uppercase tracking-wider font-bold mb-0.5">📝 General Narration</p>
                    <p className="text-foreground">{viewOrder.narration}</p>
                  </div>
                )}
              </div>
            );
          })()}

          <DialogFooter className="gap-2 mt-2 flex-row pt-3 border-t border-border justify-between items-center">
            {viewOrder && (
              <PDFGenerator 
                type="SALES_ORDER" 
                data={viewOrder}
                filename={`Order_${viewOrder.orderId || viewOrder.order_id || viewOrder.id || 'N/A'}.pdf`}
                buttonLabel="Print Sales Order"
              />
            )}
            <div className="flex gap-2 ml-auto">
              <Button variant="outline" size="sm" onClick={() => setViewOrder(null)}>Close</Button>
            </div>
            {viewOrder && (() => {
              const orderId = viewOrder.orderId || viewOrder.order_id || viewOrder.id || 'Unknown ID';
              const action = actionLabel(viewOrder);
              const isAdminOrSuper = user?.role === 'SUPERADMIN' || user?.role === 'ADMIN';

              return (
                <div className="flex gap-2 w-full sm:w-auto sm:ml-auto">
                  {/* Pending/Approved Admin actions */}
                  {(viewOrder.status === 'Pending' || viewOrder.status === 'Approved') && isAdminOrSuper && (
                    <>
                      <Button variant="outline" size="sm" className="border-red-200 text-red-700 hover:bg-red-50" onClick={() => {
                        setConfirmOrder({
                          id: orderId,
                          action: 'Cancelled',
                          subAction: viewOrder.status === 'Approved' ? 'Cancel' : 'Reject',
                          action_date: new Date().toISOString().split('T')[0],
                          reason: ''
                        });
                        setViewOrder(null);
                      }}>{viewOrder.status === 'Approved' ? 'Cancel' : 'Reject'}</Button>
                      
                      {viewOrder.status === 'Pending' && (
                        <Button size="sm" className="bg-green-600 hover:bg-green-700 text-white" onClick={() => {
                          setConfirmOrder({
                            id: orderId,
                            action: 'Approved',
                            action_date: new Date().toISOString().split('T')[0],
                            reason: ''
                          });
                          setViewOrder(null);
                        }}>Approve</Button>
                      )}
                    </>
                  )}

                  {/* Fulfill actions */}
                  {isInventory && action && (
                    <>
                      {action.map((a: any) => (
                        <Button
                          key={a.next}
                          size="sm"
                                      onClick={() => {
                            if (a.next === 'Dispatched') {
                              navigate(`/inventory/dispatch/${orderId}`);
                              setViewOrder(null);
                              return;
                            }

                            const now = new Date();
                            setConfirmOrder({ 
                              id: orderId, 
                              action: a.next, 
                              action_date: now.toISOString().split('T')[0],
                              action_time: now.toTimeString().split(' ')[0].slice(0, 5),
                              invoiceDetails: '',
                              warehouseDetails: warehouses[0]?.name || '',
                              vehicleDetails: '',
                              driverName: '',
                              driverMobile: '',
                              reason: ''
                            });
                            
                            // Initialize items for partial return
                            if (a.next === 'Returned') {
                              const initialQtys: Record<string, number> = {};
                              (viewOrder.items || []).forEach((item: any) => {
                                const pId = item.productId || (typeof item.product === 'object' ? item.product?.id : item.product);
                                if (pId) {
                                  const dispatched = item.sentQty || item.qty || 0;
                                  const alreadyReturned = item.returnedQty || 0;
                                  const returnable = dispatched - alreadyReturned;
                                  initialQtys[pId] = returnable > 0 ? returnable : 0;
                                }
                              });
                              setReturnItems(initialQtys);
                            }
                            setViewOrder(null);
                          }}
                        >
                          <a.icon className="w-3.5 h-3.5 mr-1" /> {a.label}
                        </Button>
                      ))}
                    </>
                  )}
                </div>
              );
            })()}
          </DialogFooter>
        </DialogContent>
      </Dialog>
      </div>

      {/* Confirmation Dialog */}
      <Dialog open={!!confirmOrder} onOpenChange={() => setConfirmOrder(null)}>
        <DialogContent className={confirmOrder?.action === 'Dispatched' || confirmOrder?.action === 'Returned' ? 'max-w-2xl' : 'max-w-sm'} aria-describedby="order-fulfillment-desc">
          <DialogHeader>
            <DialogTitle>
              {confirmOrder?.action === 'Dispatched' 
                ? '🚚 Confirm Dispatch' 
                : confirmOrder?.action === 'Returned' 
                ? '⚠️ Confirm Return' 
                : confirmOrder?.action === 'Approved'
                ? '✅ Confirm Approval'
                : confirmOrder?.action === 'Cancelled'
                ? (confirmOrder.subAction === 'Reject' ? '❌ Reject Order' : '🚫 Cancel Order')
                : '✅ Confirm Completion'}
            </DialogTitle>
            <DialogDescription id="order-fulfillment-desc" className="sr-only">
              Confirm status change for order {confirmOrder?.id}.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">
              {confirmOrder?.action === 'Dispatched'
                ? `Enter delivery and transport details to dispatch order ${confirmOrder?.id}:`
                : confirmOrder?.action === 'Returned'
                ? `Return order ${confirmOrder?.id}? Please provide details below.`
                : confirmOrder?.action === 'Approved'
                ? `Are you sure you want to approve order ${confirmOrder?.id}? This will authorize production/dispatch.`
                : confirmOrder?.action === 'Cancelled'
                ? `Please enter details to ${confirmOrder.subAction === 'Reject' ? 'reject' : 'cancel'} order ${confirmOrder?.id}:`
                : `Confirm delivery for order #${confirmOrder?.id}? This marks the shipment as DELIVERED to the customer and finalizes accounting.`}
            </p>

            {confirmOrder?.action === 'Dispatched' && (() => {
              const orderToDispatch = orders.find(o => o.id === confirmOrder.id || o.orderId === confirmOrder.id);
              return (
              <div className="space-y-3 mt-2 border-t pt-3 border-border/40">
                {/* Partial Dispatch Table */}
                {orderToDispatch && orderToDispatch.items && orderToDispatch.items.length > 0 && (
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Items to Dispatch</label>
                    <div className="border border-border rounded-xl overflow-x-auto overflow-y-auto max-h-[30vh] w-full">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="bg-muted/40 text-[10px] uppercase tracking-wider text-muted-foreground">
                            <th className="py-2 px-3 text-left min-w-[120px]">Product</th>
                            <th className="py-2 px-3 text-center">Remaining</th>
                            <th className="py-2 px-3 text-center">Dispatch Qty</th>
                          </tr>
                        </thead>
                        <tbody>
                          {orderToDispatch.items.map((item: any) => {
                            const pId = item.productId || (typeof item.product === 'object' ? item.product?.id : item.product);
                            const pName = (typeof item.product === 'object' ? item.product?.name : null) || item.productName || item.product || '—';
                            const ordered = item.qty || 0;
                            const sent = item.sentQty || 0;
                            const remaining = ordered - sent;
                            const currentVal = dispatchItems[pId];
                            
                            return (
                              <tr key={pId} className="border-t border-border/40">
                                <td className="py-2 px-3 font-medium">{pName}</td>
                                <td className="py-2 px-3 text-center">
                                  {remaining > 0 ? <span className="font-bold text-amber-600">{remaining}</span> : <span className="text-emerald-600 font-bold">✓ Done</span>}
                                </td>
                                <td className="py-2 px-3 text-center">
                                  {remaining > 0 ? (
                                    <input
                                      type="number"
                                      min={0}
                                      max={remaining}
                                      value={currentVal === undefined ? '' : currentVal}
                                      onChange={e => {
                                        const val = e.target.value;
                                        setDispatchItems(prev => ({ 
                                          ...prev, 
                                          [pId]: val === '' ? 0 : Math.min(remaining, Math.max(0, Number(val))) 
                                        }));
                                      }}
                                      onFocus={(e) => e.target.select()}
                                      className="w-16 text-center border border-border px-1 py-1 rounded bg-background text-xs font-bold focus:ring-1 focus:ring-primary/50"
                                    />
                                  ) : <span className="text-muted-foreground">—</span>}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-4">
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Invoice / Challan Number</label>
                    <input 
                      type="text" 
                      placeholder="e.g. INV-1001"
                      value={confirmOrder.invoiceDetails || ''} 
                      onChange={e => setFormConfirmField('invoiceDetails', e.target.value)}
                      className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Vehicle Details</label>
                    <input 
                      type="text" 
                      placeholder="e.g. UP-32-AB-1234"
                      value={confirmOrder.vehicleDetails || ''} 
                      onChange={e => setFormConfirmField('vehicleDetails', e.target.value.toUpperCase())}
                      className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Warehouse</label>
                    <select
                      value={confirmOrder.warehouseDetails || ''}
                      onChange={e => setFormConfirmField('warehouseDetails', e.target.value)}
                      className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                    >
                      <option value="">Select warehouse</option>
                      {warehouses.map((warehouse: any) => (
                        <option key={warehouse.id || warehouse.name} value={warehouse.name}>
                          {warehouse.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Driver Name</label>
                    <input 
                      type="text" 
                      placeholder="e.g. Ramesh Kumar"
                      value={confirmOrder.driverName || ''} 
                      onChange={e => setFormConfirmField('driverName', e.target.value)}
                      className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                    />
                  </div>
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Driver Mobile Number</label>
                    <input 
                      type="text" 
                      placeholder="e.g. +91 98765 43210"
                      value={confirmOrder.driverMobile || ''} 
                      onChange={e => setFormConfirmField('driverMobile', e.target.value)}
                      className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-[11px] font-semibold block mb-1">Dispatch Date</label>
                      <input 
                        type="date"
                        value={confirmOrder.action_date || ''}
                        onChange={e => setFormConfirmField('action_date', e.target.value)}
                        className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                      />
                    </div>
                    <div>
                      <label className="text-[11px] font-semibold block mb-1">Dispatch Time</label>
                      <input 
                        type="time"
                        value={confirmOrder.action_time || ''}
                        onChange={e => setFormConfirmField('action_time', e.target.value)}
                        className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background focus:ring-1 focus:ring-primary/50"
                      />
                    </div>
                  </div>
                </div>
                <div className="mt-3">
                  <label className="text-[11px] font-semibold block mb-1">Remarks / Notes (Optional)</label>
                  <textarea 
                    placeholder="Any comments or remarks..."
                    value={confirmOrder.reason || ''} 
                    onChange={e => setFormConfirmField('reason', e.target.value)}
                    className="w-full text-xs border border-border rounded-lg p-2 bg-background min-h-[50px] focus:ring-1 focus:ring-primary/50"
                  />
                </div>
              </div>
              );
            })()}

            {confirmOrder?.action === 'Returned' && (() => {
              const orderToReturn = orders.find(o => o.id === confirmOrder.id || o.orderId === confirmOrder.id);
              return (
              <div className="space-y-3 mt-2 border-t pt-3 border-border/40">
                {/* Partial Return Table */}
                {orderToReturn && orderToReturn.items && orderToReturn.items.length > 0 && (
                  <div>
                    <label className="text-[11px] font-semibold block mb-1">Items to Return</label>
                    <div className="border border-border rounded-xl overflow-x-auto overflow-y-auto max-h-[30vh] w-full">
                      <table className="w-full text-xs">
                        <thead>
                          <tr className="bg-muted/40 text-[10px] uppercase tracking-wider text-muted-foreground">
                            <th className="py-2 px-3 text-left min-w-[120px]">Product</th>
                            <th className="py-2 px-3 text-center">Returnable</th>
                            <th className="py-2 px-3 text-center">Return Qty</th>
                          </tr>
                        </thead>
                        <tbody>
                          {orderToReturn.items.map((item: any) => {
                            const pId = item.productId || (typeof item.product === 'object' ? item.product?.id : item.product);
                            const pName = (typeof item.product === 'object' ? item.product?.name : null) || item.productName || item.product || '—';
                            const dispatched = item.sentQty || item.qty || 0;
                            const alreadyReturned = item.returnedQty || 0;
                            const returnable = dispatched - alreadyReturned;
                            const currentVal = returnItems[pId];
                            
                            return (
                              <tr key={pId} className="border-t border-border/40">
                                <td className="py-2 px-3 font-medium">{pName}</td>
                                <td className="py-2 px-3 text-center">
                                  {returnable > 0 ? <span className="font-bold text-amber-600">{returnable}</span> : <span className="text-emerald-600">✓ Done</span>}
                                </td>
                                <td className="py-2 px-3 text-center">
                                  {returnable > 0 ? (
                                    <input
                                      type="number"
                                      min={0}
                                      max={returnable}
                                      value={currentVal === undefined ? '' : currentVal}
                                      onChange={e => {
                                        const val = e.target.value;
                                        setReturnItems(prev => ({ 
                                          ...prev, 
                                          [pId]: val === '' ? 0 : Math.min(returnable, Math.max(0, Number(val))) 
                                        }));
                                      }}
                                      onFocus={(e) => e.target.select()}
                                      className="w-16 text-center border border-border px-1 py-1 rounded bg-background text-xs font-bold focus:ring-1 focus:ring-primary/50"
                                    />
                                  ) : <span className="text-muted-foreground">—</span>}
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
                <div>
                  <label className="text-[11px] font-semibold block mb-1">Return Date</label>
                  <input 
                    type="date"
                    value={confirmOrder.action_date || ''}
                    onChange={e => setFormConfirmField('action_date', e.target.value)}
                    className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold block mb-1">Return Reason</label>
                  <textarea 
                    value={confirmOrder.reason || ''} 
                    onChange={e => setFormConfirmField('reason', e.target.value)}
                    placeholder="Required: Reason for order return..."
                    className="w-full text-xs border border-border rounded-lg p-2 bg-background min-h-[70px]"
                  />
                </div>
              </div>
              );
            })()}

            {confirmOrder?.action === 'Cancelled' && (
              <div className="space-y-3 mt-2 border-t pt-3 border-border/40">
                <div>
                  <label className="text-[11px] font-semibold block mb-1">
                    {confirmOrder.subAction === 'Reject' ? 'Rejection Date' : 'Cancellation Date'}
                  </label>
                  <input 
                    type="date"
                    value={confirmOrder.action_date || ''}
                    onChange={e => setFormConfirmField('action_date', e.target.value)}
                    className="w-full text-xs border border-border rounded-lg px-3 py-1.5 bg-background"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold block mb-1">
                    {confirmOrder.subAction === 'Reject' ? 'Rejection Reason' : 'Cancellation Reason'}
                  </label>
                  <textarea 
                    value={confirmOrder.reason || ''} 
                    onChange={e => setFormConfirmField('reason', e.target.value)}
                    placeholder={confirmOrder.subAction === 'Reject' ? "Required: Why is this order being rejected?" : "Required: Why is this order being cancelled?"}
                    className="w-full text-xs border border-border rounded-lg p-2 bg-background min-h-[70px]"
                  />
                </div>
              </div>
            )}

            {confirmOrder?.action === 'Approved' && (
              <p className="text-xs text-muted-foreground italic mt-2">
                This will move the order to the Approved queue for dispatch.
              </p>
            )}

            {confirmOrder?.action === 'Completed' && (
              <p className="text-xs text-muted-foreground italic mt-2">
                This will mark the order as delivered and finalize stock changes.
              </p>
            )}
          </div>
          <DialogFooter className="gap-2 mt-2">
            <Button variant="outline" onClick={() => setConfirmOrder(null)}>Cancel</Button>
            <Button
              className={
                confirmOrder?.action === 'Dispatched' 
                  ? 'bg-purple-600 hover:bg-purple-700 text-white' 
                  : confirmOrder?.action === 'Returned' 
                  ? 'bg-red-600 hover:bg-red-700 text-white' 
                  : confirmOrder?.action === 'Approved'
                  ? 'bg-green-600 hover:bg-green-700 text-white'
                  : confirmOrder?.action === 'Cancelled'
                  ? 'bg-red-600 hover:bg-red-700 text-white'
                  : 'bg-green-600 hover:bg-green-700 text-white'
              }
              onClick={handleAction}
            >
              {confirmOrder?.action === 'Dispatched' 
                ? 'Confirm Dispatch' 
                : confirmOrder?.action === 'Returned' 
                ? 'Confirm Return' 
                : confirmOrder?.action === 'Approved'
                ? 'Confirm Approval'
                : confirmOrder?.action === 'Cancelled'
                ? (confirmOrder.subAction === 'Reject' ? 'Confirm Rejection' : 'Confirm Cancellation')
                : 'Confirm Delivery'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Product Demand Customer Orders Breakdown Modal */}
      <ProductDemandDetailModal
        isOpen={!!selectedDemandProduct}
        onClose={() => setSelectedDemandProduct(null)}
        productDemand={selectedDemandProduct}
        onViewOrder={(order) => {
          setSelectedDemandProduct(null);
          setViewOrder(order);
        }}
      />

      {/* Full Order Details View Modal */}
      <ViewOrderModal
        isOpen={!!viewOrder}
        onClose={() => setViewOrder(null)}
        order={viewOrder}
        warehouses={warehouses}
        products={products}
      />

      {/* Super Admin Order Deletion Confirmation Modal */}
      <DeleteOrderModal
        isOpen={!!deletingOrder}
        onClose={() => setDeletingOrder(null)}
        orderId={deletingOrder?.orderId || ''}
        partyName={deletingOrder?.partyName}
        onConfirm={async () => {
          if (deletingOrder) {
            try {
              await deleteOrder(deletingOrder.id);
              toast({
                title: 'Order Deleted',
                description: `Order ${deletingOrder.orderId} was permanently deleted.`,
              });
            } catch (err: any) {
              toast({
                title: 'Deletion Failed',
                description: err?.message || 'Failed to delete order.',
                variant: 'destructive',
              });
            }
          }
        }}
      />
    </div>
  );
};

export default InventoryDashboard;
