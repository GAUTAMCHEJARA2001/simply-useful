import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Award,
  Bell,
  CalendarCheck,
  CheckCircle2,
  Clock,
  Download,
  FastForward,
  FileText,
  ListChecks,
  Plus,
  Repeat,
  Send,
  Star,
  Trash2,
  TrendingUp,
  Users,
  XCircle,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { useToast } from '@/hooks/use-toast';
import { useAuth } from '@/contexts/AuthContext';
import { useFinancialYear } from '@/contexts/FinancialYearContext';
import {
  DailyPlanTask,
  PlanTaskPriority,
  PlanTaskStatus,
  PlannerAnalyticsResponse,
  PlannerDayResponse,
  plannerService,
} from '@/api/services/planner.service';

const CATEGORIES = ['GENERAL', 'SALES', 'FOLLOW_UP', 'ACCOUNTS', 'OPERATIONS', 'ADMIN', 'MEETING'];
const PRIORITIES: PlanTaskPriority[] = ['HIGH', 'MEDIUM', 'LOW'];

const STATUS_BADGE: Record<PlanTaskStatus, { label: string; className: string }> = {
  PLANNED: { label: 'Planned', className: 'bg-slate-100 text-slate-700 border-slate-200' },
  IN_PROGRESS: { label: 'In Progress', className: 'bg-blue-100 text-blue-700 border-blue-200' },
  COMPLETED: { label: 'Completed', className: 'bg-emerald-100 text-emerald-700 border-emerald-200' },
  PARTIAL: { label: 'Partial', className: 'bg-amber-100 text-amber-800 border-amber-200' },
  NOT_DONE: { label: 'Not Done', className: 'bg-rose-100 text-rose-700 border-rose-200' },
  CARRIED_FORWARD: { label: 'Carried Forward', className: 'bg-purple-100 text-purple-700 border-purple-200' },
};

const PRIORITY_BADGE: Record<PlanTaskPriority, string> = {
  HIGH: 'bg-rose-50 text-rose-700 border-rose-200',
  MEDIUM: 'bg-amber-50 text-amber-700 border-amber-200',
  LOW: 'bg-slate-50 text-slate-600 border-slate-200',
};

function getIstTodayStr(): string {
  return new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
}

function getDateDaysAgoStr(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toLocaleDateString('en-CA', { timeZone: 'Asia/Kolkata' });
}

export default function DailyPlannerPage() {
  const { toast } = useToast();
  const { user } = useAuth();

  const roleUpper = (user?.role || '').toUpperCase();
  const isSuperAdmin =
    Boolean((user as any)?.is_superuser) ||
    ['SUPERADMIN', 'SUPER_ADMIN'].includes(roleUpper);
  const isManager =
    isSuperAdmin ||
    roleUpper === 'HR';

  const [activeTab, setActiveTab] = useState<'today' | 'tomorrow' | 'analysis' | 'team'>('today');
  const [selectedDate, setSelectedDate] = useState<string>(getIstTodayStr);
  const [dayData, setDayData] = useState<PlannerDayResponse | null>(null);
  const [loadingDay, setLoadingDay] = useState(false);

  // Add Task Form
  const [newTitle, setNewTitle] = useState('');
  const [newCategory, setNewCategory] = useState('GENERAL');
  const [newPriority, setNewPriority] = useState<PlanTaskPriority>('MEDIUM');
  const [newHours, setNewHours] = useState('1');
  const [newDescription, setNewDescription] = useState('');
  const [assigneeId, setAssigneeId] = useState('');
  const [saveAsRecurring, setSaveAsRecurring] = useState(false);
  const [creatingTask, setCreatingTask] = useState(false);

  // Daily Work Report Form
  const [reportSummary, setReportSummary] = useState('');
  const [reportUnplanned, setReportUnplanned] = useState('');
  const [reportBlockers, setReportBlockers] = useState('');
  const [reportTomorrowFocus, setReportTomorrowFocus] = useState('');
  const [savingReport, setSavingReport] = useState(false);

  // Per-task drafts & miss-reason prompt
  const [taskDrafts, setTaskDrafts] = useState<
    Record<string, { outcome: string; miss_tag: string; miss_reason: string; actual_hours: string }>
  >({});
  const [missPromptTaskId, setMissPromptTaskId] = useState<string | null>(null);

  // Analytics & Team Evaluation
  const { selectedFY, fyBounds } = useFinancialYear();
  const [startDate, setStartDate] = useState<string>(() => getDateDaysAgoStr(13));
  const [endDate, setEndDate] = useState<string>(getIstTodayStr);
  const lastPlannerFYRef = React.useRef(selectedFY);
  useEffect(() => {
    if (lastPlannerFYRef.current === selectedFY) return;
    lastPlannerFYRef.current = selectedFY;
    const fmt = (d: Date) =>
      `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    if (selectedFY === 'ALL') {
      setStartDate('2020-04-01');
      setEndDate(getIstTodayStr());
    } else if (fyBounds) {
      setStartDate(fmt(fyBounds.start));
      setEndDate(fmt(new Date(fyBounds.endExclusive.getTime() - 86400000)));
    }
  }, [selectedFY, fyBounds]);
  const [selectedUserId, setSelectedUserId] = useState<string>('');
  const [analytics, setAnalytics] = useState<PlannerAnalyticsResponse | null>(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [reviewDrafts, setReviewDrafts] = useState<Record<string, { rating: number; comment: string }>>({});

  const loadDay = useCallback(async () => {
    setLoadingDay(true);
    try {
      const res = await plannerService.getDay(selectedDate);
      const data = res.data?.data;
      setDayData(data);
      setReportSummary(data?.report?.summary || '');
      setReportUnplanned(data?.report?.unplanned_work || '');
      setReportBlockers(data?.report?.blockers || '');
      setReportTomorrowFocus(data?.report?.tomorrow_focus || '');

      const drafts: Record<
        string,
        { outcome: string; miss_tag: string; miss_reason: string; actual_hours: string }
      > = {};
      [...(data?.tasks || []), ...(data?.tomorrow_tasks || [])].forEach((t) => {
        drafts[t.id] = {
          outcome: t.actual_outcome || '',
          miss_tag: t.miss_tag || '',
          miss_reason: t.miss_reason || '',
          actual_hours: String(t.actual_hours ?? 0),
        };
      });
      setTaskDrafts(drafts);
    } catch (err: any) {
      toast({
        title: 'Failed to load daily planner',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    } finally {
      setLoadingDay(false);
    }
  }, [selectedDate, toast]);

  const loadAnalytics = useCallback(
    async (scope: 'me' | 'team') => {
      setLoadingAnalytics(true);
      try {
        const res = await plannerService.getAnalytics({
          start_date: startDate,
          end_date: endDate,
          scope,
          user_id: scope === 'team' && selectedUserId ? selectedUserId : undefined,
        });
        const data = res.data?.data || null;
        setAnalytics(data);
        if (data?.reports) {
          const rDrafts: Record<string, { rating: number; comment: string }> = {};
          data.reports.forEach((r) => {
            rDrafts[r.id] = {
              rating: r.manager_rating || 4,
              comment: r.manager_comment || '',
            };
          });
          setReviewDrafts(rDrafts);
        }
      } catch (err: any) {
        toast({
          title: 'Failed to load analytics',
          description: err?.response?.data?.message || 'Please try again.',
          variant: 'destructive',
        });
      } finally {
        setLoadingAnalytics(false);
      }
    },
    [startDate, endDate, selectedUserId, toast]
  );

  useEffect(() => {
    loadDay();
  }, [loadDay]);

  useEffect(() => {
    if (activeTab === 'analysis') {
      loadAnalytics('me');
    } else if (activeTab === 'team' && isSuperAdmin) {
      loadAnalytics('team');
    }
  }, [activeTab, isSuperAdmin, loadAnalytics]);

  const handleAddTask = async (targetDate: string) => {
    if (!newTitle.trim()) {
      toast({ title: 'Enter a task title', variant: 'destructive' });
      return;
    }
    setCreatingTask(true);
    try {
      await plannerService.createTask({
        plan_date: targetDate,
        title: newTitle.trim(),
        description: newDescription.trim() || undefined,
        category: newCategory,
        priority: newPriority,
        planned_hours: parseFloat(newHours) || 1.0,
        assignee_id: isManager && assigneeId ? assigneeId : undefined,
      });
      if (saveAsRecurring && !assigneeId) {
        await plannerService.createRecurring({
          title: newTitle.trim(),
          description: newDescription.trim() || undefined,
          category: newCategory,
          priority: newPriority,
          planned_hours: parseFloat(newHours) || 1.0,
        });
      }
      setNewTitle('');
      setNewDescription('');
      setNewHours('1');
      setSaveAsRecurring(false);
      toast({ title: assigneeId ? 'Task assigned to team member' : 'Task added to plan' });
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Could not add task',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    } finally {
      setCreatingTask(false);
    }
  };

  const handleUpdateTask = async (
    task: DailyPlanTask,
    updates: Partial<{
      status: PlanTaskStatus;
      actual_outcome: string;
      miss_tag: string;
      miss_reason: string;
      actual_hours: number;
    }>
  ) => {
    const draft = taskDrafts[task.id];
    const effectiveTag = updates.miss_tag ?? draft?.miss_tag ?? task.miss_tag;
    const effectiveReason = updates.miss_reason ?? draft?.miss_reason ?? task.miss_reason;

    if (
      (updates.status === 'NOT_DONE' || updates.status === 'PARTIAL') &&
      !effectiveTag &&
      !effectiveReason?.trim()
    ) {
      setMissPromptTaskId(task.id);
      toast({
        title: 'Miss reason required',
        description: 'Select a miss tag or enter why this task was not fully completed.',
        variant: 'destructive',
      });
      return;
    }

    try {
      await plannerService.updateTask(task.id, {
        ...updates,
        miss_tag: effectiveTag || undefined,
        miss_reason: effectiveReason || undefined,
      });
      if (missPromptTaskId === task.id) setMissPromptTaskId(null);
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Failed to update task',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    }
  };

  const handleApplyRecurring = async (targetDate: string) => {
    try {
      const res = await plannerService.applyRecurring(targetDate);
      const added = res.data?.data?.added_count ?? 0;
      toast({ title: added > 0 ? `Loaded ${added} recurring tasks` : 'All recurring tasks already in plan' });
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Failed to load recurring checklist',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    }
  };

  const handleDeleteRecurring = async (id: string) => {
    try {
      await plannerService.deleteRecurring(id);
      toast({ title: 'Recurring item removed' });
      await loadDay();
    } catch {
      toast({ title: 'Could not remove recurring item', variant: 'destructive' });
    }
  };

  const handleCarryForward = async (task: DailyPlanTask) => {
    const draft = taskDrafts[task.id];
    try {
      await plannerService.carryForward(task.id, {
        target_date: dayData?.tomorrow_date,
        miss_tag: draft?.miss_tag || task.miss_tag || undefined,
        miss_reason: draft?.miss_reason || task.miss_reason || undefined,
      });
      toast({ title: `Carried forward to ${dayData?.tomorrow_date}` });
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Could not carry forward task',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    try {
      await plannerService.deleteTask(taskId);
      toast({ title: 'Task removed' });
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Could not delete task',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    }
  };

  const handleSaveReport = async (status: 'DRAFT' | 'SUBMITTED') => {
    if (status === 'SUBMITTED' && !reportSummary.trim()) {
      toast({
        title: 'Please write what you actually did today before submitting',
        variant: 'destructive',
      });
      return;
    }
    setSavingReport(true);
    try {
      await plannerService.saveReport({
        report_date: selectedDate,
        summary: reportSummary,
        unplanned_work: reportUnplanned,
        blockers: reportBlockers,
        tomorrow_focus: reportTomorrowFocus,
        status,
      });
      toast({
        title: status === 'SUBMITTED' ? 'Daily Report Submitted' : 'Draft Saved',
      });
      await loadDay();
    } catch (err: any) {
      toast({
        title: 'Failed to save report',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    } finally {
      setSavingReport(false);
    }
  };

  const handleSaveReview = async (reportId: string) => {
    const draft = reviewDrafts[reportId];
    if (!draft) return;
    try {
      await plannerService.reviewReport(reportId, {
        manager_rating: draft.rating,
        manager_comment: draft.comment,
      });
      toast({ title: 'Manager review saved' });
      await loadAnalytics('team');
    } catch (err: any) {
      toast({
        title: 'Failed to save review',
        description: err?.response?.data?.message || 'Please try again.',
        variant: 'destructive',
      });
    }
  };

  const handleExportTeamCsv = () => {
    if (!analytics?.user_breakdown?.length) return;
    const headers = [
      'User Name',
      'Role',
      'Owner Score',
      'Discipline %',
      'Execution %',
      'Avg Rating',
      'ERP Actions',
      'Planned',
      'Completed',
      'Partial',
      'Not Done',
      'Carried Forward',
      'Reports Submitted',
    ];
    const rows = analytics.user_breakdown.map((u) => [
      `"${(u.user_name || '').replace(/"/g, '""')}"`,
      u.user_role || '',
      u.owner_score,
      `${u.discipline_rate}%`,
      `${u.completion_rate}%`,
      u.avg_rating || '-',
      u.erp_actions,
      u.total_planned,
      u.completed,
      u.partial,
      u.not_done,
      u.carried_forward,
      u.reports_submitted,
    ]);
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `owner_evaluation_scorecard_${startDate}_to_${endDate}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const unfinishedToday = useMemo(
    () =>
      (dayData?.tasks || []).filter((t) =>
        ['PLANNED', 'IN_PROGRESS', 'NOT_DONE'].includes(t.status)
      ),
    [dayData]
  );

  const handleCarryAllUnfinished = async () => {
    if (!unfinishedToday.length) return;
    try {
      await Promise.all(
        unfinishedToday.map((t) =>
          plannerService.carryForward(t.id, { target_date: dayData?.tomorrow_date })
        )
      );
      toast({ title: `Moved ${unfinishedToday.length} unfinished tasks to tomorrow` });
      await loadDay();
    } catch {
      toast({ title: 'Some tasks could not be carried forward', variant: 'destructive' });
    }
  };

  const stats = dayData?.stats;
  const erp = dayData?.erp_snapshot;

  return (
    <div className="space-y-5 p-4 md:p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <ListChecks className="w-6 h-6 text-primary" />
            Daily Planner &amp; Work Report
          </h1>
          <p className="text-sm text-muted-foreground">
            Plan your day &amp; next day, track execution with mandatory reasons, auto-sync ERP activity, and submit daily reports.
          </p>
        </div>

        {(activeTab === 'today' || activeTab === 'tomorrow') && (
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-muted-foreground">Work Date:</span>
            <Input
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-40 h-9"
            />
          </div>
        )}
      </div>

      {/* Accountability Reminder Banner */}
      {(dayData?.reminders?.yesterday_report_missing || dayData?.reminders?.tomorrow_plan_empty) && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-amber-600 shrink-0" />
            <span>
              {dayData.reminders.yesterday_report_missing && (
                <strong>
                  Yesterday ({dayData.reminders.yesterday_date})&apos;s Daily Report is not submitted.{' '}
                </strong>
              )}
              {dayData.reminders.tomorrow_plan_empty && (
                <span>You haven&apos;t planned tomorrow ({dayData.tomorrow_date}) yet.</span>
              )}
            </span>
          </div>
          <div className="flex gap-2 shrink-0">
            {dayData.reminders.yesterday_report_missing && (
              <Button
                size="sm"
                variant="outline"
                className="h-7 text-xs bg-white"
                onClick={() => {
                  setSelectedDate(dayData.reminders.yesterday_date);
                  setActiveTab('today');
                }}
              >
                Complete Yesterday
              </Button>
            )}
            {dayData.reminders.tomorrow_plan_empty && (
              <Button
                size="sm"
                variant="outline"
                className="h-7 text-xs bg-white"
                onClick={() => setActiveTab('tomorrow')}
              >
                Plan Tomorrow
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b pb-3">
        <Button
          variant={activeTab === 'today' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setActiveTab('today')}
        >
          <CheckCircle2 className="w-4 h-4 mr-1.5" />
          Today&apos;s Plan &amp; Report
        </Button>
        <Button
          variant={activeTab === 'tomorrow' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setActiveTab('tomorrow')}
        >
          <CalendarCheck className="w-4 h-4 mr-1.5" />
          Plan Tomorrow ({dayData?.tomorrow_date || 'Next Day'})
        </Button>
        <Button
          variant={activeTab === 'analysis' ? 'default' : 'outline'}
          size="sm"
          onClick={() => setActiveTab('analysis')}
        >
          <TrendingUp className="w-4 h-4 mr-1.5" />
          My Plan vs Actual
        </Button>
        {isSuperAdmin && (
          <Button
            variant={activeTab === 'team' ? 'default' : 'outline'}
            size="sm"
            onClick={() => setActiveTab('team')}
          >
            <Award className="w-4 h-4 mr-1.5" />
            Owner Scorecard &amp; Team Reports
          </Button>
        )}
      </div>

      {/* TAB 1: TODAY'S PLAN & END-OF-DAY REPORT */}
      {activeTab === 'today' && (
        <div className="space-y-5">
          {/* Summary KPI Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-muted-foreground font-medium">Planned Tasks</div>
                <div className="text-2xl font-bold mt-0.5">{stats?.total_planned ?? 0}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-emerald-600 font-medium">Completed</div>
                <div className="text-2xl font-bold text-emerald-700 mt-0.5">{stats?.completed ?? 0}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-amber-600 font-medium">Partial</div>
                <div className="text-2xl font-bold text-amber-700 mt-0.5">{stats?.partial ?? 0}</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-rose-600 font-medium">Not Done / Carried</div>
                <div className="text-2xl font-bold text-rose-700 mt-0.5">
                  {(stats?.not_done ?? 0) + (stats?.carried_forward ?? 0)}
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-muted-foreground font-medium">Completion Rate</div>
                <div className="text-2xl font-bold mt-0.5">{stats?.completion_rate ?? 0}%</div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-3.5">
                <div className="text-xs text-muted-foreground font-medium">ERP Actions Today</div>
                <div className="text-2xl font-bold text-primary mt-0.5">{erp?.total_actions ?? 0}</div>
              </CardContent>
            </Card>
          </div>

          {/* Auto-Pulled Real ERP Activity Strip */}
          {erp && (
            <Card className="bg-slate-50/70 border-slate-200">
              <CardContent className="p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="font-semibold text-slate-700">
                  Auto-Pulled ERP Activity ({selectedDate}):
                </span>
                <div className="flex flex-wrap gap-3 text-slate-600">
                  <span>Orders: <strong>{erp.orders_count}</strong> (₹{erp.orders_value.toLocaleString('en-IN')})</span>
                  <span>Visits: <strong>{erp.visits_count}</strong></span>
                  <span>Route Stops: <strong>{erp.route_stops_visited ?? 0}/{erp.route_stops_planned ?? 0}</strong></span>
                  <span>Travel: <strong>{erp.travel_km} km</strong></span>
                  <span>Receipts: <strong>{erp.collections_count}</strong> (₹{erp.collections_amount.toLocaleString('en-IN')})</span>
                  <span>Expenses: <strong>{erp.expenses_count}</strong></span>
                  <span>Production: <strong>{erp.production_batches}</strong></span>
                  <span>RTGS: <strong>{erp.rtgs_count}</strong></span>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Add Task for Selected Date */}
          <Card>
            <CardHeader className="pb-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <CardTitle className="text-base">Add Task to {selectedDate}</CardTitle>
              {(dayData?.recurring_tasks?.length || 0) > 0 && (
                <Button size="sm" variant="outline" onClick={() => handleApplyRecurring(selectedDate)}>
                  <Repeat className="w-3.5 h-3.5 mr-1.5" />
                  Load Recurring Checklist ({dayData?.recurring_tasks?.length})
                </Button>
              )}
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
                <Input
                  className="md:col-span-4"
                  placeholder="What do you plan to do?"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') handleAddTask(selectedDate);
                  }}
                />
                <select
                  className="md:col-span-2 h-10 rounded-md border border-input bg-background px-3 text-sm"
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
                <select
                  className="md:col-span-2 h-10 rounded-md border border-input bg-background px-3 text-sm"
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value as PlanTaskPriority)}
                >
                  {PRIORITIES.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
                <Input
                  className="md:col-span-1"
                  type="number"
                  step="0.5"
                  min="0"
                  placeholder="Hrs"
                  value={newHours}
                  onChange={(e) => setNewHours(e.target.value)}
                />
                {isManager && (dayData?.team_users?.length || 0) > 0 ? (
                  <select
                    className="md:col-span-2 h-10 rounded-md border border-input bg-background px-2 text-xs"
                    value={assigneeId}
                    onChange={(e) => setAssigneeId(e.target.value)}
                  >
                    <option value="">Assign: Myself</option>
                    {dayData?.team_users.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.name} ({u.role})
                      </option>
                    ))}
                  </select>
                ) : (
                  <div className="hidden md:block md:col-span-1" />
                )}
                <Button
                  className={isManager ? 'md:col-span-1' : 'md:col-span-2'}
                  disabled={creatingTask}
                  onClick={() => handleAddTask(selectedDate)}
                >
                  <Plus className="w-4 h-4 mr-1" /> Add
                </Button>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center gap-3">
                <Input
                  placeholder="Optional notes / target details..."
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                />
                {!assigneeId && (
                  <label className="flex items-center gap-1.5 text-xs text-muted-foreground shrink-0 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={saveAsRecurring}
                      onChange={(e) => setSaveAsRecurring(e.target.checked)}
                    />
                    Save to daily recurring checklist
                  </label>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Sales Officer Route Plan Stops (auto-synced from Daily Travel & Beat Plan) */}
          {(dayData?.route_stops?.length || 0) > 0 && (
            <Card className="border-blue-200 bg-blue-50/30">
              <CardHeader className="pb-2">
                <CardTitle className="text-base text-blue-900">
                  Sales Officer Daily Route Plan ({dayData?.route_stops?.length} Stops)
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {dayData?.route_stops?.map((s) => (
                  <div
                    key={s.id}
                    className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 border rounded-md bg-white px-3 py-2 text-xs"
                  >
                    <div>
                      <span className="font-semibold">#{s.stop_order} {s.dealer_name}</span>
                      {s.dealer_location && <span className="text-muted-foreground"> • {s.dealer_location}</span>}
                      <span className="ml-2 text-slate-600">({s.visit_purpose})</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span>Target: {s.target_order_bags} bags / ₹{s.target_collection_value.toLocaleString('en-IN')}</span>
                      <span>Actual: {s.actual_order_bags} bags / ₹{s.actual_collection_value.toLocaleString('en-IN')}</span>
                      <Badge variant="outline" className={s.visited ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}>
                        {s.actual_status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Task List */}
          <Card>
            <CardHeader className="pb-2 flex flex-row items-center justify-between">
              <CardTitle className="text-base">Planned Tasks ({dayData?.tasks?.length || 0})</CardTitle>
              {loadingDay && <span className="text-xs text-muted-foreground">Refreshing...</span>}
            </CardHeader>
            <CardContent className="space-y-3">
              {(!dayData?.tasks || dayData.tasks.length === 0) && (
                <div className="text-sm text-muted-foreground py-6 text-center">
                  No tasks planned for {selectedDate} yet. Add your first task above or load your recurring checklist.
                </div>
              )}

              {dayData?.tasks?.map((task) => {
                const draft = taskDrafts[task.id] || {
                  outcome: task.actual_outcome || '',
                  miss_tag: task.miss_tag || '',
                  miss_reason: task.miss_reason || '',
                  actual_hours: String(task.actual_hours ?? 0),
                };
                const st = STATUS_BADGE[task.status] || STATUS_BADGE.PLANNED;
                const showMiss =
                  missPromptTaskId === task.id ||
                  task.status === 'NOT_DONE' ||
                  task.status === 'PARTIAL' ||
                  task.status === 'CARRIED_FORWARD';

                return (
                  <div key={task.id} className="border rounded-lg p-3.5 space-y-2.5 bg-card">
                    <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-2">
                      <div className="space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-sm">{task.title}</span>
                          <Badge variant="outline" className={st.className}>{st.label}</Badge>
                          <Badge variant="outline" className={PRIORITY_BADGE[task.priority]}>{task.priority}</Badge>
                          <Badge variant="secondary" className="text-[11px]">{task.category}</Badge>
                          {task.assigned_by_name && (
                            <Badge variant="outline" className="bg-indigo-50 text-indigo-700 border-indigo-200 text-[10px]">
                              Assigned by {task.assigned_by_name}
                            </Badge>
                          )}
                          <span className="text-xs text-muted-foreground flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {task.planned_hours}h est
                          </span>
                        </div>
                        {task.description && (
                          <p className="text-xs text-muted-foreground">{task.description}</p>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                        <Button
                          size="sm"
                          variant={task.status === 'COMPLETED' ? 'default' : 'outline'}
                          className="h-7 text-xs"
                          onClick={() =>
                            handleUpdateTask(task, {
                              status: 'COMPLETED',
                              actual_outcome: draft.outcome,
                              actual_hours: parseFloat(draft.actual_hours) || task.planned_hours,
                            })
                          }
                        >
                          <CheckCircle2 className="w-3.5 h-3.5 mr-1" /> Done
                        </Button>
                        <Button
                          size="sm"
                          variant={task.status === 'PARTIAL' ? 'default' : 'outline'}
                          className="h-7 text-xs"
                          onClick={() =>
                            handleUpdateTask(task, {
                              status: 'PARTIAL',
                              actual_outcome: draft.outcome,
                              miss_tag: draft.miss_tag,
                              miss_reason: draft.miss_reason,
                              actual_hours: parseFloat(draft.actual_hours) || 0,
                            })
                          }
                        >
                          Partial
                        </Button>
                        <Button
                          size="sm"
                          variant={task.status === 'NOT_DONE' ? 'destructive' : 'outline'}
                          className="h-7 text-xs"
                          onClick={() =>
                            handleUpdateTask(task, {
                              status: 'NOT_DONE',
                              miss_tag: draft.miss_tag,
                              miss_reason: draft.miss_reason,
                            })
                          }
                        >
                          <XCircle className="w-3.5 h-3.5 mr-1" /> Not Done
                        </Button>
                        {task.status !== 'COMPLETED' && task.status !== 'CARRIED_FORWARD' && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="h-7 text-xs"
                            title="Carry forward to tomorrow"
                            onClick={() => handleCarryForward(task)}
                          >
                            <FastForward className="w-3.5 h-3.5 mr-1" /> Tomorrow
                          </Button>
                        )}
                        <Button
                          size="sm"
                          variant="ghost"
                          className="h-7 text-xs text-rose-600"
                          onClick={() => handleDeleteTask(task.id)}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      </div>
                    </div>

                    {/* Execution Notes & Mandatory Miss Reason */}
                    <div className="grid grid-cols-1 md:grid-cols-12 gap-2 pt-1">
                      <Input
                        className={showMiss ? 'md:col-span-4 h-8 text-xs' : 'md:col-span-9 h-8 text-xs'}
                        placeholder="What did you actually do on this task?"
                        value={draft.outcome}
                        onChange={(e) =>
                          setTaskDrafts((prev) => ({
                            ...prev,
                            [task.id]: { ...draft, outcome: e.target.value },
                          }))
                        }
                      />
                      {showMiss && (
                        <>
                          <select
                            className="md:col-span-2 h-8 rounded-md border border-rose-200 bg-background px-2 text-xs"
                            value={draft.miss_tag}
                            onChange={(e) =>
                              setTaskDrafts((prev) => ({
                                ...prev,
                                [task.id]: { ...draft, miss_tag: e.target.value },
                              }))
                            }
                          >
                            <option value="">Miss Tag *</option>
                            {(dayData?.miss_tags || []).map((mt) => (
                              <option key={mt.key} value={mt.key}>{mt.label}</option>
                            ))}
                          </select>
                          <Input
                            className="md:col-span-3 h-8 text-xs border-rose-200"
                            placeholder="Explain why missed / partial *"
                            value={draft.miss_reason}
                            onChange={(e) =>
                              setTaskDrafts((prev) => ({
                                ...prev,
                                [task.id]: { ...draft, miss_reason: e.target.value },
                              }))
                            }
                          />
                        </>
                      )}
                      <Input
                        className="md:col-span-1 h-8 text-xs"
                        type="number"
                        step="0.5"
                        min="0"
                        placeholder="Act hrs"
                        value={draft.actual_hours}
                        onChange={(e) =>
                          setTaskDrafts((prev) => ({
                            ...prev,
                            [task.id]: { ...draft, actual_hours: e.target.value },
                          }))
                        }
                      />
                      <Button
                        size="sm"
                        variant="secondary"
                        className="md:col-span-2 h-8 text-xs"
                        onClick={() =>
                          handleUpdateTask(task, {
                            actual_outcome: draft.outcome,
                            miss_tag: draft.miss_tag,
                            miss_reason: draft.miss_reason,
                            actual_hours: parseFloat(draft.actual_hours) || 0,
                          })
                        }
                      >
                        Save Notes
                      </Button>
                    </div>
                  </div>
                );
              })}
            </CardContent>
          </Card>

          {/* End-of-Day Work Report */}
          <Card className="border-primary/20">
            <CardHeader className="pb-2 flex flex-row items-center justify-between">
              <CardTitle className="text-base flex items-center gap-2">
                <FileText className="w-4 h-4 text-primary" />
                End-of-Day Work Report ({selectedDate})
              </CardTitle>
              {dayData?.report && (
                <Badge
                  variant="outline"
                  className={
                    dayData.report.status === 'SUBMITTED'
                      ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                      : 'bg-amber-100 text-amber-800 border-amber-200'
                  }
                >
                  {dayData.report.status}
                </Badge>
              )}
            </CardHeader>
            <CardContent className="space-y-3">
              {dayData?.report?.reviewed_by_name && (
                <div className="rounded-md bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-900">
                  <strong>Manager Review ({dayData.report.reviewed_by_name}):</strong>{' '}
                  {dayData.report.manager_rating ? `${dayData.report.manager_rating}/5 ★` : ''}{' '}
                  {dayData.report.manager_comment && `— "${dayData.report.manager_comment}"`}
                </div>
              )}

              <div>
                <label className="text-xs font-semibold block mb-1">
                  What I actually did the whole day *
                </label>
                <textarea
                  rows={3}
                  className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                  placeholder="Summarize your completed work, key calls, meetings, dispatches, or outcomes today..."
                  value={reportSummary}
                  onChange={(e) => setReportSummary(e.target.value)}
                />
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="text-xs font-semibold block mb-1">Unplanned Work Handled</label>
                  <textarea
                    rows={2}
                    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    placeholder="Urgent tasks done outside today's plan..."
                    value={reportUnplanned}
                    onChange={(e) => setReportUnplanned(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold block mb-1">
                    Blockers / Why Tasks Were Missed
                  </label>
                  <textarea
                    rows={2}
                    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    placeholder="Dependencies, delays, or reasons..."
                    value={reportBlockers}
                    onChange={(e) => setReportBlockers(e.target.value)}
                  />
                </div>
                <div>
                  <label className="text-xs font-semibold block mb-1">Top Focus for Tomorrow</label>
                  <textarea
                    rows={2}
                    className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    placeholder="Key priority for next day..."
                    value={reportTomorrowFocus}
                    onChange={(e) => setReportTomorrowFocus(e.target.value)}
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 pt-1">
                <Button variant="outline" disabled={savingReport} onClick={() => handleSaveReport('DRAFT')}>
                  Save Draft
                </Button>
                <Button disabled={savingReport} onClick={() => handleSaveReport('SUBMITTED')}>
                  <Send className="w-4 h-4 mr-1.5" />
                  Submit Daily Report
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 2: PLAN TOMORROW (NEXT-DAY TO-DO + RECURRING CHECKLIST) */}
      {activeTab === 'tomorrow' && (
        <div className="space-y-5">
          <Card>
            <CardHeader className="pb-2 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <CardTitle className="text-base">Plan Next Day: {dayData?.tomorrow_date}</CardTitle>
              <div className="flex flex-wrap gap-2">
                {(dayData?.recurring_tasks?.length || 0) > 0 && dayData?.tomorrow_date && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleApplyRecurring(dayData.tomorrow_date)}
                  >
                    <Repeat className="w-4 h-4 mr-1.5" />
                    Load Recurring Checklist
                  </Button>
                )}
                {unfinishedToday.length > 0 && (
                  <Button size="sm" variant="outline" onClick={handleCarryAllUnfinished}>
                    <FastForward className="w-4 h-4 mr-1.5" />
                    Carry Forward {unfinishedToday.length} Unfinished from {selectedDate}
                  </Button>
                )}
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
                <Input
                  className="md:col-span-4"
                  placeholder="Add task for tomorrow..."
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && dayData?.tomorrow_date) {
                      handleAddTask(dayData.tomorrow_date);
                    }
                  }}
                />
                <select
                  className="md:col-span-2 h-10 rounded-md border border-input bg-background px-3 text-sm"
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value)}
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
                <select
                  className="md:col-span-2 h-10 rounded-md border border-input bg-background px-3 text-sm"
                  value={newPriority}
                  onChange={(e) => setNewPriority(e.target.value as PlanTaskPriority)}
                >
                  {PRIORITIES.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
                <Input
                  className="md:col-span-1"
                  type="number"
                  step="0.5"
                  min="0"
                  placeholder="Hrs"
                  value={newHours}
                  onChange={(e) => setNewHours(e.target.value)}
                />
                {isManager && (dayData?.team_users?.length || 0) > 0 ? (
                  <select
                    className="md:col-span-2 h-10 rounded-md border border-input bg-background px-2 text-xs"
                    value={assigneeId}
                    onChange={(e) => setAssigneeId(e.target.value)}
                  >
                    <option value="">Assign: Myself</option>
                    {dayData?.team_users.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.name} ({u.role})
                      </option>
                    ))}
                  </select>
                ) : (
                  <div className="hidden md:block md:col-span-1" />
                )}
                <Button
                  className={isManager ? 'md:col-span-1' : 'md:col-span-2'}
                  disabled={creatingTask || !dayData?.tomorrow_date}
                  onClick={() => dayData?.tomorrow_date && handleAddTask(dayData.tomorrow_date)}
                >
                  <Plus className="w-4 h-4 mr-1" /> Plan
                </Button>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center gap-3">
                <Input
                  placeholder="Optional notes for tomorrow's task..."
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                />
                <label className="flex items-center gap-1.5 text-xs text-muted-foreground shrink-0 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={saveAsRecurring}
                    onChange={(e) => setSaveAsRecurring(e.target.checked)}
                  />
                  Save to daily recurring checklist
                </label>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">
                Tomorrow&apos;s To-Do List ({dayData?.tomorrow_tasks?.length || 0})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {(!dayData?.tomorrow_tasks || dayData.tomorrow_tasks.length === 0) && (
                <div className="text-sm text-muted-foreground py-6 text-center">
                  No tasks planned for {dayData?.tomorrow_date} yet.
                </div>
              )}
              {dayData?.tomorrow_tasks?.map((t) => (
                <div key={t.id} className="flex items-center justify-between border rounded-lg p-3 bg-card">
                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium text-sm">{t.title}</span>
                      <Badge variant="outline" className={PRIORITY_BADGE[t.priority]}>{t.priority}</Badge>
                      <Badge variant="secondary" className="text-[11px]">{t.category}</Badge>
                      <span className="text-xs text-muted-foreground">{t.planned_hours}h</span>
                      {t.assigned_by_name && (
                        <Badge variant="outline" className="bg-indigo-50 text-indigo-700 text-[10px]">
                          Assigned by {t.assigned_by_name}
                        </Badge>
                      )}
                      {t.carried_from_id && (
                        <Badge variant="outline" className="bg-purple-50 text-purple-700 text-[10px]">
                          Carried Forward
                        </Badge>
                      )}
                    </div>
                    {t.description && <p className="text-xs text-muted-foreground">{t.description}</p>}
                  </div>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="text-rose-600"
                    onClick={() => handleDeleteTask(t.id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>

          {/* Tomorrow's Sales Officer Route Stops */}
          {(dayData?.tomorrow_route_stops?.length || 0) > 0 && (
            <Card className="border-blue-200 bg-blue-50/30">
              <CardHeader className="pb-2">
                <CardTitle className="text-base text-blue-900">
                  Tomorrow&apos;s Sales Officer Route Plan ({dayData?.tomorrow_route_stops?.length} Stops)
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {dayData?.tomorrow_route_stops?.map((s) => (
                  <div key={s.id} className="flex items-center justify-between border rounded-md bg-white px-3 py-2 text-xs">
                    <span>
                      <strong>#{s.stop_order} {s.dealer_name}</strong>
                      {s.dealer_location && ` • ${s.dealer_location}`} ({s.visit_purpose})
                    </span>
                    <span>Target: {s.target_order_bags} bags / ₹{s.target_collection_value.toLocaleString('en-IN')}</span>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Saved Recurring Checklist Templates */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base flex items-center gap-2">
                <Repeat className="w-4 h-4 text-primary" />
                My Recurring Daily Checklist ({dayData?.recurring_tasks?.length || 0})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {(!dayData?.recurring_tasks || dayData.recurring_tasks.length === 0) && (
                <div className="text-xs text-muted-foreground py-3">
                  Check &ldquo;Save to daily recurring checklist&rdquo; when adding routine tasks so you can load them in one click every day.
                </div>
              )}
              {dayData?.recurring_tasks?.map((rt) => (
                <div key={rt.id} className="flex items-center justify-between border rounded-md px-3 py-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{rt.title}</span>
                    <Badge variant="secondary" className="text-[10px]">{rt.category}</Badge>
                    <span className="text-xs text-muted-foreground">{rt.planned_hours}h</span>
                  </div>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 text-rose-600"
                    onClick={() => handleDeleteRecurring(rt.id)}
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {/* TAB 3 & 4: PERSONAL ANALYSIS OR OWNER SCORECARD & TEAM REPORTS */}
      {(activeTab === 'analysis' || activeTab === 'team') && (
        <div className="space-y-5">
          {/* Filters */}
          <Card>
            <CardContent className="p-4 flex flex-wrap items-end gap-3">
              <div>
                <label className="text-xs font-medium text-muted-foreground block mb-1">From</label>
                <Input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-40 h-9"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-muted-foreground block mb-1">To</label>
                <Input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-40 h-9"
                />
              </div>
              {activeTab === 'team' && analytics?.user_breakdown && (
                <div>
                  <label className="text-xs font-medium text-muted-foreground block mb-1">User</label>
                  <select
                    className="h-9 rounded-md border border-input bg-background px-3 text-sm min-w-[180px]"
                    value={selectedUserId}
                    onChange={(e) => setSelectedUserId(e.target.value)}
                  >
                    <option value="">All Users</option>
                    {analytics.user_breakdown.map((u) => (
                      <option key={u.user_id} value={u.user_id}>
                        {u.user_name} ({u.user_role})
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <Button
                size="sm"
                variant="outline"
                disabled={loadingAnalytics}
                onClick={() => loadAnalytics(activeTab === 'team' ? 'team' : 'me')}
              >
                {loadingAnalytics ? 'Loading...' : 'Refresh'}
              </Button>
              {activeTab === 'team' && (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={handleExportTeamCsv}
                  disabled={!analytics?.user_breakdown?.length}
                >
                  <Download className="w-4 h-4 mr-1.5" />
                  Export Scorecard CSV
                </Button>
              )}
            </CardContent>
          </Card>

          {analytics && (
            <>
              {/* Red-Flag Alerts for Owner */}
              {activeTab === 'team' && (analytics.red_flags?.length || 0) > 0 && (
                <Card className="border-rose-200 bg-rose-50/40">
                  <CardHeader className="pb-2">
                    <CardTitle className="text-base text-rose-800 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 text-rose-600" />
                      Owner Red-Flag Alerts ({analytics.red_flags.length})
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="flex flex-wrap gap-2">
                    {analytics.red_flags.map((rf) => (
                      <div
                        key={rf.user_id}
                        className="rounded-md border border-rose-200 bg-white px-3 py-1.5 text-xs flex items-center gap-2"
                      >
                        <span className="font-semibold">{rf.user_name}</span>
                        <span className="text-rose-700">{rf.flags.join(' • ')}</span>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}

              {/* Summary KPIs */}
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-muted-foreground">Total Planned</div>
                    <div className="text-2xl font-bold">{analytics.summary.total_planned}</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-emerald-600">Completed</div>
                    <div className="text-2xl font-bold text-emerald-700">{analytics.summary.completed}</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-amber-600">Partial</div>
                    <div className="text-2xl font-bold text-amber-700">{analytics.summary.partial}</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-rose-600">Not Done / Carried</div>
                    <div className="text-2xl font-bold text-rose-700">
                      {analytics.summary.not_done + analytics.summary.carried_forward}
                    </div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-muted-foreground">Completion Rate</div>
                    <div className="text-2xl font-bold">{analytics.summary.completion_rate}%</div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-3.5">
                    <div className="text-xs text-muted-foreground">Reports Submitted</div>
                    <div className="text-2xl font-bold">{analytics.summary.reports_submitted ?? 0}</div>
                  </CardContent>
                </Card>
              </div>

              {/* Owner Evaluation Scorecard Table */}
              {activeTab === 'team' && (
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-base flex items-center gap-2">
                      <Users className="w-4 h-4 text-primary" />
                      Owner Evaluation Scorecard (Plan vs Actual + Discipline + ERP Proof + Manager Rating)
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b text-left text-xs text-muted-foreground">
                          <th className="py-2 pr-3">User</th>
                          <th className="py-2 px-2">Role</th>
                          <th className="py-2 px-2 text-right">Owner Score</th>
                          <th className="py-2 px-2 text-right">Discipline %</th>
                          <th className="py-2 px-2 text-right">Execution %</th>
                          <th className="py-2 px-2 text-right">ERP Actions</th>
                          <th className="py-2 px-2 text-right">Avg Rating</th>
                          <th className="py-2 px-2 text-right">Done / Plan</th>
                          <th className="py-2 pl-2 text-right">Reports</th>
                        </tr>
                      </thead>
                      <tbody>
                        {analytics.user_breakdown.length === 0 && (
                          <tr>
                            <td colSpan={9} className="py-6 text-center text-muted-foreground">
                              No planner activity in this date range.
                            </td>
                          </tr>
                        )}
                        {analytics.user_breakdown.map((u) => (
                          <tr key={u.user_id} className="border-b last:border-0">
                            <td className="py-2.5 pr-3 font-medium">{u.user_name}</td>
                            <td className="py-2.5 px-2 text-xs text-muted-foreground">{u.user_role}</td>
                            <td className="py-2.5 px-2 text-right">
                              <Badge
                                variant="outline"
                                className={
                                  u.owner_score >= 75
                                    ? 'bg-emerald-100 text-emerald-800 border-emerald-200 font-bold'
                                    : u.owner_score >= 50
                                      ? 'bg-amber-100 text-amber-800 border-amber-200 font-bold'
                                      : 'bg-rose-100 text-rose-800 border-rose-200 font-bold'
                                }
                              >
                                {u.owner_score}/100
                              </Badge>
                            </td>
                            <td className="py-2.5 px-2 text-right">{u.discipline_rate}%</td>
                            <td className="py-2.5 px-2 text-right font-semibold">{u.completion_rate}%</td>
                            <td className="py-2.5 px-2 text-right">{u.erp_actions}</td>
                            <td className="py-2.5 px-2 text-right">
                              {u.avg_rating > 0 ? `${u.avg_rating} ★` : '—'}
                            </td>
                            <td className="py-2.5 px-2 text-right text-xs">
                              {u.completed}/{u.total_planned}
                            </td>
                            <td className="py-2.5 pl-2 text-right">{u.reports_submitted}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </CardContent>
                </Card>
              )}

              {/* Category Breakdown & Top Miss Reasons */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-base">Category Breakdown</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {analytics.category_breakdown.length === 0 && (
                      <div className="text-sm text-muted-foreground">No tasks in period.</div>
                    )}
                    {analytics.category_breakdown.map((c) => (
                      <div
                        key={c.category}
                        className="flex items-center justify-between text-sm border-b pb-1.5 last:border-0"
                      >
                        <span className="font-medium">{c.category}</span>
                        <span className="text-xs text-muted-foreground">
                          {c.completed} / {c.planned} done ({c.not_done} missed)
                        </span>
                      </div>
                    ))}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-base flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-600" />
                      Top Reasons Tasks Were Missed
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {analytics.miss_reasons.length === 0 && (
                      <div className="text-sm text-muted-foreground">No miss reasons logged.</div>
                    )}
                    {analytics.miss_reasons.map((m) => (
                      <div
                        key={m.reason}
                        className="flex items-center justify-between text-sm border-b pb-1.5 last:border-0"
                      >
                        <span>{m.reason}</span>
                        <Badge variant="outline">{m.count}</Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>

              {/* Sales Officer Route Plan Execution (auto-fetched from DailyTourPlanStop) */}
              {(analytics.route_stops_summary?.total_planned || 0) > 0 && (
                <Card>
                  <CardHeader className="pb-2 flex flex-row items-center justify-between">
                    <CardTitle className="text-base">
                      Sales Officer Route Plan Stops ({analytics.route_stops_summary?.visited}/{analytics.route_stops_summary?.total_planned} Visited)
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2">
                    {analytics.route_stops_summary?.stops.slice(0, 20).map((s) => (
                      <div key={s.id} className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1 border rounded-md px-3 py-2 text-xs">
                        <div>
                          <span className="font-semibold">{s.date}</span> •{' '}
                          <span className="font-medium">{s.user_name}</span> →{' '}
                          <span>{s.dealer_name}</span> ({s.visit_purpose})
                        </div>
                        <div className="flex items-center gap-2">
                          <span>Target {s.target_order_bags} / Actual {s.actual_order_bags} bags</span>
                          <Badge variant="outline">{s.actual_status}</Badge>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}

              {/* Submitted Daily Reports + ERP Proof + Manager Review */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Daily Work Reports &amp; Manager Reviews</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {analytics.reports.length === 0 && (
                    <div className="text-sm text-muted-foreground text-center py-4">
                      No daily work reports found for this range.
                    </div>
                  )}
                  {analytics.reports.map((r) => {
                    const rDraft = reviewDrafts[r.id] || {
                      rating: r.manager_rating || 4,
                      comment: r.manager_comment || '',
                    };
                    const snap = r.erp_snapshot;
                    return (
                      <div key={r.id} className="border rounded-lg p-3.5 space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-sm">{r.report_date}</span>
                            {activeTab === 'team' && <Badge variant="secondary">{r.user_name}</Badge>}
                            <Badge
                              variant="outline"
                              className={
                                r.status === 'SUBMITTED'
                                  ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                                  : 'bg-amber-100 text-amber-800 border-amber-200'
                              }
                            >
                              {r.status}
                            </Badge>
                          </div>
                          <span className="text-xs font-medium text-muted-foreground">
                            {r.completed_count}/{r.planned_count} tasks done ({r.completion_rate}%)
                          </span>
                        </div>

                        {snap && (
                          <div className="rounded bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-600 flex flex-wrap gap-3">
                            <span className="font-semibold">Auto-Pulled ERP:</span>
                            <span>Orders: {snap.orders_count}</span>
                            <span>Visits: {snap.visits_count}</span>
                            <span>KM: {snap.travel_km}</span>
                            <span>Receipts: {snap.collections_count}</span>
                            <span>Production: {snap.production_batches}</span>
                            <span>RTGS: {snap.rtgs_count}</span>
                          </div>
                        )}

                        {r.summary && (
                          <p className="text-sm">
                            <span className="font-medium">Actual Work:</span> {r.summary}
                          </p>
                        )}
                        {r.unplanned_work && (
                          <p className="text-xs text-muted-foreground">
                            <span className="font-medium">Unplanned:</span> {r.unplanned_work}
                          </p>
                        )}
                        {r.blockers && (
                          <p className="text-xs text-rose-700">
                            <span className="font-medium">Blockers:</span> {r.blockers}
                          </p>
                        )}
                        {r.tomorrow_focus && (
                          <p className="text-xs text-blue-700">
                            <span className="font-medium">Tomorrow&apos;s Focus:</span> {r.tomorrow_focus}
                          </p>
                        )}

                        {(() => {
                          const reportTasks =
                            (r.tasks && r.tasks.length > 0)
                              ? r.tasks
                              : (analytics.recent_tasks || []).filter(
                                (t) => t.user_id === r.user_id && t.plan_date === r.report_date
                              );
                          if (reportTasks.length === 0) return null;
                          return (
                            <details open className="rounded-md border bg-muted/20 px-3 py-2 text-xs">
                              <summary className="cursor-pointer font-semibold text-foreground select-none">
                                Planned vs Completed Tasks ({reportTasks.length})
                              </summary>
                              <ul className="mt-2 space-y-2">
                                {reportTasks.map((t) => (
                                  <li
                                    key={t.id}
                                    className="rounded bg-background px-2.5 py-2 border space-y-1"
                                  >
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                      <div className="font-semibold text-foreground">
                                        {t.title}
                                        {t.category ? (
                                          <span className="ml-1.5 text-[10px] font-normal text-muted-foreground">
                                            [{t.category}]
                                          </span>
                                        ) : null}
                                        {t.priority ? (
                                          <span className="ml-1.5 text-[10px] font-normal text-muted-foreground">
                                            · {t.priority}
                                          </span>
                                        ) : null}
                                        {t.planned_hours > 0 ? (
                                          <span className="ml-1.5 text-[10px] font-normal text-muted-foreground">
                                            · Est: {t.planned_hours}h
                                          </span>
                                        ) : null}
                                      </div>
                                      <Badge
                                        variant="outline"
                                        className={
                                          t.status === 'COMPLETED'
                                            ? 'bg-emerald-100 text-emerald-800 border-emerald-200 text-[10px]'
                                            : t.status === 'PARTIAL'
                                              ? 'bg-amber-100 text-amber-800 border-amber-200 text-[10px]'
                                              : t.status === 'NOT_DONE'
                                                ? 'bg-rose-100 text-rose-800 border-rose-200 text-[10px]'
                                                : t.status === 'IN_PROGRESS'
                                                  ? 'bg-blue-100 text-blue-800 border-blue-200 text-[10px]'
                                                  : 'text-[10px]'
                                        }
                                      >
                                        {t.status}
                                      </Badge>
                                    </div>
                                    {t.description && (
                                      <p className="text-[11px] text-muted-foreground">
                                        <span className="font-medium text-foreground/80">Plan Details:</span> {t.description}
                                      </p>
                                    )}
                                    {(t.actual_outcome || t.actual_hours > 0) && (
                                      <p className="text-[11px] text-emerald-700 dark:text-emerald-400">
                                        <span className="font-medium">Completed / Note:</span>{' '}
                                        {t.actual_outcome || 'Logged'}
                                        {t.actual_hours > 0 ? ` (${t.actual_hours}h)` : ''}
                                      </p>
                                    )}
                                    {(t.miss_reason || t.miss_tag) && (
                                      <p className="text-[11px] text-rose-700 dark:text-rose-400">
                                        <span className="font-medium">Reason:</span>{' '}
                                        {[t.miss_tag, t.miss_reason].filter(Boolean).join(' — ')}
                                      </p>
                                    )}
                                    {t.assigned_by_name && (
                                      <p className="text-[10px] text-muted-foreground">
                                        Assigned by: {t.assigned_by_name}
                                      </p>
                                    )}
                                  </li>
                                ))}
                              </ul>
                            </details>
                          );
                        })()}

                        {activeTab === 'team' && (
                          <div className="pt-2 border-t flex flex-wrap items-center gap-2">
                            <span className="text-xs font-medium flex items-center gap-1">
                              <Star className="w-3.5 h-3.5 text-amber-500" /> Rating:
                            </span>
                            <select
                              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
                              value={rDraft.rating}
                              onChange={(e) =>
                                setReviewDrafts((prev) => ({
                                  ...prev,
                                  [r.id]: { ...rDraft, rating: Number(e.target.value) },
                                }))
                              }
                            >
                              {[5, 4, 3, 2, 1].map((n) => (
                                <option key={n} value={n}>{n} ★</option>
                              ))}
                            </select>
                            <Input
                              className="flex-1 min-w-[200px] h-8 text-xs"
                              placeholder="Manager review comment..."
                              value={rDraft.comment}
                              onChange={(e) =>
                                setReviewDrafts((prev) => ({
                                  ...prev,
                                  [r.id]: { ...rDraft, comment: e.target.value },
                                }))
                              }
                            />
                            <Button
                              size="sm"
                              variant="secondary"
                              className="h-8 text-xs"
                              onClick={() => handleSaveReview(r.id)}
                            >
                              {r.reviewed_by_name ? 'Update Review' : 'Save Review'}
                            </Button>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </CardContent>
              </Card>
            </>
          )}
        </div>
      )}
    </div>
  );
}
