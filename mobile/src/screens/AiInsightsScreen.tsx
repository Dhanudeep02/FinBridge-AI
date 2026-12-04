import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import {
  mobileAiService,
  type MobileAnomalyResponse,
  type MobileBusinessInsightsResponse,
  type MobileCashflowForecastResponse,
  type MobileClassifyResponse,
  type MobileExpenseForecastResponse,
} from "../services/aiService";
import { formatMinorInr, mobileFinanceService } from "../services/financeService";
import type { ExpenseRecord } from "../types/finance";

export function AiInsightsScreen() {
  const { accessToken, memberships } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const orgId = memberships[0]?.organization_id ?? null;

  const [sampleDesc, setSampleDesc] = useState("Weekly groceries at market");
  const [clsRes, setClsRes] = useState<MobileClassifyResponse | null>(null);
  const [anomalies, setAnomalies] = useState<MobileAnomalyResponse | null>(null);
  const [expForecast, setExpForecast] = useState<MobileExpenseForecastResponse | null>(null);
  const [cfForecast, setCfForecast] = useState<MobileCashflowForecastResponse | null>(null);
  const [bizInsights, setBizInsights] = useState<MobileBusinessInsightsResponse | null>(null);
  const [expenses, setExpenses] = useState<ExpenseRecord[]>([]);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    const [anom, expF, cfF, expList] = await Promise.all([
      mobileAiService.getAnomalies(accessToken),
      mobileAiService.getExpenseForecast(accessToken, 30),
      mobileAiService.getCashflowForecast(accessToken, 30),
      mobileFinanceService.listExpenses(accessToken),
    ]);
    setAnomalies(anom);
    setExpForecast(expF);
    setCfForecast(cfF);
    setExpenses(expList.slice(0, 4));
    if (orgId) {
      setBizInsights(await mobileAiService.getBusinessInsights(accessToken, orgId));
    }
  }, [accessToken, orgId]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  const handleClassify = async () => {
    if (!accessToken) return;
    setClsRes(await mobileAiService.classifyExpense(accessToken, { description: sampleDesc }));
  };

  const handleMarkFood = async (expenseId: string, newCat: string) => {
    if (!accessToken) return;
    await mobileAiService.submitFeedback(accessToken, expenseId, newCat);
    setNotice(`Updated expense category to ${newCat}.`);
    await load();
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>AI Insights</Text>
        <Text style={styles.subtitle}>Local Scikit-learn analytics • No external AI calls</Text>

        {notice ? <Text style={styles.success}>{notice}</Text> : null}

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>30-Day Expense Forecast</Text>
          {expForecast?.insufficient_data ? (
            <Text style={styles.warn}>{expForecast.message}</Text>
          ) : expForecast ? (
            <>
              <Text style={styles.bigValue}>
                {formatMinorInr(expForecast.predicted_total_minor ?? 0)}
              </Text>
              <Text style={styles.meta}>
                Range: {formatMinorInr(expForecast.lower_bound_minor ?? 0)} –{" "}
                {formatMinorInr(expForecast.upper_bound_minor ?? 0)}
              </Text>
              <Text style={styles.meta}>{expForecast.explanation}</Text>
            </>
          ) : null}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Cash-Flow Projection (30 Days)</Text>
          {cfForecast?.insufficient_data ? (
            <Text style={styles.warn}>{cfForecast.message}</Text>
          ) : cfForecast ? (
            <>
              <Text style={styles.meta}>
                Inflow: {formatMinorInr(cfForecast.projected_income_minor ?? 0)} • Outflow:{" "}
                {formatMinorInr(cfForecast.projected_expense_minor ?? 0)}
              </Text>
              <Text style={styles.itemTitle}>
                Projected Net: {formatMinorInr(cfForecast.projected_net_minor ?? 0)}
              </Text>
            </>
          ) : null}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Unusual Spending Review</Text>
          {anomalies?.insufficient_data ? (
            <Text style={styles.warn}>{anomalies.message}</Text>
          ) : anomalies?.alerts.length ? (
            anomalies.alerts.map((a) => (
              <View key={a.expense_id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  [REVIEW] {a.category_name}: {formatMinorInr(a.amount_minor)}
                </Text>
                <Text style={styles.meta}>{a.reason}</Text>
              </View>
            ))
          ) : (
            <Text style={styles.meta}>{anomalies?.message ?? "No unusual spending detected."}</Text>
          )}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Expense Classifier</Text>
          <TextInput style={styles.input} value={sampleDesc} onChangeText={setSampleDesc} />
          <Pressable style={styles.button} onPress={() => void handleClassify()}>
            <Text style={styles.buttonText}>Predict Category</Text>
          </Pressable>
          {clsRes ? (
            <Text style={styles.meta}>
              {clsRes.predicted_category} ({Math.round(clsRes.confidence * 100)}%) —{" "}
              {clsRes.explanation}
            </Text>
          ) : null}
        </View>

        {expenses.length > 0 ? (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>Review Recent Classifications</Text>
            {expenses.map((e) => (
              <View key={e.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {e.description || e.category_name} — {e.category_name}
                </Text>
                <Pressable
                  style={styles.smallBtn}
                  onPress={() => void handleMarkFood(e.id, e.category_name === "Food" ? "Other" : "Food")}
                >
                  <Text style={styles.buttonText}>
                    Switch to {e.category_name === "Food" ? "Other" : "Food"}
                  </Text>
                </Pressable>
              </View>
            ))}
          </View>
        ) : null}

        {bizInsights ? (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>Business Suggestions</Text>
            {bizInsights.suggestions.map((s) => (
              <Text key={s} style={styles.meta}>
                • {s}
              </Text>
            ))}
          </View>
        ) : null}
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
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 6, color: "#0f172a" },
  bigValue: { fontSize: 20, fontWeight: "700", color: "#0f172a" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a", marginTop: 4 },
  meta: { fontSize: 13, color: "#475569", marginTop: 4 },
  warn: { fontSize: 13, color: "#92400e", fontWeight: "600" },
  success: { color: "#166534", marginBottom: 8, fontSize: 13 },
  input: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 14 },
  button: { backgroundColor: "#2563eb", paddingVertical: 10, borderRadius: 10, alignItems: "center", marginTop: 10 },
  smallBtn: { backgroundColor: "#334155", paddingVertical: 6, paddingHorizontal: 10, borderRadius: 8, alignSelf: "flex-start", marginTop: 6 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 13 },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
});

