import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { Trash2, Search, RefreshCw, ArrowLeft, User, FileText } from 'lucide-react';
import apiClient from '@/api/client';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { useToast } from '@/hooks/use-toast';
import { cn } from '@/lib/utils';

interface DeletedLedgerEntry {
  id: string;
  labour_id: string;
  employee_name: string;
  employee_code: string;
  department: string;
  designation: string;
  date: string;
  type: string;
  description: string;
  amount: number;
  reference_id?: string | null;
  payment_mode?: string;
  payment_reference?: string;
  delete_reason: string;
  deleted_by: string;
  deleted_at: string | null;
}

const formatCurrency = (v: number) =>
  `₹${Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

export default function DeletedLedgerEntriesPage() {
  const navigate = useNavigate();
  const { toast } = useToast();

  const [entries, setEntries] = useState<DeletedLedgerEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedEmployee, setSelectedEmployee] = useState('ALL');
  const [selectedType, setSelectedType] = useState('ALL');

  const fetchDeletedEntries = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiClient<DeletedLedgerEntry[]>('/hr/ledger/deleted');
      const data = res?.data ?? [];
      setEntries(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error('Failed to fetch deleted ledger entries:', err);
      toast({
        title: 'Error',
        description: 'Could not load deleted ledger entries.',
        variant: 'destructive',
      });
      setEntries([]);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    fetchDeletedEntries();
  }, [fetchDeletedEntries]);

  const employeeOptions = useMemo(() => {
    const map = new Map<string, string>();
    entries.forEach((e) => {
      if (e.labour_id && !map.has(e.labour_id)) {
        map.set(e.labour_id, e.employee_code ? `${e.employee_name} (${e.employee_code})` : e.employee_name);
      }
    });
    return Array.from(map.entries()).sort((a, b) => a[1].localeCompare(b[1]));
  }, [entries]);

  const typeOptions = useMemo(() => {
    const set = new Set<string>();
    entries.forEach((e) => {
      if (e.type) set.add(e.type);
    });
    return Array.from(set).sort();
  }, [entries]);

  const filteredEntries = useMemo(() => {
    const q = searchQuery.toLowerCase().trim();
    return entries.filter((e) => {
      if (selectedEmployee !== 'ALL' && e.labour_id !== selectedEmployee) return false;
      if (selectedType !== 'ALL' && e.type !== selectedType) return false;
      if (!q) return true;
      return (
        (e.employee_name || '').toLowerCase().includes(q) ||
        (e.employee_code || '').toLowerCase().includes(q) ||
        (e.description || '').toLowerCase().includes(q) ||
        (e.delete_reason || '').toLowerCase().includes(q) ||
        (e.deleted_by || '').toLowerCase().includes(q) ||
        (e.payment_reference || '').toLowerCase().includes(q)
      );
    });
  }, [entries, searchQuery, selectedEmployee, selectedType]);

  const totalAmount = useMemo(
    () => filteredEntries.reduce((sum, e) => sum + Math.abs(Number(e.amount) || 0), 0),
    [filteredEntries]
  );

  return (
    <div className="flex-1 w-full min-w-0 p-4 md:p-6 bg-background text-foreground space-y-5">
      {/* Header */}
      <div className="bg-card border border-border rounded-xl p-4 md:p-5 shadow-xs flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="p-2.5 rounded-xl bg-rose-600 text-white shadow-sm">
            <Trash2 className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h1 className="text-lg md:text-xl font-bold tracking-tight">
                Deleted Ledger Entries
              </h1>
              <Badge variant="outline" className="border-rose-300 text-rose-700 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/30 font-mono text-xs">
                {filteredEntries.length} {filteredEntries.length === 1 ? 'Entry' : 'Entries'}
              </Badge>
            </div>
            <p className="text-xs text-muted-foreground mt-0.5">
              Audit trail of soft-deleted employee salary, advance, and payment ledger entries with deletion reasons.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/hr/manage?tab=ledger')}
            className="h-8 text-xs font-semibold gap-1.5"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to Employee Ledger
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={fetchDeletedEntries}
            disabled={loading}
            className="h-8 text-xs font-semibold gap-1.5"
          >
            <RefreshCw className={cn('w-3.5 h-3.5', loading && 'animate-spin')} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Filters & Summary */}
      <Card>
        <CardContent className="p-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative min-w-[230px]">
              <Search className="w-3.5 h-3.5 text-muted-foreground absolute left-2.5 top-2.5" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search employee, particulars, reason, ref..."
                className="h-8 pl-8 text-xs"
              />
            </div>

            <select
              value={selectedEmployee}
              onChange={(e) => setSelectedEmployee(e.target.value)}
              className="h-8 px-2.5 text-xs rounded-lg border border-border bg-background font-medium"
            >
              <option value="ALL">All Employees</option>
              {employeeOptions.map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </select>

            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="h-8 px-2.5 text-xs rounded-lg border border-border bg-background font-medium"
            >
              <option value="ALL">All Types</option>
              {typeOptions.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>

          <div className="text-xs text-muted-foreground font-medium">
            Total Deleted Value:{' '}
            <span className="font-mono font-bold text-rose-700 dark:text-rose-400">
              {formatCurrency(totalAmount)}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Table / Empty State */}
      <div className="bg-card border border-rose-200 dark:border-rose-900/50 rounded-xl shadow-xs overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-xs text-muted-foreground flex flex-col items-center gap-2">
            <RefreshCw className="w-5 h-5 animate-spin text-rose-600" />
            <span>Loading deleted ledger entries...</span>
          </div>
        ) : filteredEntries.length === 0 ? (
          <div className="py-16 text-center space-y-2 px-4">
            <FileText className="w-9 h-9 text-muted-foreground/40 mx-auto" />
            <h3 className="text-sm font-bold text-foreground">No Deleted Ledger Entries</h3>
            <p className="text-xs text-muted-foreground max-w-md mx-auto">
              No deleted employee ledger entries match the current filters.
            </p>
          </div>
        ) : (
          <>
            {/* Desktop Table */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-muted/60 text-muted-foreground uppercase text-[10px] font-bold tracking-wider border-b border-border">
                  <tr>
                    <th className="py-2.5 px-3">Employee</th>
                    <th className="py-2.5 px-3">Date</th>
                    <th className="py-2.5 px-3">Type</th>
                    <th className="py-2.5 px-3">Particulars</th>
                    <th className="py-2.5 px-3 text-right">Amount</th>
                    <th className="py-2.5 px-3">Deletion Reason</th>
                    <th className="py-2.5 px-3">Deleted By</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {filteredEntries.map((d) => (
                    <tr key={d.id} className="hover:bg-muted/30 transition-colors">
                      <td className="py-2.5 px-3">
                        <div className="font-semibold text-foreground flex items-center gap-1.5">
                          <User className="w-3.5 h-3.5 text-muted-foreground shrink-0" />
                          <span>{d.employee_name}</span>
                        </div>
                        {(d.employee_code || d.department) && (
                          <div className="text-[10px] text-muted-foreground pl-5">
                            {[d.employee_code, d.department].filter(Boolean).join(' · ')}
                          </div>
                        )}
                      </td>
                      <td className="py-2.5 px-3 font-mono whitespace-nowrap text-muted-foreground">
                        {d.date}
                      </td>
                      <td className="py-2.5 px-3 whitespace-nowrap">
                        <Badge variant="outline" className="text-[10px] line-through">
                          {d.type}
                        </Badge>
                      </td>
                      <td className="py-2.5 px-3">
                        <div className="line-through text-foreground/75">{d.description}</div>
                        {d.payment_reference && (
                          <div className="text-[10px] text-muted-foreground">Ref: {d.payment_reference}</div>
                        )}
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono whitespace-nowrap font-semibold">
                        {formatCurrency(Math.abs(d.amount))} {d.amount < 0 ? '(Dr)' : '(Cr)'}
                      </td>
                      <td className="py-2.5 px-3 font-medium text-rose-700 dark:text-rose-400">
                        {d.delete_reason || '—'}
                      </td>
                      <td className="py-2.5 px-3 whitespace-nowrap text-[11px]">
                        <div className="font-medium text-foreground">{d.deleted_by || 'Admin'}</div>
                        {d.deleted_at && (
                          <div className="text-[10px] text-muted-foreground">
                            {new Date(d.deleted_at).toLocaleString('en-IN')}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile Cards */}
            <div className="md:hidden divide-y divide-border">
              {filteredEntries.map((d) => (
                <div key={d.id} className="p-3.5 space-y-2 text-xs">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-bold text-foreground">{d.employee_name}</div>
                      <div className="text-[10px] text-muted-foreground font-mono">
                        {d.date} {d.employee_code ? `· ${d.employee_code}` : ''}
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="font-mono font-bold text-foreground">
                        {formatCurrency(Math.abs(d.amount))} {d.amount < 0 ? '(Dr)' : '(Cr)'}
                      </div>
                      <Badge variant="outline" className="text-[10px] line-through mt-0.5">
                        {d.type}
                      </Badge>
                    </div>
                  </div>
                  <div className="line-through text-foreground/75">{d.description}</div>
                  {d.payment_reference && (
                    <div className="text-[10px] text-muted-foreground">Ref: {d.payment_reference}</div>
                  )}
                  <div className="bg-rose-50/70 dark:bg-rose-950/20 border border-rose-200/70 dark:border-rose-900/40 rounded-md p-2 text-[11px]">
                    <span className="font-semibold text-rose-700 dark:text-rose-400">Reason: </span>
                    <span className="text-rose-800 dark:text-rose-300">{d.delete_reason || '—'}</span>
                  </div>
                  <div className="text-[10px] text-muted-foreground flex items-center justify-between">
                    <span>Deleted by: {d.deleted_by || 'Admin'}</span>
                    {d.deleted_at && <span>{new Date(d.deleted_at).toLocaleString('en-IN')}</span>}
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
