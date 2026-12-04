export interface PaymentRecord {
  id: string;
  provider_order_id: string;
  payment_method: string;
  amount_minor: number;
  currency: string;
  payment_status: string;
  is_sandbox: boolean;
  reference_note: string | null;
  created_at: string;
}

export interface TransactionRecord {
  id: string;
  amount_minor: number;
  currency: string;
  transaction_type: string;
  category: string;
  description: string;
  source: string;
  status: string;
  occurred_at: string;
}

export interface IncomeRecord {
  id: string;
  title: string;
  income_source: string;
  amount_minor: number;
  received_at: string;
}

export interface BudgetStatus {
  id: string;
  category: string;
  monthly_limit_minor: number;
  spent_minor: number;
  utilization_pct: number;
  status: "ok" | "warning" | "exceeded";
}

export interface FinancialSummary {
  total_income_minor: number;
  total_expense_minor: number;
  net_balance_minor: number;
  monthly_income_minor: number;
  monthly_expense_minor: number;
  monthly_net_minor: number;
  active_budgets_count: number;
  budgets_at_risk_count: number;
}

export interface ExpenseCategoryItem {
  id: string | null;
  name: string;
  slug: string;
  is_system: boolean;
}

export interface ExpenseRecord {
  id: string;
  category_name: string;
  merchant_name: string | null;
  description: string;
  amount_minor: number;
  payment_method: string;
  classification_source?: string;
  confidence_score?: number | null;
  user_corrected?: boolean;
  incurred_at: string;
}

export interface ExpenseAnalytics {
  total_minor: number;
  expense_count: number;
  by_category: { category_name: string; total_minor: number; count: number }[];
  monthly_series: { month_key: string; label: string; total_minor: number }[];
}

export interface ProductRecord {
  id: string;
  name: string;
  sku: string;
  selling_price_minor: number;
  current_stock: number;
  reorder_level: number;
  is_low_stock: boolean;
}

export interface InvoiceRecord {
  id: string;
  invoice_number: string;
  customer_name: string;
  total_minor: number;
  payment_status: string;
}

export interface ReminderRecord {
  id: string;
  title: string;
  amount_minor: number;
  frequency: string;
  next_due_date: string;
  is_due_soon: boolean;
}

export interface BusinessDashboard {
  organization_id: string;
  organization_name: string;
  total_revenue_minor: number;
  sales_count: number;
  unpaid_invoices_count: number;
  low_stock_products: ProductRecord[];
  due_reminders_count: number;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
}

export interface SimpleInclusionDashboard {
  language: string;
  money_in_minor: number;
  money_out_minor: number;
  money_left_minor: number;
  status_label: string;
  plain_summary: string;
  next_step_tip: string;
  lessons_completed: number;
  total_lessons: number;
}

export interface BudgetGuidance {
  monthly_income_minor: number;
  suggested_needs_minor: number;
  suggested_wants_minor: number;
  suggested_savings_minor: number;
  guidance_note: string;
  disclaimer: string;
}

export interface LiteracyLesson {
  slug: string;
  category: string;
  read_minutes: number;
  title: string;
  summary: string;
  key_points: string[];
  completed: boolean;
}

export interface GlossaryTerm {
  term: string;
  explanation: string;
}

