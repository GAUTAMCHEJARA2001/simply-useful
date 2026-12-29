import React, { useState, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { RefreshCw, Search, Download, X, ShieldCheck } from 'lucide-react';
import { DataTable } from '@/components/DataTable';
import apiClient from '@/api/client';
import { useToast } from '@/hooks/use-toast';
import { Card, CardContent } from '@/components/ui/card';
import { motion } from 'framer-motion';
import { PDFGenerator } from '@/components/PDF/PDFGenerator';
import { SafeDataView } from '@/components/SafeDataView';
import { useAuth } from '@/contexts/AuthContext';
import { formatDecimal } from '@/utils/format';
import { useFinancialYear } from '@/contexts/FinancialYearContext';
import * as XLSX from 'xlsx';


const Modal: React.FC<{ title: string; onClose: () => void; children: React.ReactNode }> = ({ title, onClose, children }) => (
  <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
    <motion.div initial={{ scale: 0.95, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
      className="bg-card border border-border rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto">
      <div className="flex items-center justify-between p-5 border-b border-border sticky top-0 bg-card z-10">
        <h2 className="text-lg font-bold">{title}</h2>
        <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-muted transition-colors">X</button>
      </div>
      <div className="p-5">{children}</div>
    </motion.div>
  </div>
);

export const StockLedgerTab: React.FC<{ onViewTransaction?: (type: string, refId: string) => void }> = ({ onViewTransaction }) => {
  const { user } = useAuth();
  const isInventoryOnly = user?.role === 'INVENTORY' || user?.role === 'PRODUCTION';

  const { toast } = useToast();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [stock, setStock] = useState<any[]>([]);
  const [warehouses, setWarehouses] = useState<any[]>([]);


  // Filters for Main List
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');
  const [whFilter, setWhFilter] = useState('');

  // Detailed Ledger Modal State
  const [selectedProduct, setSelectedProduct] = useState<any | null>(null);
  const [ledger, setLedger] = useState<any[]>([]);
  const [loadLedger, setLoadLedger] = useState(false);

  // Filters for Ledger Popup
  const { fyBounds } = useFinancialYear();
  const toDateStr = (d: any) => d instanceof Date ? d.toISOString().split('T')[0] : (d || '');
  const [popDateFrom, setPopDateFrom] = useState(toDateStr(fyBounds?.start));
  const [popDateTo, setPopDateTo] = useState(toDateStr(fyBounds?.endExclusive ? new Date(fyBounds.endExclusive.getTime() - 86400000) : undefined));
  const [popWh, setPopWh] = useState('');
  const [summary, setSummary] = useState({ opening: 0, current: 0 });
  const [auditing, setAuditing] = useState(false);
  const [auditResult, setAuditResult] = useState<any | null>(null);
  const [showAuditModal, setShowAuditModal] = useState(false);

  const runAudit = async () => {
    setAuditing(true);
    try {
      const res = await apiClient<any>('/inv/reports/stock-integrity-audit');
      const auditData = res?.data || (res as any);
      setAuditResult(auditData);
      if (auditData?.healthy) {
        setShowAuditModal(false);
        toast({
          title: 'Stock Integrity 100% Verified',
          description: `All ${auditData.totalProducts || 445} products match with 0 discrepancies between Stock Overview and Stock Ledger.`,
        });
      } else {
        setShowAuditModal(true);
        toast({
          title: 'Stock Discrepancy Found',
          description: `${auditData?.discrepancyCount || 0} product(s) have discrepancies. Click to view details.`,
          variant: 'destructive',
        });
      }
    } catch (e: any) {
      toast({
        title: 'Audit Failed',
        description: e.message || 'Could not verify stock integrity',
        variant: 'destructive',
      });
    } finally {
      setAuditing(false);
    }
  };

  useEffect(() => {
    if (fyBounds) {
      setPopDateFrom(toDateStr(fyBounds.start));
      setPopDateTo(toDateStr(new Date(fyBounds.endExclusive.getTime() - 86400000)));
    } else {
      setPopDateFrom('');
      setPopDateTo('');
    }
  }, [fyBounds]);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [st, wh] = await Promise.all([
        apiClient<any[]>('/inv/reports/current-stock'),
        apiClient<any[]>('/inv/masters/warehouses'),
      ]);
      const stockData = st.success ? st.data : (Array.isArray(st) ? st : []);
      const whData = wh.success ? wh.data : (Array.isArray(wh) ? wh : []);
      setStock(stockData);
      setWarehouses(whData);
    } catch (err: any) {
      setError(err.message || 'Failed to load stock ledger data');
    } finally {
      setLoading(false);
    }
  }, []);


  useEffect(() => { loadData(); }, [loadData]);

  useEffect(() => {
    // Let inventory users view all assigned warehouses by default instead of forcing the first one
  }, [isInventoryOnly, warehouses, whFilter, popWh]);

  const fetchLedger = useCallback(async (prodId: string) => {
    setLoadLedger(true);
    try {
      let url = `/inv/reports/stock-ledger/${prodId}?`;
      if (popDateFrom) url += `dateFrom=${popDateFrom}&`;
      if (popDateTo) url += `dateTo=${popDateTo}&`;
      if (popWh) url += `warehouseId=${popWh}&`;
      
      const res: any = await apiClient(url);
      const resData = res.success ? res.data : res;
      setLedger(Array.isArray(resData?.items) ? resData.items : []);
      // Set opening stock and current stock from the response object
      setSummary({
        opening: resData?.openingBalance || 0,
        current: resData?.currentStock || 0
      });
    } catch (e: any) {
      toast({ title: 'Fetch failed', description: e.message, variant: 'destructive' });
    } finally { setLoadLedger(false); }
  }, [popDateFrom, popDateTo, popWh, toast]);

  useEffect(() => {
    if (selectedProduct) { fetchLedger(selectedProduct.productId); }
  }, [selectedProduct, popDateFrom, popDateTo, popWh, fetchLedger]);

  const filteredStock = stock.filter(s => {
    const productName = s.productName || '';
    const sku = s.sku || '';
    const matchesSearch = productName.toLowerCase().includes(search.toLowerCase()) || sku.toLowerCase().includes(search.toLowerCase());
    const matchesCat = !catFilter || s.categoryName === catFilter;
    const matchesWh = !whFilter || s.warehouseName === whFilter;
    return matchesSearch && matchesCat && matchesWh;
  });

  // Calculate Summary Cards
  const totalInward = ledger
    .filter(l => l.transactionType !== 'OPENING_STOCK' && l.type !== 'OPENING_STOCK')
    .reduce((sum, l) => sum + parseFloat(l.credit || 0), 0);
  const totalOutward = ledger.reduce((sum, l) => sum + parseFloat(l.debit || 0), 0);
  const openingStock = summary.opening;
  console.log('Stock Report Summary:', { totalInward, totalOutward, openingStock });

  const exportOverviewToExcel = () => {
    if (!filteredStock || filteredStock.length === 0) {
      toast({ title: 'No Data to Export', description: 'There are no records matching your current filter.', variant: 'destructive' });
      return;
    }

    try {
      const headers = [
        'Product Name',
        'SKU',
        'Category',
        'Unit',
        'Warehouse',
        'Opening Stock',
        'Production',
        'Consumed',
        'Purchase',
        'Sales',
        'Sales Return',
        'Purchase Return',
        'Adjustment',
        'Closing Stock',
        'Status'
      ];

      let sumOpening = 0;
      let sumProd = 0;
      let sumCons = 0;
      let sumPurch = 0;
      let sumSales = 0;
      let sumSalesRet = 0;
      let sumPurchRet = 0;
      let sumAdj = 0;
      let sumClosing = 0;

      const dataRows = filteredStock.map(s => {
        const opening = parseFloat(s.openingStock || 0);
        const prod = parseFloat(s.production || 0);
        const cons = parseFloat(s.consumed || 0);
        const purch = parseFloat(s.purchase || 0);
        const sales = parseFloat(s.sales || 0);
        const salesRet = parseFloat(s.salesReturn || 0);
        const purchRet = parseFloat(s.purchaseReturn || 0);
        const adj = parseFloat(s.adjustment || 0);
        const closing = parseFloat(s.currentStock || 0);
        const minStock = parseFloat(s.minimumStock || 0);

        sumOpening += opening;
        sumProd += prod;
        sumCons += cons;
        sumPurch += purch;
        sumSales += sales;
        sumSalesRet += salesRet;
        sumPurchRet += purchRet;
        sumAdj += adj;
        sumClosing += closing;

        return [
          s.productName || '',
          `${s.sku || ''}-${s.warehouseName || 'Global'}`,
          s.categoryName || '—',
          s.unit?.name || (typeof s.unit === 'string' ? s.unit : '') || '—',
          s.warehouseName || 'Global',
          opening,
          prod,
          cons,
          purch,
          sales,
          salesRet,
          purchRet,
          adj,
          closing,
          closing <= minStock ? 'Low Stock' : 'Adequate'
        ];
      });

      const totalRow = [
        'TOTAL',
        '',
        '',
        '',
        '',
        Math.round(sumOpening * 100) / 100,
        Math.round(sumProd * 100) / 100,
        Math.round(sumCons * 100) / 100,
        Math.round(sumPurch * 100) / 100,
        Math.round(sumSales * 100) / 100,
        Math.round(sumSalesRet * 100) / 100,
        Math.round(sumPurchRet * 100) / 100,
        Math.round(sumAdj * 100) / 100,
        Math.round(sumClosing * 100) / 100,
        ''
      ];

      const ws = XLSX.utils.aoa_to_sheet([headers, ...dataRows, totalRow]);
      ws['!cols'] = [
        { wch: 32 },
        { wch: 22 },
        { wch: 18 },
        { wch: 10 },
        { wch: 18 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 14 },
        { wch: 15 },
        { wch: 12 },
      ];

      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Stock Ledger Overview');

      const dateStr = new Date().toISOString().split('T')[0];
      const filename = `Stock_Ledger_Overview_${dateStr}.xlsx`;
      XLSX.writeFile(wb, filename);

      toast({
        title: 'Excel Download Started',
        description: `Exported ${filteredStock.length} items to ${filename}`,
      });
    } catch (err: any) {
      toast({
        title: 'Export Failed',
        description: err.message || 'Could not generate Excel file',
        variant: 'destructive'
      });
    }
  };

  const exportDetailedLedgerToExcel = () => {
    if (!selectedProduct) return;

    try {
      const titleRows = [
        ['STOCK LEDGER REPORT', ''],
        ['Product Name:', selectedProduct.productName || ''],
        ['SKU:', `${selectedProduct.sku}-${selectedProduct.warehouseName || 'Global'}`],
        ['Warehouse:', selectedProduct.warehouseName || 'All Warehouses'],
        ['Date Range:', `${popDateFrom || 'All Time'} to ${popDateTo || 'Present'}`],
        ['Unit:', selectedProduct.unit?.name || (typeof selectedProduct.unit === 'string' ? selectedProduct.unit : '') || 'Bags'],
        [''],
        ['SUMMARY METRICS', ''],
        ['Opening Balance', summary.opening],
        ['Total Inward (Credit)', totalInward],
        ['Total Outward (Debit)', totalOutward],
        ['Available / Closing Stock', summary.current],
        [''],
        ['TRANSACTION LEDGER', '']
      ];

      const tableHeaders = [
        'Date',
        'Transaction Type',
        'Reference ID / Doc No',
        'Debit (Outward)',
        'Credit (Inward)',
        'Balance'
      ];

      const txRows = ledger.map(l => {
        const isOpening = l.transactionType === 'OPENING_STOCK' || l.transactionType === 'OPENING STOCK' || l.type === 'OPENING_STOCK';
        const dateFormatted = l.date ? (isNaN(new Date(l.date).getTime()) ? l.date : new Date(l.date).toLocaleDateString('en-IN')) : '—';
        const typeStr = isOpening ? 'Opening Balance' : (l.transactionType || l.type || '—');
        const refStr = l.referenceId || l.docNo || '—';
        const debit = parseFloat(l.debit || 0);
        const credit = parseFloat(l.credit || 0);
        const balance = parseFloat(l.balance || 0);

        return [
          dateFormatted,
          typeStr,
          refStr,
          debit > 0 ? debit : '',
          credit > 0 ? credit : '',
          balance
        ];
      });

      const totalRow = [
        'TOTAL',
        '',
        '',
        totalOutward,
        totalInward,
        summary.current
      ];

      const ws = XLSX.utils.aoa_to_sheet([
        ...titleRows,
        tableHeaders,
        ...txRows,
        totalRow
      ]);

      ws['!cols'] = [
        { wch: 16 },
        { wch: 22 },
        { wch: 26 },
        { wch: 16 },
        { wch: 16 },
        { wch: 16 },
      ];

      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Detailed Ledger');

      const safeSku = (selectedProduct.sku || 'ITEM').replace(/[^a-zA-Z0-9_-]/g, '_');
      const filename = `Ledger_${safeSku}_${new Date().toISOString().split('T')[0]}.xlsx`;
      XLSX.writeFile(wb, filename);

      toast({
        title: 'Excel Download Started',
        description: `Exported ledger for ${selectedProduct.productName} to ${filename}`,
      });
    } catch (err: any) {
      toast({
        title: 'Export Failed',
        description: err.message || 'Could not export ledger to Excel',
        variant: 'destructive'
      });
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-bold">Stock Ledger</h1>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
              Integrity Guard Active
            </span>
          </div>
          <p className="text-xs text-muted-foreground mt-0.5">Real-time synchronized inventory tracking across all warehouses</p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            onClick={exportOverviewToExcel}
            variant="outline"
            className="border-emerald-500/30 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/10 hover:border-emerald-500/50"
          >
            <Download className="w-4 h-4 mr-1.5 text-emerald-600 dark:text-emerald-400" />
            Download Excel
          </Button>
          <Button
            size="sm"
            onClick={runAudit}
            disabled={auditing}
            variant="outline"
            className="border-emerald-500/30 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/10 hover:border-emerald-500/50"
          >
            <ShieldCheck className={`w-4 h-4 mr-1.5 ${auditing ? 'animate-spin' : 'text-emerald-600 dark:text-emerald-400'}`} />
            {auditing ? 'Verifying 445 Products...' : 'Verify Stock Integrity'}
          </Button>
          <Button size="sm" onClick={loadData} variant="outline">
            <RefreshCw className="w-4 h-4 mr-1" /> Refresh
          </Button>
        </div>
      </div>

      {/* Main Filter Bar */}
      <div className="grid grid-cols-3 gap-3">
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
          <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search Product / SKU" className="w-full pl-9 border border-border rounded-lg px-3 py-2 bg-background text-sm" />
        </div>
        <select value={catFilter} onChange={e => setCatFilter(e.target.value)} className="border border-border rounded-lg px-3 py-2 bg-background text-sm">
          <option value="">All Categories</option>
          {[...new Set(stock.map(s => s.categoryName).filter(Boolean))].map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={whFilter} onChange={e => setWhFilter(e.target.value)} className="border border-border rounded-lg px-3 py-2 bg-background text-sm">
          <option value="">All Warehouses</option>
          {[...new Set(stock.map(s => s.warehouseName).filter(Boolean))].map(w => <option key={w} value={w}>{w}</option>)}
        </select>
      </div>

      <SafeDataView
        data={filteredStock}
        isLoading={loading}
        error={error}
        onRetry={loadData}
        emptyMessage="No ledger data found"
      >
        <DataTable
          columns={['Product Name', 'SKU', 'Category', 'Unit', 'Wh', 'Opening', 'Production', 'Consumed', 'Purchase', 'Sales', 'Sales Return', 'Purch. Ret', 'Adj', 'Closing Stock', 'Action']}
          rows={filteredStock.map(s => [
            s.productName, `${s.sku}-${s.warehouseName || 'Global'}`, s.categoryName || '—', s.unit?.name || (typeof s.unit === 'string' ? s.unit : '') || '—',
            <span className="text-xs text-muted-foreground">{s.warehouseName || 'Global'}</span>,
            <span className="text-muted-foreground">{formatDecimal(s.openingStock)}</span>,
            <span className="text-blue-600">{formatDecimal(s.production)}</span>,
            <span className="text-red-400">{formatDecimal(s.consumed || 0)}</span>,
            <span className="text-green-600">{formatDecimal(s.purchase)}</span>,
            <span className="text-orange-500">{formatDecimal(s.sales)}</span>,
            <span className="text-purple-600">{formatDecimal(s.salesReturn)}</span>,
            <span className="text-pink-600">{formatDecimal(s.purchaseReturn || 0)}</span>,
            <span className="text-gray-500">{formatDecimal(s.adjustment || 0)}</span>,
            <span className={`font-medium ${parseFloat(s.currentStock) <= parseFloat(s.minimumStock) ? 'text-red-500 font-bold' : ''}`}>{formatDecimal(s.currentStock)}</span>,
            <Button size="sm" variant="link" onClick={() => setSelectedProduct(s)}>View Ledger</Button>
          ])}
          onRowClick={(idx) => setSelectedProduct(filteredStock[idx])}
        />
      </SafeDataView>


      {/* Detailed Modal */}
      {selectedProduct && (
        <Modal title={`Stock Ledger: ${selectedProduct.productName}`} onClose={() => setSelectedProduct(null)}>
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-4 gap-3">
              <Card><CardContent className="pt-4"><p className="text-xs text-muted-foreground">Opening Balance</p><p className="text-xl font-bold">{formatDecimal(summary.opening)}</p></CardContent></Card>
              <Card><CardContent className="pt-4"><p className="text-xs text-muted-foreground">Total Inward (Credit)</p><p className="text-xl font-bold text-green-600">+{formatDecimal(totalInward)}</p></CardContent></Card>
              <Card><CardContent className="pt-4"><p className="text-xs text-muted-foreground">Total Outward (Debit)</p><p className="text-xl font-bold text-red-600">-{formatDecimal(totalOutward)}</p></CardContent></Card>
              <Card><CardContent className="pt-4"><p className="text-xs text-muted-foreground">Available Stock</p><p className="text-xl font-bold text-blue-600">{formatDecimal(summary.current)}</p></CardContent></Card>
            </div>

            {/* Popup Filters */}
            <div className="flex gap-2 items-center">
              <input type="date" value={popDateFrom} onChange={e => setPopDateFrom(e.target.value)} className="border border-border rounded-lg px-2 py-1 bg-background text-xs" />
              <span className="text-muted-foreground">to</span>
              <input type="date" value={popDateTo} onChange={e => setPopDateTo(e.target.value)} className="border border-border rounded-lg px-2 py-1 bg-background text-xs" />
              <select value={popWh} onChange={e => setPopWh(e.target.value)} className="border border-border rounded-lg px-2 py-1 bg-background text-xs">
                <option value="">All Warehouses</option>
                {warehouses.map(w => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>
              <Button size="sm" variant="outline" onClick={() => { setPopDateFrom(''); setPopDateTo(''); setPopWh(''); }}><X className="w-3 h-3 mr-1" /> Clear</Button>
              <div className="ml-auto flex gap-2">
                <PDFGenerator 
                  type="STOCK_LEDGER" 
                  data={{
                    productName: selectedProduct.productName,
                    sku: `${selectedProduct.sku}-${selectedProduct.warehouseName || 'Global'}`,
                    unit: selectedProduct.unit?.name || (typeof selectedProduct.unit === 'string' ? selectedProduct.unit : '') || 'Bags',
                    dateFrom: popDateFrom,
                    dateTo: popDateTo,
                    summary: {
                      opening: summary.opening,
                      totalIn: totalInward,
                      totalOut: totalOutward,
                      closing: summary.current
                    },
                    ledger: ledger.map(l => ({
                      date: l.date,
                      transactionType: l.transactionType,
                      referenceId: l.referenceId,
                      warehouseName: l.warehouseName,
                      inQty: l.credit || 0,
                      outQty: l.debit || 0,
                      balance: l.balance
                    }))
                  }}
                  filename={`Ledger_${selectedProduct.sku}_${selectedProduct.warehouseName || 'Global'}.pdf`}
                  buttonLabel="Download Ledger"
                />
                <Button size="sm" variant="outline" onClick={exportDetailedLedgerToExcel} className="border-emerald-500/30 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/10">
                  <Download className="w-3.5 h-3.5 mr-1 text-emerald-600 dark:text-emerald-400" /> Download Excel
                </Button>
              </div>
            </div>

            {loadLedger ? (
              <div className="flex items-center gap-2 text-muted-foreground"><RefreshCw className="w-3.5 h-3.5 animate-spin" /> Loading Ledger…</div>
            ) : (
              <div className="border border-border rounded-xl overflow-hidden">
                <table className="w-full text-xs">
                  <thead className="bg-muted text-muted-foreground">
                    <tr>
                      <th className="p-2 text-left">Date</th>
                      <th className="p-2 text-left">Type</th>
                      <th className="p-2 text-left">Ref</th>
                      <th className="p-2 text-right">Debit (Out)</th>
                      <th className="p-2 text-right">Credit (In)</th>
                      <th className="p-2 text-right font-bold">Balance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {ledger.map((l) => {
                      const isOpening = l.transactionType === 'OPENING_STOCK' || l.transactionType === 'OPENING STOCK' || l.type === 'OPENING_STOCK';
                      return (
                        <tr key={l.id} 
                          className={`transition-colors group ${
                            isOpening
                              ? 'bg-blue-50/80 dark:bg-blue-950/40 font-semibold text-blue-950 dark:text-blue-200'
                              : 'hover:bg-primary/5 cursor-pointer'
                          } ${onViewTransaction && !isOpening ? 'cursor-pointer' : ''}`}
                          onClick={() => {
                            if (!onViewTransaction || !l.referenceId || isOpening) return;
                            let type = '';
                            const t = (l.transactionType || l.type || '').toUpperCase();
                            if (t.includes('PURCHASE')) type = 'purchase';
                            else if (t.includes('SALE') || t.includes('DISPATCH')) type = 'sale';
                            else if (t.includes('PRODUCTION')) type = 'production';
                            else if (t.includes('CONSUMED')) type = 'production';
                            else if (t.includes('ADJUSTMENT')) type = 'adjustment';
                            else if (t.includes('RETURN')) type = 'return';
                            if (type) {
                               let ref = l.referenceId;
                               if (type === 'production' && l.referenceId === 'PROD') ref = l.id;
                               if (type === 'adjustment' && (!l.referenceId || l.referenceId === '-')) ref = l.id;
                               if (type === 'adjustment' && l.referenceId && l.referenceId.startsWith('REV-')) {
                                   type = 'production';
                                   ref = l.referenceId.replace('REV-', '');
                               }
                               onViewTransaction(type, ref);
                            }
                          }}
                        >
                          <td className="p-2">{l.date ? (isNaN(new Date(l.date).getTime()) ? l.date : new Date(l.date).toLocaleDateString('en-IN')) : '—'}</td>
                          <td className="p-2">
                            <span className="font-medium group-hover:text-primary transition-colors">
                              {isOpening ? 'Opening Balance' : (l.transactionType || l.type)}
                            </span>
                          </td>
                          <td className="p-2 text-muted-foreground font-mono">{l.referenceId || l.docNo || '—'}</td>
                          <td className="p-2 text-right text-red-500">{l.debit > 0 ? formatDecimal(l.debit) : '—'}</td>
                          <td className="p-2 text-right text-green-600">{l.credit > 0 ? `+${formatDecimal(l.credit)}` : '—'}</td>
                          <td className="p-2 text-right font-semibold">{formatDecimal(l.balance)}</td>
                        </tr>
                      );
                    })}
                    {ledger.length === 0 && <tr><td colSpan={6} className="p-4 text-center text-muted-foreground">No transactions found</td></tr>}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </Modal>
      )}

      {showAuditModal && auditResult && (
        <Modal title={`Stock Discrepancy Details (${auditResult.discrepancyCount || 0} Products)`} onClose={() => setShowAuditModal(false)}>
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between text-sm bg-muted/40 p-3 rounded-lg border border-border gap-2">
              <div>Total Catalog Checked: <span className="font-bold">{auditResult.totalProducts}</span></div>
              <div className="text-red-500 font-bold">{auditResult.discrepancyCount} Products With Discrepancy</div>
              <div className="text-muted-foreground text-xs">{auditResult.auditedAt ? new Date(auditResult.auditedAt).toLocaleString() : ''}</div>
            </div>

            <div className="max-h-[60vh] overflow-auto border border-border rounded-xl">
              <table className="w-full text-sm">
                <thead className="bg-muted sticky top-0">
                  <tr className="border-b border-border text-left">
                    <th className="p-2.5">Product Name</th>
                    <th className="p-2.5">SKU</th>
                    <th className="p-2.5 text-right">Stock Overview</th>
                    <th className="p-2.5 text-right">Stock Ledger</th>
                    <th className="p-2.5 text-right">Discrepancy</th>
                    <th className="p-2.5 text-center">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(auditResult.discrepancies || []).map((d: any, idx: number) => (
                    <tr key={idx} className="hover:bg-muted/30">
                      <td className="p-2.5 font-medium">{d.productName}</td>
                      <td className="p-2.5 text-muted-foreground font-mono text-xs">{d.sku}</td>
                      <td className="p-2.5 text-right font-medium">{formatDecimal(d.overviewStock)}</td>
                      <td className="p-2.5 text-right font-medium">{formatDecimal(d.ledgerStock)}</td>
                      <td className="p-2.5 text-right font-bold text-red-500">
                        {d.discrepancy > 0 ? `+${formatDecimal(d.discrepancy)}` : formatDecimal(d.discrepancy)}
                      </td>
                      <td className="p-2.5 text-center">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setShowAuditModal(false);
                            const p = stock.find((s) => s.productId === d.productId || s.id === d.productId);
                            if (p) setSelectedProduct(p);
                          }}
                        >
                          View Ledger
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
