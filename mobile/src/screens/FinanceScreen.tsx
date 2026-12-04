import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { formatMinorInr, majorToMinor, mobileFinanceService } from "../services/financeService";
import type { BudgetStatus, FinancialSummary, IncomeRecord } from "../types/finance";

export function FinanceScreen() {
  const { accessToken } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const now = new Date();
  const month = now.getUTCMonth() + 1;
  const year = now.getUTCFullYear();

  const [incomeTitle, setIncomeTitle] = useState("");
  const [incomeAmount, setIncomeAmount] = useState("");
  const [budgetCat, setBudgetCat] = useState("Food");
  const [budgetLimit, setBudgetLimit] = useState("");

  const [summary, setSummary] = useState<FinancialSummary | null>(null);
  const [incomes, setIncomes] = useState<IncomeRecord[]>([]);
  const [budgets, setBudgets] = useState<BudgetStatus[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [sum, incList, budList] = await Promise.all([
        mobileFinanceService.getSummary(accessToken),
        mobileFinanceService.listIncome(accessToken),
        mobileFinanceService.listBudgets(accessToken, month, year),
      ]);
      setSummary(sum);
      setIncomes(incList);
      setBudgets(budList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load finance summary");
    }
  }, [accessToken, month, year]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  const handleAddIncome = async () => {
    if (!accessToken) return;
    const minor = majorToMinor(incomeAmount);
    if (!incomeTitle.trim() || minor <= 0) {
      setError("Provide income title and positive amount.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await mobileFinanceService.addIncome(accessToken, {
        title: incomeTitle.trim(),
        income_source: "salary",
        amount_minor: minor,
      });
      setIncomeTitle("");
      setIncomeAmount("");
      setNotice("Income added.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add income");
    }
  };

  const handleSetBudget = async () => {
    if (!accessToken) return;
    const minor = majorToMinor(budgetLimit);
    if (!budgetCat.trim() || minor <= 0) {
      setError("Provide budget category and positive limit.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await mobileFinanceService.setBudget(accessToken, {
        category: budgetCat.trim(),
        monthly_limit_minor: minor,
        alert_threshold_pct: 80,
        month,
        year,
      });
      setBudgetLimit("");
      setNotice("Budget saved.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save budget");
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Financial Management</Text>
        <Text style={styles.subtitle}>Balances, income, and monthly budgets</Text>

        {summary ? (
          <View style={styles.kpiCard}>
            <Text style={styles.kpiRow}>Total Income: {formatMinorInr(summary.total_income_minor)}</Text>
            <Text style={styles.kpiRow}>Total Expenses: {formatMinorInr(summary.total_expense_minor)}</Text>
            <Text style={styles.kpiBold}>Net Balance: {formatMinorInr(summary.net_balance_minor)}</Text>
          </View>
        ) : null}

        {notice ? <Text style={styles.success}>{notice}</Text> : null}
        {error ? <Text style={styles.error}>{error}</Text> : null}

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Add Income</Text>
          <TextInput style={styles.input} value={incomeTitle} onChangeText={setIncomeTitle} placeholder="Title (e.g. Salary)" />
          <TextInput style={styles.input} keyboardType="decimal-pad" value={incomeAmount} onChangeText={setIncomeAmount} placeholder="Amount (INR)" />
          <Pressable style={styles.button} onPress={() => void handleAddIncome()}>
            <Text style={styles.buttonText}>Save Income</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Set Monthly Budget ({month}/{year})</Text>
          <TextInput style={styles.input} value={budgetCat} onChangeText={setBudgetCat} placeholder="Category" />
          <TextInput style={styles.input} keyboardType="decimal-pad" value={budgetLimit} onChangeText={setBudgetLimit} placeholder="Monthly Limit (INR)" />
          <Pressable style={styles.button} onPress={() => void handleSetBudget()}>
            <Text style={styles.buttonText}>Save Budget</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Budget Monitoring</Text>
          {budgets.length === 0 ? (
            <Text style={styles.empty}>No budgets set for this month.</Text>
          ) : (
            budgets.map((b) => (
              <View key={b.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {b.category}: {b.utilization_pct}% ({b.status.toUpperCase()})
                </Text>
                <Text style={styles.itemMeta}>
                  {formatMinorInr(b.spent_minor)} / {formatMinorInr(b.monthly_limit_minor)}
                </Text>
              </View>
            ))
          )}
          <Text style={[styles.sectionTitle, { marginTop: 14 }]}>Income History ({incomes.length})</Text>
          {incomes.slice(0, 5).map((i) => (
            <Text key={i.id} style={styles.itemMeta}>
              • {i.title}: {formatMinorInr(i.amount_minor)}
            </Text>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f8fafc" },
  container: { padding: 16 },
  title: { fontSize: 22, fontWeight: "700", color: "#0f172a" },
  subtitle: { fontSize: 13, color: "#64748b", marginBottom: 12 },
  kpiCard: { backgroundColor: "#0f172a", borderRadius: 12, padding: 14, marginBottom: 12 },
  kpiRow: { color: "#cbd5e1", fontSize: 14, marginBottom: 4 },
  kpiBold: { color: "#ffffff", fontSize: 17, fontWeight: "700", marginTop: 4 },
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 14, borderWidth: 1, borderColor: "#e2e8f0", marginBottom: 14 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 8, color: "#0f172a" },
  input: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 14, marginTop: 8 },
  button: { backgroundColor: "#2563eb", paddingVertical: 11, borderRadius: 10, alignItems: "center", marginTop: 12 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 13 },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 12, color: "#64748b", marginTop: 2 },
  empty: { color: "#64748b", fontSize: 13 },
  success: { color: "#166534", marginBottom: 8, fontSize: 13 },
  error: { color: "#b91c1c", marginBottom: 8, fontSize: 13 },
});

