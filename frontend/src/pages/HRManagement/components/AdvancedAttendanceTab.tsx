import React, { useState, useEffect, useMemo } from 'react';
import { Button } from '@/components/ui/button';
import { useHREmployees, useHRAttendance, useHRAttendanceMutations } from '@/hooks/hr/useHR';
import { SafeDataView } from '@/components/SafeDataView';
import { Save, Edit } from 'lucide-react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';

const EMPTY_ARRAY: any[] = [];

export const AdvancedAttendanceTab: React.FC = () => {
  const currentMonthStr = new Date().toISOString().slice(0, 7);
  const currentDayStr = new Date().toISOString().slice(0, 10);
  const [selectedMonth, setSelectedMonth] = useState<string>(currentMonthStr);
  const [selectedMobileDate, setSelectedMobileDate] = useState<string>(currentDayStr);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState('ALL');
  
  useEffect(() => {
    if (!selectedMobileDate.startsWith(selectedMonth)) {
      setSelectedMobileDate(`${selectedMonth}-01`);
    }
  }, [selectedMonth]);
  
  const { data: employees = EMPTY_ARRAY, isLoading: empLoading } = useHREmployees();
  const { data: attendance = EMPTY_ARRAY, isLoading: attLoading, refetch } = useHRAttendance(selectedMonth);
  const { saveAttendance } = useHRAttendanceMutations();

  // state format: formData[empId][YYYY-MM-DD] = { status, daily_advance, ot_hours, ... }
  const [formData, setFormData] = useState<any>({});
  
  // Detail Modal states
  const [detailCell, setDetailCell] = useState<{empId: string, dateStr: string, empName: string} | null>(null);
  const [advanceCell, setAdvanceCell] = useState<{empId: string, dateStr: string, empName: string} | null>(null);

  const daysInMonth = useMemo(() => {
    if (!selectedMonth) return 30;
    const [year, month] = selectedMonth.split('-');
    return new Date(parseInt(year), parseInt(month), 0).getDate();
  }, [selectedMonth]);
  
  const daysArray = Array.from({length: daysInMonth}, (_, i) => {
    const day = i + 1;
    return `${selectedMonth}-${day.toString().padStart(2, '0')}`;
  });

  const filteredEmployees = useMemo(() => {
    let result = employees.filter(
      (emp: any) => emp.active !== false && emp.is_active !== false && emp.employee_type !== 'NONE'
    );
    
    if (filterType !== 'ALL') {
      result = result.filter((emp: any) => emp.employee_type === filterType);
    }
    
    if (searchQuery) {
      const lowerQ = searchQuery.toLowerCase();
      result = result.filter((emp: any) => 
        emp.name.toLowerCase().includes(lowerQ) || 
        (emp.department && emp.department.toLowerCase().includes(lowerQ))
      );
    }
    return result;
  }, [employees, searchQuery, filterType]);

  useEffect(() => {
    if (!employees.length) return;
    const initialForm: any = {};
    
    // Initialize structure
    employees.forEach((emp: any) => {
      initialForm[emp.id] = {};
    });

    // Populate with existing attendance
    attendance.forEach((r: any) => {
      if (initialForm[r.labour_id]) {
        initialForm[r.labour_id][r.date] = { ...r };
      }
    });

    setFormData(initialForm);
  }, [employees, attendance, selectedMonth]);

  const handleFieldChange = (empId: string, dateStr: string, field: string, value: any) => {
    setFormData((prev: any) => {
      const empData = prev[empId] || {};
      const record = empData[dateStr] || { labour_id: empId, date: dateStr, status: 'PRESENT' };
      return {
        ...prev,
        [empId]: {
          ...empData,
          [dateStr]: { ...record, [field]: value }
        }
      };
    });
  };

  const handleSave = async () => {
    // Flatten formData into an array of records
    const recordsToSave: any[] = [];
    Object.values(formData).forEach((empRecords: any) => {
      Object.values(empRecords).forEach((record: any) => {
        recordsToSave.push(record);
      });
    });
    
    if(recordsToSave.length > 0) {
      await saveAttendance(recordsToSave);
      refetch();
    }
  };

  const isLoading = empLoading || attLoading;

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-3 bg-card p-3 sm:p-4 rounded-xl border border-border">
        <div>
          <h2 className="text-base sm:text-lg font-bold leading-tight">Monthly Attendance Grid</h2>
          <p className="text-xs text-muted-foreground mt-0.5 hidden sm:block">Mark attendance and daily advances across the entire month.</p>
        </div>
        <div className="flex flex-col sm:flex-row flex-wrap gap-3 w-full md:w-auto items-stretch sm:items-center">
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm bg-background w-full sm:w-auto"
          >
            <option value="ALL">All Types</option>
            <option value="FIXED">Fixed Salary</option>
            <option value="VARIABLE">Daily Wage</option>
          </select>
          <input 
            type="text" 
            placeholder="Search employee..." 
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm bg-background w-full sm:flex-1 min-w-[150px]"
          />
          <input 
            type="month" 
            value={selectedMonth} 
            onChange={e => setSelectedMonth(e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm bg-background font-semibold w-full sm:w-auto"
          />
          <Button onClick={handleSave} className="gap-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg shadow-sm w-full sm:w-auto">
            <Save className="w-4 h-4" /> Save All
          </Button>
        </div>
      </div>

      {/* Mobile Date Selector */}
      <div className="sm:hidden flex overflow-x-auto gap-2 pb-2 snap-x scrollbar-hide">
        {daysArray.map((dateStr, i) => (
          <button
            key={dateStr}
            onClick={() => setSelectedMobileDate(dateStr)}
            className={`flex-none snap-center px-4 py-2 rounded-xl text-sm font-bold border transition-colors
              ${selectedMobileDate === dateStr ? 'bg-primary text-primary-foreground border-primary' : 'bg-card text-foreground border-border'}`}
          >
            {i + 1}
          </button>
        ))}
      </div>

      <SafeDataView isLoading={isLoading} error={null} data={employees} onRetry={refetch}>
        <div className="bg-card rounded-xl border border-border overflow-auto max-h-[calc(100vh-250px)]">
          <table className="w-full text-sm text-left border-collapse">
            <thead className="bg-muted/50 text-muted-foreground sticky top-0 z-10 shadow-sm backdrop-blur-sm">
              <tr>
                <th className="p-3 font-medium sticky left-0 bg-muted/95 backdrop-blur z-10 border-r border-border min-w-[200px]">Employee</th>
                {daysArray.map((dateStr, i) => (
                  <th key={dateStr} className={`p-2 text-center font-bold border-b border-r border-border text-xs min-w-[80px] ${selectedMobileDate !== dateStr ? 'hidden sm:table-cell' : ''}`}>
                    {i + 1}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filteredEmployees.map((emp: any) => (
                <tr key={emp.id} className="hover:bg-muted/10 border-b border-border">
                  <td className="p-3 font-medium sticky left-0 bg-card z-10 border-r border-border shadow-[2px_0_5px_-2px_rgba(0,0,0,0.1)]">
                    <div className="flex flex-col">
                      <span>{emp.name}</span>
                      <span className="text-[10px] text-muted-foreground">{emp.employee_type}</span>
                    </div>
                  </td>
                  {daysArray.map(dateStr => {
                    const cell = formData[emp.id]?.[dateStr] || {};
                    const status = cell.status || 'PRESENT'; // default if empty conceptually
                    
                    return (
                      <td key={dateStr} className={`p-1 border-r border-border align-top relative group ${selectedMobileDate !== dateStr ? 'hidden sm:table-cell' : ''}`}>
                        <div className="flex flex-col gap-1 h-full">
                          <select 
                            value={cell.status || ''} 
                            onChange={e => handleFieldChange(emp.id, dateStr, 'status', e.target.value)}
                            className={`border-0 rounded px-1 py-1 text-xs w-full font-bold focus:ring-1 focus:ring-primary
                              ${status === 'PRESENT' ? 'bg-green-100 text-green-700' : ''}
                              ${status === 'ABSENT' ? 'bg-red-100 text-red-700' : ''}
                              ${status === 'HALF_DAY' ? 'bg-yellow-100 text-yellow-700' : ''}
                              ${status === 'WEEKLY_OFF' ? 'bg-gray-100 text-gray-500' : ''}
                              ${status === 'LEAVE' ? 'bg-blue-100 text-blue-700' : ''}
                            `}
                          >
                            <option value="">-</option>
                            <option value="PRESENT">P</option>
                            <option value="ABSENT">A</option>
                            <option value="HALF_DAY">HD</option>
                            <option value="WEEKLY_OFF">WO</option>
                            <option value="LEAVE">L</option>
                          </select>
                          
                          <button 
                            onClick={() => setAdvanceCell({empId: emp.id, dateStr, empName: emp.name})}
                            className={`w-full text-[10px] border rounded px-1 py-0.5 text-center transition-colors mt-0.5
                              ${cell.daily_advance ? 'border-primary bg-primary/10 text-primary font-bold' : 'border-transparent hover:border-border text-muted-foreground bg-transparent'}`}
                          >
                            {cell.daily_advance ? `₹${cell.daily_advance}` : 'Adv ₹'}
                          </button>

                          {emp.is_ot_eligible && (
                            <input 
                              type="number" 
                              min="0"
                              step="0.5"
                              placeholder="OT (hrs)"
                              title="OT Hours"
                              className="w-full text-[10px] border border-transparent hover:border-border focus:border-primary rounded px-1 py-0.5 text-center mt-0.5 bg-transparent focus:bg-background transition-colors"
                              value={cell.ot_hours !== undefined ? cell.ot_hours : ''}
                              onChange={e => handleFieldChange(emp.id, dateStr, 'ot_hours', e.target.value)}
                            />
                          )}
                          
                          {emp.is_late_deduction_eligible && (
                            <input 
                              type="number" 
                              min="0"
                              step="0.5"
                              placeholder="Late (hrs)"
                              title="Late Deduction Hours"
                              className="w-full text-[10px] border border-transparent hover:border-border focus:border-primary rounded px-1 py-0.5 text-center mt-0.5 bg-transparent focus:bg-background transition-colors"
                              value={cell.late_hours !== undefined ? cell.late_hours : ''}
                              onChange={e => handleFieldChange(emp.id, dateStr, 'late_hours', e.target.value)}
                            />
                          )}

                          {emp.is_km_eligible && (
                            <input 
                              type="number" 
                              min="0"
                              step="1"
                              placeholder="KM"
                              title="KM Travelled (Bike/Car)"
                              className="w-full text-[10px] border border-transparent hover:border-border focus:border-primary rounded px-1 py-0.5 text-center mt-0.5 bg-transparent focus:bg-background transition-colors"
                              value={cell.km_travelled !== undefined ? cell.km_travelled : ''}
                              onChange={e => {
                                handleFieldChange(emp.id, dateStr, 'km_travelled', e.target.value);
                                if (!cell.travel_vehicle && Number(e.target.value) > 0) {
                                  handleFieldChange(emp.id, dateStr, 'travel_vehicle', 'BIKE'); // Default to bike if not set
                                }
                              }}
                            />
                          )}

                          {emp.is_bag_eligible && (
                            <input 
                              type="number" 
                              min="0"
                              step="1"
                              placeholder="Bags"
                              title="Bags Produced"
                              className="w-full text-[10px] border border-transparent hover:border-border focus:border-primary rounded px-1 py-0.5 text-center mt-0.5 bg-transparent focus:bg-background transition-colors"
                              value={cell.bags_produced !== undefined ? cell.bags_produced : ''}
                              onChange={e => handleFieldChange(emp.id, dateStr, 'bags_produced', e.target.value)}
                            />
                          )}
                          
                          {/* Details edit button just in case they need to set Bags or override vehicle type */}
                          <button 
                            onClick={() => setDetailCell({empId: emp.id, dateStr, empName: emp.name})}
                            className="absolute top-1 right-1 opacity-0 group-hover:opacity-100 bg-white shadow-sm border border-border p-0.5 rounded text-muted-foreground hover:text-primary transition-opacity"
                            title="More details (Bags, Vehicle Type, etc)"
                          >
                            <Edit className="w-3 h-3" />
                          </button>
                        </div>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </SafeDataView>

      {/* Details Modal */}
      <Dialog open={!!detailCell} onOpenChange={(open) => !open && setDetailCell(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Extra Details: {detailCell?.empName}</DialogTitle>
            <p className="text-sm text-muted-foreground">Date: {detailCell?.dateStr}</p>
          </DialogHeader>
          
          {detailCell && (() => {
            const row = formData[detailCell.empId]?.[detailCell.dateStr] || {};
            const currentEmp = employees.find((e: any) => e.id === detailCell.empId);
            return (
              <div className="space-y-4 py-4">
                <div className="grid grid-cols-2 gap-4">
                  {currentEmp?.is_ot_eligible && (
                    <div className="space-y-2">
                      <label className="text-sm font-medium flex justify-between">
                        <span>OT Hours</span>
                        {Number(row.ot_hours) > 0 && <span className="text-green-600 font-bold">₹{(Number(row.ot_hours) * (currentEmp.employee_type === 'FIXED' ? currentEmp.base_salary_monthly / 30 / 8 : currentEmp.dailywage / 8) * (currentEmp.overtime_hourly_rate || 0)).toFixed(2)}</span>}
                      </label>
                      <input type="number" min="0" step="0.5" className="w-full border rounded-lg px-3 py-2 text-sm"
                        value={row.ot_hours || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'ot_hours', Number(e.target.value))} />
                    </div>
                  )}
                  {currentEmp?.is_late_deduction_eligible && (
                    <div className="space-y-2">
                      <label className="text-sm font-medium flex justify-between">
                        <span>Late Hours</span>
                        {Number(row.late_hours) > 0 && <span className="text-red-600 font-bold">-₹{(Number(row.late_hours) * (currentEmp.employee_type === 'FIXED' ? currentEmp.base_salary_monthly / 30 / 8 : currentEmp.dailywage / 8) * (currentEmp.late_deduction_rate || 0)).toFixed(2)}</span>}
                      </label>
                      <input type="number" min="0" step="0.5" className="w-full border rounded-lg px-3 py-2 text-sm"
                        value={row.late_hours || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'late_hours', Number(e.target.value))} />
                    </div>
                  )}
                  {currentEmp?.is_km_eligible && (
                    <>
                      <div className="space-y-2 col-span-2 md:col-span-1">
                        <label className="text-sm font-medium">Vehicle Used</label>
                        <select className="w-full border rounded-lg px-3 py-2 text-sm"
                          value={row.travel_vehicle || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'travel_vehicle', e.target.value)}>
                          <option value="">- None -</option>
                          <option value="BIKE">Bike</option>
                          <option value="CAR">Car</option>
                          <option value="OTHER">Other</option>
                        </select>
                      </div>
                      
                      {(row.travel_vehicle === 'BIKE' || row.travel_vehicle === 'CAR') && (
                        <div className="space-y-2">
                          <label className="text-sm font-medium">KM Travelled</label>
                          <input type="number" min="0" step="1" className="w-full border rounded-lg px-3 py-2 text-sm"
                            value={row.km_travelled || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'km_travelled', Number(e.target.value))} />
                        </div>
                      )}
                      
                      {row.travel_vehicle === 'OTHER' && (
                        <div className="space-y-2">
                          <label className="text-sm font-medium">Actual Amount (₹)</label>
                          <input type="number" min="0" step="0.01" className="w-full border rounded-lg px-3 py-2 text-sm"
                            value={row.actual_travel_amount || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'actual_travel_amount', Number(e.target.value))} />
                        </div>
                      )}
                    </>
                  )}
                  {currentEmp?.is_bag_eligible && (
                    <div className="space-y-2">
                      <label className="text-sm font-medium">Bags Produced</label>
                      <input type="number" min="0" step="1" className="w-full border rounded-lg px-3 py-2 text-sm"
                        value={row.bags_produced || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'bags_produced', Number(e.target.value))} />
                    </div>
                  )}
                  <div className="space-y-2 col-span-2">
                    <label className="text-sm font-medium">Sales Achieved (₹)</label>
                    <input type="number" min="0" step="1" className="w-full border rounded-lg px-3 py-2 text-sm"
                      value={row.sales_achieved || ''} onChange={e => handleFieldChange(detailCell.empId, detailCell.dateStr, 'sales_achieved', Number(e.target.value))} />
                  </div>
                </div>
                <div className="pt-4 flex justify-end">
                  <Button onClick={() => setDetailCell(null)}>Done</Button>
                </div>
              </div>
            );
          })()}
        </DialogContent>
      </Dialog>

      {/* Advance Modal */}
      <Dialog open={!!advanceCell} onOpenChange={(open) => !open && setAdvanceCell(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Advance Details: {advanceCell?.empName}</DialogTitle>
            <p className="text-sm text-muted-foreground">Date: {advanceCell?.dateStr}</p>
          </DialogHeader>
          
          {advanceCell && (() => {
            const row = formData[advanceCell.empId]?.[advanceCell.dateStr] || {};
            return (
              <div className="space-y-4 py-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Advance Amount (₹)</label>
                    <input type="number" min="0" step="0.01" className="w-full border rounded-lg px-3 py-2 text-sm"
                      value={row.daily_advance || ''} onChange={e => handleFieldChange(advanceCell.empId, advanceCell.dateStr, 'daily_advance', Number(e.target.value))} />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Medium of Transfer</label>
                    <select className="w-full border rounded-lg px-3 py-2 text-sm"
                      value={row.advance_medium || ''} onChange={e => handleFieldChange(advanceCell.empId, advanceCell.dateStr, 'advance_medium', e.target.value)}>
                      <option value="">- Select -</option>
                      <option value="CASH">Cash</option>
                      <option value="UPI">UPI</option>
                      <option value="BANK_TRANSFER">Bank Transfer</option>
                    </select>
                  </div>
                  <div className="space-y-2 col-span-2">
                    <label className="text-sm font-medium">Advance Slip No.</label>
                    <input type="text" className="w-full border rounded-lg px-3 py-2 text-sm"
                      value={row.advance_slip_no || ''} onChange={e => handleFieldChange(advanceCell.empId, advanceCell.dateStr, 'advance_slip_no', e.target.value)} />
                  </div>
                  <div className="space-y-2 col-span-2">
                    <label className="text-sm font-medium">Note / Remarks</label>
                    <textarea className="w-full border rounded-lg px-3 py-2 text-sm" rows={3}
                      value={row.advance_note || ''} onChange={e => handleFieldChange(advanceCell.empId, advanceCell.dateStr, 'advance_note', e.target.value)} />
                  </div>
                </div>
                <div className="pt-4 flex justify-end">
                  <Button onClick={() => setAdvanceCell(null)}>Done</Button>
                </div>
              </div>
            );
          })()}
        </DialogContent>
      </Dialog>
    </div>
  );
};
