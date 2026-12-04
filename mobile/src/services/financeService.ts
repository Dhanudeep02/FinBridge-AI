import { mobileRequestJson } from "./authService";
import type {
  BudgetGuidance,
  BudgetStatus,
  BusinessDashboard,
  ExpenseAnalytics,
  ExpenseCategoryItem,
  ExpenseRecord,
  FinancialSummary,
  GlossaryTerm,
  IncomeRecord,
  InvoiceRecord,
  LiteracyLesson,
  NotificationItem,
  PaymentRecord,
  ProductRecord,
  ReminderRecord,
  SimpleInclusionDashboard,
  TransactionRecord,
} from "../types/finance";

export function formatMinorInr(minor: number): string {
  return `₹${(minor / 100).toFixed(2)}`;
}

export function majorToMinor(input: string): number {
  const parsed = Number.parseFloat(input);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return 0;
  }
  return Math.round(parsed * 100);
}

export const mobileFinanceService = {
  createSandboxOrder(
    token: string,
    payload: { amount_minor: number; payment_method: string; reference_note?: string },
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<PaymentRecord> {
    return mobileRequestJson<PaymentRecord>("/payments/create-order", {
      method: "POST",
      token,
      body: payload,
      fetchImpl,
      baseUrl,
    });
  },

  verifySandboxPayment(
    token: string,
    paymentId: string,
    outcome: "captured" | "failed"
  ): Promise<PaymentRecord> {
    return mobileRequestJson<PaymentRecord>(`/payments/${paymentId}/verify`, {
      method: "POST",
      token,
      body: { outcome },
    });
  },

  listPayments(token: string, search?: string): Promise<PaymentRecord[]> {
    const q = search ? `?search=${encodeURIComponent(search)}` : "";
    return mobileRequestJson<PaymentRecord[]>(`/payments/history${q}`, { token });
  },

  searchTransactions(
    token: string,
    params: { transaction_type?: string; search?: string } = {}
  ): Promise<TransactionRecord[]> {
    const qs = new URLSearchParams();
    if (params.transaction_type) qs.set("transaction_type", params.transaction_type);
    if (params.search) qs.set("search", params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return mobileRequestJson<TransactionRecord[]>(`/payments/transactions${suffix}`, { token });
  },

  getSummary(
    token: string,
    fetchImpl?: typeof fetch,
    baseUrl?: string
  ): Promise<FinancialSummary> {
    return mobileRequestJson<FinancialSummary>("/finance/summary", {
      token,
      fetchImpl,
      baseUrl,
    });
  },

  addIncome(
    token: string,
    payload: { title: string; income_source: string; amount_minor: number }
  ): Promise<IncomeRecord> {
    return mobileRequestJson<IncomeRecord>("/finance/income", {
      method: "POST",
      token,
      body: payload,
    });
  },

  listIncome(token: string): Promise<IncomeRecord[]> {
    return mobileRequestJson<IncomeRecord[]>("/finance/income", { token });
  },

  setBudget(
    token: string,
    payload: {
      category: string;
      monthly_limit_minor: number;
      alert_threshold_pct: number;
      month: number;
      year: number;
    }
  ): Promise<BudgetStatus> {
    return mobileRequestJson<BudgetStatus>("/finance/budgets", {
      method: "POST",
      token,
      body: payload,
    });
  },

  listBudgets(token: string, month: number, year: number): Promise<BudgetStatus[]> {
    return mobileRequestJson<BudgetStatus[]>(`/finance/budgets?month=${month}&year=${year}`, {
      token,
    });
  },

  listCategories(token: string): Promise<ExpenseCategoryItem[]> {
    return mobileRequestJson<ExpenseCategoryItem[]>("/expenses/categories", { token });
  },

  createCustomCategory(token: string, name: string): Promise<ExpenseCategoryItem> {
    return mobileRequestJson<ExpenseCategoryItem>("/expenses/categories", {
      method: "POST",
      token,
      body: { name, color_hex: "#0ea5e9" },
    });
  },

  listExpenses(token: string, category?: string): Promise<ExpenseRecord[]> {
    const q = category ? `?category=${encodeURIComponent(category)}` : "";
    return mobileRequestJson<ExpenseRecord[]>(`/expenses${q}`, { token });
  },

  addExpense(
    token: string,
    payload: {
      amount_minor: number;
      category_name: string;
      description?: string;
      payment_method: string;
    }
  ): Promise<ExpenseRecord> {
    return mobileRequestJson<ExpenseRecord>("/expenses", {
      method: "POST",
      token,
      body: payload,
    });
  },

  deleteExpense(token: string, expenseId: string): Promise<void> {
    return mobileRequestJson<void>(`/expenses/${expenseId}`, { method: "DELETE", token });
  },

  getExpenseAnalytics(token: string): Promise<ExpenseAnalytics> {
    return mobileRequestJson<ExpenseAnalytics>("/expenses/analytics", { token });
  },

  getBusinessDashboard(token: string, orgId: string): Promise<BusinessDashboard> {
    return mobileRequestJson<BusinessDashboard>(`/business/${orgId}/dashboard`, { token });
  },

  listProducts(token: string, orgId: string): Promise<ProductRecord[]> {
    return mobileRequestJson<ProductRecord[]>(`/business/${orgId}/products`, { token });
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
    return mobileRequestJson<ProductRecord>(`/business/${orgId}/products`, {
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
      items: { product_id?: string; description: string; quantity: number }[];
    }
  ): Promise<unknown> {
    return mobileRequestJson(`/business/${orgId}/sales`, {
      method: "POST",
      token,
      body: payload,
    });
  },

  listInvoices(token: string, orgId: string): Promise<InvoiceRecord[]> {
    return mobileRequestJson<InvoiceRecord[]>(`/business/${orgId}/invoices`, { token });
  },

  markInvoicePaid(token: string, orgId: string, invoiceId: string): Promise<InvoiceRecord> {
    return mobileRequestJson<InvoiceRecord>(`/business/${orgId}/invoices/${invoiceId}/status`, {
      method: "PATCH",
      token,
      body: { payment_status: "paid" },
    });
  },

  listReminders(token: string, orgId: string): Promise<ReminderRecord[]> {
    return mobileRequestJson<ReminderRecord[]>(`/business/reminders?organization_id=${orgId}`, {
      token,
    });
  },

  listNotifications(token: string, orgId: string): Promise<NotificationItem[]> {
    return mobileRequestJson<NotificationItem[]>(`/notifications?organization_id=${orgId}`, {
      token,
    });
  },

  getSimpleDashboard(token: string, lang?: string): Promise<SimpleInclusionDashboard> {
    const q = lang ? `?lang=${lang}` : "";
    return mobileRequestJson<SimpleInclusionDashboard>(`/inclusion/simple-dashboard${q}`, { token });
  },

  getBudgetGuidance(token: string): Promise<BudgetGuidance> {
    return mobileRequestJson<BudgetGuidance>("/inclusion/budget-guidance", { token });
  },

  listLessons(token: string, lang?: string): Promise<LiteracyLesson[]> {
    const q = lang ? `?lang=${lang}` : "";
    return mobileRequestJson<LiteracyLesson[]>(`/inclusion/lessons${q}`, { token });
  },

  completeLesson(token: string, slug: string): Promise<void> {
    return mobileRequestJson<void>(`/inclusion/lessons/${slug}/complete`, {
      method: "POST",
      token,
    });
  },

  listGlossary(token: string, lang?: string): Promise<GlossaryTerm[]> {
    const q = lang ? `?lang=${lang}` : "";
    return mobileRequestJson<GlossaryTerm[]>(`/inclusion/glossary${q}`, { token });
  },
};

