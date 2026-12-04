import { requestJson } from "./apiClient";
import type {
  BudgetGuidance,
  BudgetStatus,
  BusinessDashboard,
  BusinessReport,
  ExpenseAnalytics,
  ExpenseCategoryItem,
  ExpenseRecord,
  FinancialReport,
  FinancialSummary,
  GlossaryTerm,
  IncomeRecord,
  InvoiceRecord,
  LiteracyLesson,
  NotificationItem,
  PaymentRecord,
  PaymentSummary,
  ProductRecord,
  ReminderRecord,
  SaleRecord,
  SimpleInclusionDashboard,
  TransactionRecord,
} from "../types/finance";

export function formatMinorInr(minor: number): string {
  const value = minor / 100;
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function majorToMinor(input: string): number {
  const parsed = Number.parseFloat(input);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return 0;
  }
  return Math.round(parsed * 100);
}

function buildQuery(params: Record<string, string | number | boolean | null | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && val !== "") {
      qs.set(key, String(val));
    }
  }
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

export const financeService = {
  // Module 1: Payments
  createSandboxOrder(
    token: string,
    payload: {
      amount_minor: number;
      payment_method: string;
      provider?: string;
      organization_id?: string | null;
      reference_note?: string;
    }
  ): Promise<PaymentRecord> {
    return requestJson<PaymentRecord>("/payments/create-order", {
      method: "POST",
      token,
      body: payload,
    });
  },

  verifySandboxPayment(
    token: string,
    paymentId: string,
    outcome: "captured" | "authorized" | "failed"
  ): Promise<PaymentRecord> {
    return requestJson<PaymentRecord>(`/payments/${paymentId}/verify`, {
      method: "POST",
      token,
      body: { outcome },
    });
  },

  listPayments(
    token: string,
    params: {
      organization_id?: string | null;
      payment_status?: string;
      payment_method?: string;
      search?: string;
    }
  ): Promise<PaymentRecord[]> {
    return requestJson<PaymentRecord[]>(`/payments/history${buildQuery(params)}`, { token });
  },

  getPaymentSummary(token: string, organizationId?: string | null): Promise<PaymentSummary> {
    return requestJson<PaymentSummary>(
      `/payments/summary${buildQuery({ organization_id: organizationId })}`,
      { token }
    );
  },

  searchTransactions(
    token: string,
    params: {
      organization_id?: string | null;
      transaction_type?: string;
      search?: string;
    }
  ): Promise<TransactionRecord[]> {
    return requestJson<TransactionRecord[]>(
      `/payments/transactions${buildQuery(params)}`,
      { token }
    );
  },

  // Module 2: Financial Management
  addIncome(
    token: string,
    payload: {
      title: string;
      income_source: string;
      amount_minor: number;
      notes?: string;
      organization_id?: string | null;
    }
  ): Promise<IncomeRecord> {
    return requestJson<IncomeRecord>("/finance/income", {
      method: "POST",
      token,
      body: payload,
    });
  },

  listIncome(token: string, organizationId?: string | null): Promise<IncomeRecord[]> {
    return requestJson<IncomeRecord[]>(
      `/finance/income${buildQuery({ organization_id: organizationId })}`,
      { token }
    );
  },

  deleteIncome(token: string, incomeId: string): Promise<void> {
    return requestJson<void>(`/finance/income/${incomeId}`, { method: "DELETE", token });
  },

  setBudget(
    token: string,
    payload: {
      category: string;
      monthly_limit_minor: number;
      alert_threshold_pct: number;
      month: number;
      year: number;
      organization_id?: string | null;
    }
  ): Promise<BudgetStatus> {
    return requestJson<BudgetStatus>("/finance/budgets", {
      method: "POST",
      token,
      body: payload,
    });
  },

  listBudgets(
    token: string,
    params: { organization_id?: string | null; month: number; year: number }
  ): Promise<BudgetStatus[]> {
    return requestJson<BudgetStatus[]>(`/finance/budgets${buildQuery(params)}`, { token });
  },

  deleteBudget(token: string, budgetId: string): Promise<void> {
    return requestJson<void>(`/finance/budgets/${budgetId}`, { method: "DELETE", token });
  },

  getFinancialSummary(
    token: string,
    params: { organization_id?: string | null; month?: number; year?: number }
  ): Promise<FinancialSummary> {
    return requestJson<FinancialSummary>(`/finance/summary${buildQuery(params)}`, { token });
  },

  getFinancialReport(
    token: string,
    params: { organization_id?: string | null; month?: number; year?: number }
  ): Promise<FinancialReport> {
    return requestJson<FinancialReport>(`/finance/reports${buildQuery(params)}`, { token });
  },

  // Module 3: Expense Tracking
  listExpenseCategories(
    token: string,
    organizationId?: string | null
  ): Promise<ExpenseCategoryItem[]> {
    return requestJson<ExpenseCategoryItem[]>(
      `/expenses/categories${buildQuery({ organization_id: organizationId })}`,
      { token }
    );
  },

  createCustomCategory(
    token: string,
    payload: { name: string; color_hex: string; organization_id?: string | null }
  ): Promise<ExpenseCategoryItem> {
    return requestJson<ExpenseCategoryItem>("/expenses/categories", {
      method: "POST",
      token,
      body: payload,
    });
  },

  addExpense(
    token: string,
    payload: {
      amount_minor: number;
      category_name: string;
      merchant_name?: string;
      description?: string;
      payment_method: string;
      organization_id?: string | null;
      incurred_at?: string;
    }
  ): Promise<ExpenseRecord> {
    return requestJson<ExpenseRecord>("/expenses", {
      method: "POST",
      token,
      body: payload,
    });
  },

  updateExpense(
    token: string,
    expenseId: string,
    payload: {
      amount_minor: number;
      category_name: string;
      merchant_name?: string;
      description?: string;
      payment_method: string;
    }
  ): Promise<ExpenseRecord> {
    return requestJson<ExpenseRecord>(`/expenses/${expenseId}`, {
      method: "PUT",
      token,
      body: payload,
    });
  },

  deleteExpense(token: string, expenseId: string): Promise<void> {
    return requestJson<void>(`/expenses/${expenseId}`, { method: "DELETE", token });
  },

  listExpenses(
    token: string,
    params: {
      organization_id?: string | null;
      category?: string;
      from_date?: string;
      to_date?: string;
      search?: string;
    }
  ): Promise<ExpenseRecord[]> {
    return requestJson<ExpenseRecord[]>(`/expenses${buildQuery(params)}`, { token });
  },

  getExpenseAnalytics(
    token: string,
    params: { organization_id?: string | null; from_date?: string; to_date?: string }
  ): Promise<ExpenseAnalytics> {
    return requestJson<ExpenseAnalytics>(`/expenses/analytics${buildQuery(params)}`, { token });
  },

  // Module 4: Business Automation & Notifications
  getBusinessDashboard(token: string, orgId: string): Promise<BusinessDashboard> {
    return requestJson<BusinessDashboard>(`/business/${orgId}/dashboard`, { token });
  },

  getBusinessReport(token: string, orgId: string): Promise<BusinessReport> {
    return requestJson<BusinessReport>(`/business/${orgId}/reports`, { token });
  },

  listProducts(token: string, orgId: string): Promise<ProductRecord[]> {
    return requestJson<ProductRecord[]>(`/business/${orgId}/products`, { token });
  },

  createProduct(
    token: string,
    orgId: string,
    payload: {
      name: string;
      sku: string;
      selling_price_minor: number;
      cost_price_minor: number;
      current_stock: number;
      reorder_level: number;
    }
  ): Promise<ProductRecord> {
    return requestJson<ProductRecord>(`/business/${orgId}/products`, {
      method: "POST",
      token,
      body: payload,
    });
  },

  adjustStock(
    token: string,
    orgId: string,
    productId: string,
    payload: { quantity_delta: number; movement_type: "restock" | "adjustment"; note?: string }
  ): Promise<ProductRecord> {
    return requestJson<ProductRecord>(`/business/${orgId}/products/${productId}/adjust-stock`, {
      method: "POST",
      token,
      body: payload,
    });
  },

  recordSale(
    token: string,
    orgId: string,
    payload: {
      customer_name: string;
      create_invoice: boolean;
      mark_paid: boolean;
      items: { product_id?: string; description: string; quantity: number; unit_price_minor?: number }[];
    }
  ): Promise<SaleRecord> {
    return requestJson<SaleRecord>(`/business/${orgId}/sales`, {
      method: "POST",
      token,
      body: payload,
    });
  },

  listInvoices(token: string, orgId: string): Promise<InvoiceRecord[]> {
    return requestJson<InvoiceRecord[]>(`/business/${orgId}/invoices`, { token });
  },

  updateInvoiceStatus(
    token: string,
    orgId: string,
    invoiceId: string,
    paymentStatus: "paid" | "unpaid" | "void"
  ): Promise<InvoiceRecord> {
    return requestJson<InvoiceRecord>(`/business/${orgId}/invoices/${invoiceId}/status`, {
      method: "PATCH",
      token,
      body: { payment_status: paymentStatus },
    });
  },

  listReminders(token: string, organizationId?: string | null): Promise<ReminderRecord[]> {
    return requestJson<ReminderRecord[]>(
      `/business/reminders${buildQuery({ organization_id: organizationId })}`,
      { token }
    );
  },

  createReminder(
    token: string,
    payload: {
      title: string;
      category_name: string;
      amount_minor: number;
      frequency: "weekly" | "monthly" | "quarterly";
      next_due_date: string;
      organization_id?: string | null;
    }
  ): Promise<ReminderRecord> {
    return requestJson<ReminderRecord>("/business/reminders", {
      method: "POST",
      token,
      body: payload,
    });
  },

  checkDueReminders(token: string, organizationId?: string | null): Promise<ReminderRecord[]> {
    return requestJson<ReminderRecord[]>(
      `/business/reminders/check-due${buildQuery({ organization_id: organizationId })}`,
      { method: "POST", token }
    );
  },

  listNotifications(token: string, organizationId?: string | null): Promise<NotificationItem[]> {
    return requestJson<NotificationItem[]>(
      `/notifications${buildQuery({ organization_id: organizationId })}`,
      { token }
    );
  },

  markNotificationRead(token: string, id: string): Promise<NotificationItem> {
    return requestJson<NotificationItem>(`/notifications/${id}/read`, {
      method: "PATCH",
      token,
    });
  },

  // Module 5: Financial Inclusion
  getSimpleDashboard(token: string, lang?: string): Promise<SimpleInclusionDashboard> {
    return requestJson<SimpleInclusionDashboard>(
      `/inclusion/simple-dashboard${buildQuery({ lang })}`,
      { token }
    );
  },

  getBudgetGuidance(token: string): Promise<BudgetGuidance> {
    return requestJson<BudgetGuidance>("/inclusion/budget-guidance", { token });
  },

  listLessons(token: string, lang?: string): Promise<LiteracyLesson[]> {
    return requestJson<LiteracyLesson[]>(`/inclusion/lessons${buildQuery({ lang })}`, { token });
  },

  completeLesson(token: string, slug: string): Promise<void> {
    return requestJson<void>(`/inclusion/lessons/${slug}/complete`, {
      method: "POST",
      token,
    });
  },

  listGlossary(token: string, params: { lang?: string; search?: string }): Promise<GlossaryTerm[]> {
    return requestJson<GlossaryTerm[]>(`/inclusion/glossary${buildQuery(params)}`, { token });
  },
};

