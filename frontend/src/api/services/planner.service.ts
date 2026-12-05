import { api } from '../client';

export type PlanTaskStatus =
  | 'PLANNED'
  | 'IN_PROGRESS'
  | 'COMPLETED'
  | 'PARTIAL'
  | 'NOT_DONE'
  | 'CARRIED_FORWARD';

export type PlanTaskPriority = 'HIGH' | 'MEDIUM' | 'LOW';

export interface ErpSnapshot {
  orders_count: number;
  orders_value: number;
  visits_count: number;
  travel_km: number;
  collections_count: number;
  collections_amount: number;
  expenses_count: number;
  expenses_amount: number;
  production_batches: number;
  rtgs_count: number;
  route_stops_planned?: number;
  route_stops_visited?: number;
  total_actions: number;
}

export interface RoutePlanStopItem {
  id: string;
  user_id: string;
  user_name: string;
  date: string;
  stop_order: number;
  is_unplanned: boolean;
  dealer_name: string;
  dealer_location: string;
  visit_purpose: string;
  target_order_bags: number;
  target_collection_value: number;
  visited: boolean;
  actual_order_bags: number;
  actual_collection_value: number;
  actual_status: string;
  shortfall_reason: string;
  actual_notes: string;
}

export interface DailyPlanTask {
  id: string;
  user_id: string;
  assigned_by_id?: string | null;
  assigned_by_name?: string | null;
  plan_date: string;
  title: string;
  description: string;
  category: string;
  priority: PlanTaskPriority;
  planned_hours: number;
  status: PlanTaskStatus;
  actual_outcome: string;
  miss_tag: string;
  miss_reason: string;
  actual_hours: number;
  carried_from_id: string;
  completed_at: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface DailyRecurringTask {
  id: string;
  title: string;
  description: string;
  category: string;
  priority: PlanTaskPriority;
  planned_hours: number;
  active: boolean;
}

export interface DailyWorkReport {
  id: string;
  user_id: string;
  user_name: string;
  user_role: string;
  report_date: string;
  summary: string;
  unplanned_work: string;
  blockers: string;
  tomorrow_focus: string;
  status: 'DRAFT' | 'SUBMITTED';
  submitted_at: string | null;
  planned_count: number;
  completed_count: number;
  partial_count: number;
  not_done_count: number;
  completion_rate: number;
  erp_snapshot?: ErpSnapshot;
  manager_rating?: number | null;
  manager_comment?: string;
  reviewed_by_name?: string | null;
  reviewed_at?: string | null;
  updated_at: string | null;
  tasks?: DailyPlanTask[];
}

export interface PlannerStats {
  total_planned: number;
  completed: number;
  partial: number;
  not_done: number;
  carried_forward: number;
  in_progress: number;
  planned: number;
  completion_rate: number;
  planned_hours: number;
  actual_hours: number;
  reports_submitted?: number;
  reports_total?: number;
}

export interface PlannerDayResponse {
  date: string;
  tomorrow_date: string;
  tasks: DailyPlanTask[];
  tomorrow_tasks: DailyPlanTask[];
  route_stops?: RoutePlanStopItem[];
  tomorrow_route_stops?: RoutePlanStopItem[];
  report: DailyWorkReport | null;
  stats: PlannerStats;
  erp_snapshot: ErpSnapshot;
  reminders: {
    yesterday_date: string;
    yesterday_report_missing: boolean;
    tomorrow_plan_empty: boolean;
  };
  recurring_tasks: DailyRecurringTask[];
  team_users: Array<{ id: string; name: string; role: string }>;
  miss_tags: Array<{ key: string; label: string }>;
}

export interface PlannerAnalyticsUserRow extends PlannerStats {
  user_id: string;
  user_name: string;
  user_role: string;
  reports_submitted: number;
  active_days: number;
  discipline_rate: number;
  avg_rating: number;
  erp_actions: number;
  owner_score: number;
}

export interface PlannerAnalyticsResponse {
  start_date: string;
  end_date: string;
  is_manager: boolean;
  summary: PlannerStats;
  user_breakdown: PlannerAnalyticsUserRow[];
  red_flags: Array<{
    user_id: string;
    user_name: string;
    user_role: string;
    flags: string[];
  }>;
  category_breakdown: Array<{
    category: string;
    planned: number;
    completed: number;
    not_done: number;
  }>;
  miss_reasons: Array<{ reason: string; count: number }>;
  reports: DailyWorkReport[];
  recent_tasks: DailyPlanTask[];
  route_stops_summary?: {
    total_planned: number;
    visited: number;
    completed: number;
    stops: RoutePlanStopItem[];
  };
}

export const plannerService = {
  getDay: (date?: string) =>
    api.get<{ success: boolean; data: PlannerDayResponse }>(
      `/planner/day${date ? `?date=${encodeURIComponent(date)}` : ''}`
    ),

  createTask: (payload: {
    plan_date: string;
    title: string;
    description?: string;
    category?: string;
    priority?: PlanTaskPriority;
    planned_hours?: number;
    assignee_id?: string;
  }) => api.post<{ success: boolean; data: DailyPlanTask }>('/planner/tasks', payload),

  updateTask: (
    taskId: string,
    payload: Partial<{
      title: string;
      description: string;
      category: string;
      priority: PlanTaskPriority;
      plan_date: string;
      planned_hours: number;
      actual_hours: number;
      actual_outcome: string;
      miss_tag: string;
      miss_reason: string;
      status: PlanTaskStatus;
    }>
  ) => api.patch<{ success: boolean; data: DailyPlanTask }>(`/planner/tasks/${taskId}`, payload),

  deleteTask: (taskId: string) =>
    api.delete<{ success: boolean; data: { deleted: boolean; id: string } }>(`/planner/tasks/${taskId}`),

  carryForward: (taskId: string, payload?: { target_date?: string; miss_tag?: string; miss_reason?: string }) =>
    api.post<{
      success: boolean;
      data: { original_task: DailyPlanTask; carried_task: DailyPlanTask };
    }>(`/planner/tasks/${taskId}/carry-forward`, payload || {}),

  getRecurring: () =>
    api.get<{ success: boolean; data: DailyRecurringTask[] }>('/planner/recurring'),

  createRecurring: (payload: {
    title: string;
    description?: string;
    category?: string;
    priority?: PlanTaskPriority;
    planned_hours?: number;
  }) => api.post<{ success: boolean; data: DailyRecurringTask }>('/planner/recurring', payload),

  deleteRecurring: (templateId: string) =>
    api.delete<{ success: boolean; data: { deleted: boolean; id: string } }>(`/planner/recurring/${templateId}`),

  applyRecurring: (plan_date: string) =>
    api.post<{ success: boolean; data: { added_count: number; tasks: DailyPlanTask[] } }>(
      '/planner/recurring/apply',
      { plan_date }
    ),

  saveReport: (payload: {
    report_date: string;
    summary?: string;
    unplanned_work?: string;
    blockers?: string;
    tomorrow_focus?: string;
    status: 'DRAFT' | 'SUBMITTED';
  }) => api.post<{ success: boolean; data: DailyWorkReport }>('/planner/report', payload),

  reviewReport: (reportId: string, payload: { manager_rating: number; manager_comment?: string }) =>
    api.post<{ success: boolean; data: DailyWorkReport }>(`/planner/reports/${reportId}/review`, payload),

  getAnalytics: (params?: {
    start_date?: string;
    end_date?: string;
    scope?: 'me' | 'team';
    user_id?: string;
  }) => {
    const q = new URLSearchParams();
    if (params?.start_date) q.append('start_date', params.start_date);
    if (params?.end_date) q.append('end_date', params.end_date);
    if (params?.scope) q.append('scope', params.scope);
    if (params?.user_id) q.append('user_id', params.user_id);
    const qs = q.toString();
    return api.get<{ success: boolean; data: PlannerAnalyticsResponse }>(
      `/planner/analytics${qs ? `?${qs}` : ''}`
    );
  },
};
