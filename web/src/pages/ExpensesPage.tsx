import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Card } from "../components/common/Card";
import { MonthlyBarChart } from "../components/common/MonthlyBarChart";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useRealtime } from "../context/RealtimeContext";
import { aiService } from "../services/aiService";
import { financeService, formatMinorInr, majorToMinor } from "../services/financeService";
import type { ExpenseAnalytics, ExpenseCategoryItem, ExpenseRecord } from "../types/finance";

export function ExpensesPage() {
  const { accessToken, activeOrgId } = useAuth();
  const { eventVersion } = useRealtime();

  const [categories, setCategories] = useState<ExpenseCategoryItem[]>([]);
  const [expenses, setExpenses] = useState<ExpenseRecord[]>([]);
  const [analytics, setAnalytics] = useState<ExpenseAnalytics | null>(null);

  const [amountRupees, setAmountRupees] = useState("");
  const [categoryName, setCategoryName] = useState("Food");
  const [merchantName, setMerchantName] = useState("");
  const [description, setDescription] = useState("");
  const [paymentMethod, setPaymentMethod] = useState("cash");
  const [editingId, setEditingId] = useState<string | null>(null);

  const [newCategoryName, setNewCategoryName] = useState("");
  const [filterCategory, setFilterCategory] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const fromIso = fromDate ? `${fromDate}T00:00:00Z` : undefined;
      const toIso = toDate ? `${toDate}T23:59:59Z` : undefined;

      const [cats, list, anal] = await Promise.all([
        financeService.listExpenseCategories(accessToken, activeOrgId),
        financeService.listExpenses(accessToken, {
          organization_id: activeOrgId,
          category: filterCategory || undefined,
          from_date: fromIso,
          to_date: toIso,
        }),
        financeService.getExpenseAnalytics(accessToken, {
          organization_id: activeOrgId,
          from_date: fromIso,
          to_date: toIso,
        }),
      ]);
      setCategories(cats);
      setExpenses(list);
      setAnalytics(anal);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load expenses");
    } finally {
      setLoading(false);
    }
  }, [accessToken, activeOrgId, filterCategory, fromDate, toDate]);

  useEffect(() => {
    void loadData();
  }, [loadData, eventVersion]);

  async function handleSaveExpense(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken) return;
    const minor = majorToMinor(amountRupees);
    if (minor <= 0) {
      setError("Enter a valid positive expense amount.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      if (editingId) {
        await financeService.updateExpense(accessToken, editingId, {
          amount_minor: minor,
          category_name: categoryName,
          merchant_name: merchantName.trim() || undefined,
          description: description.trim(),
          payment_method: paymentMethod,
        });
        setNotice("Expense updated.");
        setEditingId(null);
      } else {
        await financeService.addExpense(accessToken, {
          amount_minor: minor,
          category_name: categoryName,
          merchant_name: merchantName.trim() || undefined,
          description: description.trim(),
          payment_method: paymentMethod,
          organization_id: activeOrgId,
        });
        setNotice("Expense added.");
      }
      setAmountRupees("");
      setMerchantName("");
      setDescription("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save expense");
    }
  }

  async function handleAddCustomCategory(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!accessToken || !newCategoryName.trim()) return;
    setError(null);
    try {
      await financeService.createCustomCategory(accessToken, {
        name: newCategoryName.trim(),
        color_hex: "#0ea5e9",
        organization_id: activeOrgId,
      });
      setCategoryName(newCategoryName.trim());
      setNewCategoryName("");
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create category");
    }
  }

  function startEdit(exp: ExpenseRecord) {
    setEditingId(exp.id);
    setAmountRupees((exp.amount_minor / 100).toFixed(2));
    setCategoryName(exp.category_name);
    setMerchantName(exp.merchant_name ?? "");
    setDescription(exp.description);
    setPaymentMethod(exp.payment_method);
  }

  async function handleSuggestCategory() {
    if (!accessToken) return;
    setError(null);
    setNotice(null);
    try {
      const suggestion = await aiService.classifyExpense(accessToken, {
        description,
        merchant_name: merchantName.trim() || undefined,
        organization_id: activeOrgId,
      });
      setCategoryName(suggestion.predicted_category);
      setNotice(
        `Suggested "${suggestion.predicted_category}" (${Math.round(suggestion.confidence * 100)}% confidence): ${suggestion.explanation}`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not classify expense");
    }
  }

  return (
    <div className="fb-stack">
      <div className="fb-grid">
        <Card
          title={editingId ? "Edit Expense" : "Add Expense"}
          subtitle="Track daily spending by category and payment method"
        >
          <form onSubmit={(e) => void handleSaveExpense(e)} className="fb-form">
            <label className="fb-field">
              <span>Amount (INR)</span>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={amountRupees}
                onChange={(e) => setAmountRupees(e.target.value)}
                placeholder="350"
              />
            </label>
            <label className="fb-field">
              <span>Category</span>
              <select value={categoryName} onChange={(e) => setCategoryName(e.target.value)}>
                {categories.map((cat) => (
                  <option key={cat.slug} value={cat.name}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="fb-field">
              <span>Merchant / Payee (Optional)</span>
              <input
                type="text"
                value={merchantName}
                onChange={(e) => setMerchantName(e.target.value)}
                placeholder="Fresh Mart"
              />
            </label>
            <label className="fb-field">
              <span>Description</span>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Groceries"
              />
            </label>
            <label className="fb-field">
              <span>Payment Method</span>
              <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                <option value="cash">Cash</option>
                <option value="sandbox_upi">Sandbox UPI</option>
                <option value="sandbox_card">Sandbox Card</option>
                <option value="bank_transfer">Bank Transfer</option>
                <option value="other">Other</option>
              </select>
            </label>

            {notice ? <p className="fb-success-text">{notice}</p> : null}
            {error ? <p className="fb-error-text">{error}</p> : null}

            <div className="fb-row-gap">
              <button type="submit" className="fb-button">
                {editingId ? "Update Expense" : "Add Expense"}
              </button>
              <button
                type="button"
                className="fb-button fb-button--secondary"
                onClick={() => void handleSuggestCategory()}
              >
                Suggest Category (AI)
              </button>
              {editingId ? (
                <button
                  type="button"
                  className="fb-button fb-button--secondary"
                  onClick={() => {
                    setEditingId(null);
                    setAmountRupees("");
                    setDescription("");
                  }}
                >
                  Cancel
                </button>
              ) : null}
            </div>
          </form>
        </Card>

        <Card title="Custom Categories & Monthly Chart" subtitle="Create custom tags and inspect monthly totals">
          <form onSubmit={(e) => void handleAddCustomCategory(e)} className="fb-filter-row">
            <input
              type="text"
              className="fb-input-inline"
              placeholder="New custom category..."
              value={newCategoryName}
              onChange={(e) => setNewCategoryName(e.target.value)}
            />
            <button type="submit" className="fb-button">
              Add Category
            </button>
          </form>

          <div className="fb-section-block">
            <MonthlyBarChart
              title="Monthly Expenses Chart"
              primaryLabel="Monthly Spend"
              points={(analytics?.monthly_series ?? []).map((pt) => ({
                label: pt.label,
                valueMinor: pt.total_minor,
              }))}
            />
          </div>

          {analytics && analytics.by_category.length > 0 ? (
            <div className="fb-section-block">
              <h3 className="fb-subheading">Category-wise Summary</h3>
              <ul className="fb-module-list">
                {analytics.by_category.map((item) => (
                  <li key={item.category_name} className="fb-module-item fb-row-between">
                    <strong>{item.category_name}</strong>
                    <span>
                      {formatMinorInr(item.total_minor)} ({item.count})
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </Card>
      </div>

      <Card title="Expense History & Date Filters" subtitle="Filter by category and date range">
        <div className="fb-filter-row">
          <select
            className="fb-input-inline"
            aria-label="Filter by category"
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.slug} value={c.name}>
                {c.name}
              </option>
            ))}
          </select>
          <input
            type="date"
            aria-label="From date"
            className="fb-input-inline"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
          />
          <input
            type="date"
            aria-label="To date"
            className="fb-input-inline"
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
          />
        </div>

        {loading ? (
          <p>Loading expenses...</p>
        ) : expenses.length === 0 ? (
          <p className="fb-empty-text">No expenses match your filters.</p>
        ) : (
          <ul className="fb-module-list">
            {expenses.map((exp) => (
              <li key={exp.id} className="fb-module-item fb-row-between">
                <div>
                  <strong>
                    {exp.category_name} — {formatMinorInr(exp.amount_minor)}
                  </strong>
                  <span>
                    {exp.merchant_name ? `${exp.merchant_name} • ` : ""}
                    {exp.description || "Expense"} • {new Date(exp.incurred_at).toLocaleDateString()}
                  </span>
                </div>
                <div className="fb-row-gap">
                  <StatusBadge tone="neutral" label={exp.payment_method} />
                  <button
                    type="button"
                    className="fb-button fb-button--secondary"
                    onClick={() => startEdit(exp)}
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    className="fb-button fb-button--secondary"
                    onClick={() => void financeService.deleteExpense(accessToken!, exp.id).then(loadData)}
                  >
                    Delete
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

