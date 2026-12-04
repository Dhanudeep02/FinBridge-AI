import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { mobileAiService } from "../services/aiService";
import { formatMinorInr, majorToMinor, mobileFinanceService } from "../services/financeService";
import { enqueueOfflineExpense } from "../services/offlineQueue";
import type { ExpenseAnalytics, ExpenseCategoryItem, ExpenseRecord } from "../types/finance";

export function ExpensesScreen() {
  const { accessToken } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const [amount, setAmount] = useState("");
  const [category, setCategory] = useState("Food");
  const [description, setDescription] = useState("");
  const [customCategory, setCustomCategory] = useState("");

  const [categories, setCategories] = useState<ExpenseCategoryItem[]>([]);
  const [expenses, setExpenses] = useState<ExpenseRecord[]>([]);
  const [analytics, setAnalytics] = useState<ExpenseAnalytics | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [cats, list, anal] = await Promise.all([
        mobileFinanceService.listCategories(accessToken),
        mobileFinanceService.listExpenses(accessToken),
        mobileFinanceService.getExpenseAnalytics(accessToken),
      ]);
      setCategories(cats);
      setExpenses(list);
      setAnalytics(anal);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load expenses");
    }
  }, [accessToken]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  const handleAddExpense = async () => {
    if (!accessToken) return;
    const minor = majorToMinor(amount);
    if (minor <= 0) {
      setError("Enter a positive expense amount.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      await mobileFinanceService.addExpense(accessToken, {
        amount_minor: minor,
        category_name: category,
        description: description.trim() || category,
        payment_method: "cash",
      });
      setAmount("");
      setDescription("");
      setNotice("Expense recorded.");
      await load();
    } catch (err) {
      await enqueueOfflineExpense({
        amount_minor: minor,
        category_name: category,
        description: description.trim() || category,
        payment_method: "cash",
      });
      setAmount("");
      setDescription("");
      setNotice(
        "Network unavailable — saved to Offline Draft Queue for sync when online."
      );
      setError(err instanceof Error ? err.message : null);
    }
  };

  const handleSuggestCategory = async () => {
    if (!accessToken) return;
    setError(null);
    try {
      const pred = await mobileAiService.classifyExpense(accessToken, {
        description: description.trim(),
      });
      setCategory(pred.predicted_category);
      setNotice(
        `AI suggested "${pred.predicted_category}" (${Math.round(pred.confidence * 100)}%)`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Classification unavailable offline");
    }
  };

  const handleAddCategory = async () => {
    if (!accessToken || !customCategory.trim()) return;
    setError(null);
    try {
      await mobileFinanceService.createCustomCategory(accessToken, customCategory.trim());
      setCategory(customCategory.trim());
      setCustomCategory("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create category");
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Expense Tracking</Text>
        <Text style={styles.subtitle}>Categories, history, and monthly spend summary</Text>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Add Expense</Text>
          <TextInput style={styles.input} keyboardType="decimal-pad" value={amount} onChangeText={setAmount} placeholder="Amount (INR)" />
          <View style={styles.row}>
            {categories.slice(0, 8).map((c) => (
              <Pressable
                key={c.slug}
                style={[styles.chip, category === c.name && styles.chipActive]}
                onPress={() => setCategory(c.name)}
              >
                <Text style={[styles.chipText, category === c.name && styles.chipTextActive]}>{c.name}</Text>
              </Pressable>
            ))}
          </View>
          <TextInput style={styles.input} value={description} onChangeText={setDescription} placeholder="Description" />

          {notice ? <Text style={styles.success}>{notice}</Text> : null}
          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Pressable style={styles.button} onPress={() => void handleAddExpense()}>
            <Text style={styles.buttonText}>Save Expense</Text>
          </Pressable>
          <Pressable style={styles.secondaryBtn} onPress={() => void handleSuggestCategory()}>
            <Text style={styles.buttonText}>Suggest Category (AI)</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Custom Category &amp; Monthly Chart</Text>
          <TextInput style={styles.input} value={customCategory} onChangeText={setCustomCategory} placeholder="New custom category" />
          <Pressable style={styles.secondaryBtn} onPress={() => void handleAddCategory()}>
            <Text style={styles.buttonText}>Create Category</Text>
          </Pressable>

          {(analytics?.monthly_series ?? []).map((m) => (
            <Text key={m.month_key} style={styles.itemMeta}>
              {m.label}: {formatMinorInr(m.total_minor)}
            </Text>
          ))}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Expenses ({expenses.length})</Text>
          {expenses.length === 0 ? (
            <Text style={styles.empty}>No expenses recorded yet.</Text>
          ) : (
            expenses.map((e) => (
              <View key={e.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {e.category_name} — {formatMinorInr(e.amount_minor)}
                </Text>
                <Text style={styles.itemMeta}>{e.description}</Text>
                <Pressable
                  style={styles.deleteBtn}
                  onPress={() => void mobileFinanceService.deleteExpense(accessToken!, e.id).then(load)}
                >
                  <Text style={styles.buttonText}>Delete</Text>
                </Pressable>
              </View>
            ))
          )}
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
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 14, borderWidth: 1, borderColor: "#e2e8f0", marginBottom: 14 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 8, color: "#0f172a" },
  input: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 14, marginTop: 8 },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 8 },
  chip: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 999, borderWidth: 1, borderColor: "#cbd5e1" },
  chipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  chipText: { fontSize: 12, color: "#334155" },
  chipTextActive: { color: "#fff", fontWeight: "600" },
  button: { backgroundColor: "#2563eb", paddingVertical: 11, borderRadius: 10, alignItems: "center", marginTop: 12 },
  secondaryBtn: { backgroundColor: "#334155", paddingVertical: 10, borderRadius: 10, alignItems: "center", marginTop: 8, marginBottom: 10 },
  deleteBtn: { backgroundColor: "#dc2626", paddingVertical: 5, paddingHorizontal: 10, borderRadius: 8, alignSelf: "flex-start", marginTop: 6 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 13 },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 12, color: "#64748b", marginTop: 2 },
  empty: { color: "#64748b", fontSize: 13 },
  success: { color: "#166534", marginTop: 8, fontSize: 13 },
  error: { color: "#b91c1c", marginTop: 8, fontSize: 13 },
});

