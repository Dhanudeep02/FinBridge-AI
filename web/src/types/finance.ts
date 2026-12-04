export interface PaymentRecord {
  id: string;
  transaction_id: string | null;
  user_id: string;
  organization_id: string | null;
  provider: string;
  provider_order_id: string;
  provider_payment_id: string | null;
  payment_method: string;
  amount_minor: number;
  currency: string;
  payment_status: string;
  is_sandbox: boolean;
  reference_note: string | null;
  verified_at: string | null;
  created_at: string;
}

export interface PaymentSummary {
  total_count: number;
  captured_amount_minor: number;
  pending_count: number;
  failed_count: number;
  by_method: Record<string, number>;
}

export interface TransactionRecord {
  id: string;
  user_id: string;
  organization_id: string | null;
  amount_minor: number;
  currency: string;
  transaction_type: string;
  category: string;
  description: string;
  source: string;
  status: string;
  occurred_at: string;
  created_at: string;
}

export interface IncomeRecord {
  id: string;
  transaction_id: string;
  user_id: string;
  organization_id: string | null;
  title: string;
  income_source: string;
  amount_minor: number;
  currency: string;
  notes: string | null;
  received_at: string;
  created_at: string;
}

export interface BudgetStatus {
  id: string;
  user_id: string;
  organization_id: string | null;
  category: string;
  monthly_limit_minor: number;
  alert_threshold_pct: number;
  currency: string;
  month: number;
  year: number;
  spent_minor: number;
  remaining_minor: number;
  utilization_pct: number;
  status: "ok" | "warning" | "exceeded";
  created_at: string;
}

export interface FinancialSummary {
  currency: string;
  month: number;
  year: number;
  total_income_minor: number;
  total_expense_minor: number;
  net_balance_minor: number;
  monthly_income_minor: number;
  monthly_expense_minor: number;
  monthly_net_minor: number;
  active_budgets_count: number;
  budgets_at_risk_count: number;
}

export interface MonthlyCashflowPoint {
  month_key: string;
  label: string;
  income_minor: number;
  expense_minor: number;
  net_minor: number;
}

export interface FinancialReport {
  summary: FinancialSummary;
  monthly_breakdown: MonthlyCashflowPoint[];
  expense_by_category: Record<string, number>;
  income_by_source: Record<string, number>;
}

export interface ExpenseCategoryItem {
  id: string | null;
  name: string;
  slug: string;
  color_hex: string;
  is_system: boolean;
  organization_id: string | null;
}

export interface ExpenseRecord {
  id: string;
  transaction_id: string;
  user_id: string;
  organization_id: string | null;
  category_id: string | null;
  category_name: string;
  merchant_name: string | null;
  description: string;
  amount_minor: number;
  currency: string;
  payment_method: string;
  classification_source?: string;
  confidence_score?: number | null;
  user_corrected?: boolean;
  incurred_at: string;
  created_at: string;
  updated_at: string;
}

export interface ExpenseAnalytics {
  total_minor: number;
  expense_count: number;
  by_category: { category_name: string; total_minor: number; count: number }[];
  monthly_series: { month_key: string; label: string; total_minor: number }[];
}

export interface ProductRecord {
  id: string;
  organization_id: string;
  name: string;
  sku: string;
  selling_price_minor: number;
  cost_price_minor: number;
  current_stock: number;
  reorder_level: number;
  is_active: boolean;
  is_low_stock: boolean;
  created_at: string;
}

export interface InvoiceRecord {
  id: string;
  organization_id: string;
  customer_name: string;
  customer_phone: string | null;
  invoice_number: string;
  subtotal_minor: number;
  tax_minor: number;
  total_minor: number;
  payment_status: string;
  issued_at: string;
  due_at: string | null;
  created_at: string;
}

export interface SaleRecord {
  id: string;
  organization_id: string;
  invoice_id: string | null;
  transaction_id: string | null;
  recorded_by_user_id: string;
  customer_name: string | null;
  total_minor: number;
  sale_date: string;
  created_at: string;
}

export interface ReminderRecord {
  id: string;
  user_id: string;
  organization_id: string | null;
  title: string;
  category_name: string;
  amount_minor: number;
  frequency: string;
  next_due_date: string;
  is_active: boolean;
  is_due_soon: boolean;
  created_at: string;
}

export interface BusinessDashboard {
  organization_id: string;
  organization_name: string;
  total_revenue_minor: number;
  sales_count: number;
  unpaid_invoices_count: number;
  unpaid_invoices_minor: number;
  low_stock_products: ProductRecord[];
  due_reminders_count: number;
  recent_sales: SaleRecord[];
}

export interface BusinessReport {
  organization_id: string;
  total_sales_revenue_minor: number;
  estimated_cogs_minor: number;
  gross_profit_minor: number;
  recorded_expenses_minor: number;
  net_operating_minor: number;
  sales_count: number;
  paid_invoices_count: number;
  unpaid_invoices_count: number;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  organization_id: string | null;
  title: string;
  message: string;
  notification_type: string;
  is_read: boolean;
  created_at: string;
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

