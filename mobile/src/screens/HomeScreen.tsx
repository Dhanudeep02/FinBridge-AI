import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import { StatusCard } from "../components/StatusCard";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { mobileAiService, type MobileExpenseForecastResponse } from "../services/aiService";
import { formatMinorInr, mobileFinanceService } from "../services/financeService";
import { fetchBackendHealth } from "../services/healthService";
import {
  flushOfflineQueue,
  getOfflineQueue,
  type OfflineExpenseDraft,
} from "../services/offlineQueue";
import { COLORS } from "../theme/tokens";
import type { BudgetStatus, FinancialSummary, TransactionRecord } from "../types/finance";
import type { HealthStatus } from "../types/health";

interface HomeScreenProps {
  onNavigateTab?: (tab: "transactions" | "finance" | "expenses" | "ai") => void;
}

export function HomeScreen({ onNavigateTab }: HomeScreenProps) {
  const { user, accessToken } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const now = new Date();
  const month = now.getUTCMonth() + 1;
  const year = now.getUTCFullYear();

  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [summary, setSummary] = useState<FinancialSummary | null>(null);
  const [budgets, setBudgets] = useState<BudgetStatus[]>([]);
  const [recentTxns, setRecentTxns] = useState<TransactionRecord[]>([]);
  const [forecast, setForecast] = useState<MobileExpenseForecastResponse | null>(null);
  const [offlineQueue, setOfflineQueue] = useState<OfflineExpenseDraft[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [syncNotice, setSyncNotice] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    const queued = await getOfflineQueue();
    setOfflineQueue(queued);

    try {
      const h = await fetchBackendHealth();
      setHealth(h);
      if (accessToken) {
        const [sum, budList, txns, fcst] = await Promise.all([
          mobileFinanceService.getSummary(accessToken),
          mobileFinanceService.listBudgets(accessToken, month, year),
          mobileFinanceService.searchTransactions(accessToken),
          mobileAiService.getExpenseForecast(accessToken, 30),
        ]);
        setSummary(sum);
        setBudgets(budList.slice(0, 3));
        setRecentTxns(txns.slice(0, 4));
        setForecast(fcst);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Offline or backend unreachable");
    } finally {
      setLoading(false);
    }
  }, [accessToken, month, year]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard, eventVersion]);

  const handleSyncOffline = async () => {
    if (!accessToken) return;
    setSyncNotice(null);
    const result = await flushOfflineQueue((draft) =>
      mobileFinanceService.addExpense(accessToken, {
        amount_minor: draft.amount_minor,
        category_name: draft.category_name,
        description: draft.description,
        payment_method: draft.payment_method,
      })
    );
    setOfflineQueue(result.remaining);
    setSyncNotice(
      `Synced ${result.synced} offline draft(s). ${result.remaining.length} remaining.`
    );
    await loadDashboard();
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <View style={styles.header}>
          <Text style={styles.brand}>Hello, {user?.full_name ?? "FinBridge User"}</Text>
          <Text style={styles.caption}>Real-time Personal &amp; Business Dashboard</Text>
        </View>

        {error ? (
          <View style={styles.errorBanner}>
            <Text style={styles.errorBannerText}>Connection issue: {error}</Text>
          </View>
        ) : null}

        {offlineQueue.length > 0 ? (
          <View style={styles.offlineCard}>
            <Text style={styles.itemTitle}>
              {offlineQueue.length} Offline Expense Draft(s) Pending Sync
            </Text>
            <Pressable style={styles.syncBtn} onPress={() => void handleSyncOffline()}>
              <Text style={styles.buttonText}>Sync Now</Text>
            </Pressable>
          </View>
        ) : null}

        {syncNotice ? <Text style={styles.success}>{syncNotice}</Text> : null}

        <View style={styles.kpiCard}>
          <Text style={styles.kpiLabel}>Available Net Balance</Text>
          <Text style={styles.kpiHero}>
            {summary ? formatMinorInr(summary.net_balance_minor) : loading ? "Loading..." : "—"}
          </Text>
          <Text style={styles.kpiSub}>
            Income: {summary ? formatMinorInr(summary.total_income_minor) : "—"} • Expenses:{" "}
            {summary ? formatMinorInr(summary.total_expense_minor) : "—"}
          </Text>
        </View>

        {onNavigateTab ? (
          <View style={styles.actionRow}>
            <Pressable style={styles.actionBtn} onPress={() => onNavigateTab("finance")}>
              <Text style={styles.buttonText}>+ Income</Text>
            </Pressable>
            <Pressable style={styles.actionBtn} onPress={() => onNavigateTab("expenses")}>
              <Text style={styles.buttonText}>+ Expense</Text>
            </Pressable>
            <Pressable style={styles.actionBtnDark} onPress={() => onNavigateTab("transactions")}>
              <Text style={styles.buttonText}>History</Text>
            </Pressable>
            <Pressable style={styles.actionBtnDark} onPress={() => onNavigateTab("ai")}>
              <Text style={styles.buttonText}>AI</Text>
            </Pressable>
          </View>
        ) : null}

        <StatusCard
          title="AI 30-Day Expense Outlook"
          statusLabel={
            forecast?.insufficient_data
              ? "Insufficient Data"
              : forecast?.predicted_total_minor !== null && forecast?.predicted_total_minor !== undefined
                ? formatMinorInr(forecast.predicted_total_minor)
                : "Checking..."
          }
          subtitle={forecast?.message}
        />

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Budget Progress ({month}/{year})</Text>
          {budgets.length === 0 ? (
            <Text style={styles.meta}>No budgets configured yet.</Text>
          ) : (
            budgets.map((b) => (
              <View key={b.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {b.category} — {b.utilization_pct}% ({b.status.toUpperCase()})
                </Text>
                <Text style={styles.meta}>
                  {formatMinorInr(b.spent_minor)} of {formatMinorInr(b.monthly_limit_minor)}
                </Text>
              </View>
            ))
          )}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Recent Transactions</Text>
          {recentTxns.length === 0 ? (
            <Text style={styles.meta}>No transactions recorded yet.</Text>
          ) : (
            recentTxns.map((t) => (
              <View key={t.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {t.transaction_type.toUpperCase()} — {formatMinorInr(t.amount_minor)}
                </Text>
                <Text style={styles.meta}>
                  [{t.source.toUpperCase()}] {t.category} • {t.description}
                </Text>
              </View>
            ))
          )}
        </View>

        <StatusCard
          title="Backend & Database Health"
          statusLabel={health ? `${health.status.toUpperCase()} (${health.database})` : "Checking..."}
        />

        <Pressable style={styles.button} onPress={() => void loadDashboard()} disabled={loading}>
          <Text style={styles.buttonText}>{loading ? "Refreshing..." : "Refresh Dashboard"}</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 16 },
  header: { marginBottom: 14 },
  brand: { fontSize: 22, fontWeight: "700", color: COLORS.text },
  caption: { marginTop: 2, fontSize: 13, color: COLORS.textMuted },
  errorBanner: {
    backgroundColor: "#fee2e2",
    borderRadius: 10,
    padding: 10,
    marginBottom: 10,
  },
  errorBannerText: { color: "#991b1b", fontSize: 13, fontWeight: "600" },
  offlineCard: {
    backgroundColor: "#fef3c7",
    borderRadius: 10,
    padding: 12,
    marginBottom: 12,
  },
  syncBtn: {
    backgroundColor: COLORS.warning,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    alignSelf: "flex-start",
    marginTop: 8,
  },
  kpiCard: {
    backgroundColor: COLORS.navy,
    borderRadius: 14,
    padding: 16,
    marginBottom: 12,
  },
  kpiLabel: { color: "#94a3b8", fontSize: 12, fontWeight: "600", textTransform: "uppercase" },
  kpiHero: { color: "#ffffff", fontSize: 26, fontWeight: "700", marginTop: 4 },
  kpiSub: { color: "#cbd5e1", fontSize: 13, marginTop: 6 },
  actionRow: { flexDirection: "row", gap: 8, marginBottom: 14 },
  actionBtn: {
    flex: 1,
    backgroundColor: COLORS.primary,
    paddingVertical: 10,
    borderRadius: 10,
    alignItems: "center",
  },
  actionBtnDark: {
    flex: 1,
    backgroundColor: COLORS.slateDark,
    paddingVertical: 10,
    borderRadius: 10,
    alignItems: "center",
  },
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    padding: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
    marginBottom: 12,
  },
  sectionTitle: { fontSize: 15, fontWeight: "700", color: COLORS.text, marginBottom: 6 },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: COLORS.text },
  meta: { fontSize: 12, color: COLORS.textMuted, marginTop: 2 },
  success: { color: COLORS.success, fontSize: 13, marginBottom: 8 },
  button: {
    backgroundColor: COLORS.primary,
    paddingVertical: 12,
    borderRadius: 10,
    alignItems: "center",
    marginBottom: 20,
  },
  buttonText: { color: "#ffffff", fontWeight: "600", fontSize: 13 },
});
