import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { formatMinorInr, mobileFinanceService } from "../services/financeService";
import { COLORS } from "../theme/tokens";
import type { TransactionRecord } from "../types/finance";

const TYPES = ["", "income", "expense", "payment", "sale"] as const;

export function TransactionsScreen() {
  const { accessToken } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const [search, setSearch] = useState("");
  const [txnType, setTxnType] = useState<string>("");
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const list = await mobileFinanceService.searchTransactions(accessToken, {
        transaction_type: txnType || undefined,
        search: search.trim() || undefined,
      });
      setTransactions(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setLoading(false);
    }
  }, [accessToken, txnType, search]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Transaction History</Text>
        <Text style={styles.subtitle}>Unified ledger synced in real time</Text>

        <TextInput
          style={styles.input}
          value={search}
          onChangeText={setSearch}
          placeholder="Search description or category..."
        />

        <View style={styles.row}>
          {TYPES.map((t) => (
            <Pressable
              key={t || "all"}
              style={[styles.chip, txnType === t && styles.chipActive]}
              onPress={() => setTxnType(t)}
            >
              <Text style={[styles.chipText, txnType === t && styles.chipTextActive]}>
                {t ? t.toUpperCase() : "ALL"}
              </Text>
            </Pressable>
          ))}
        </View>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        <View style={styles.card}>
          {loading ? (
            <Text style={styles.meta}>Loading transactions...</Text>
          ) : transactions.length === 0 ? (
            <Text style={styles.meta}>No transactions match your filters.</Text>
          ) : (
            transactions.map((t) => (
              <View key={t.id} style={styles.item}>
                <View style={styles.itemHeader}>
                  <Text style={styles.itemTitle}>
                    {t.transaction_type.toUpperCase()} — {formatMinorInr(t.amount_minor)}
                  </Text>
                  <Text style={styles.sourceBadge}>{t.source.toUpperCase()}</Text>
                </View>
                <Text style={styles.meta}>
                  {t.category} • {t.description || "Transaction"}
                </Text>
                <Text style={styles.dateText}>{new Date(t.occurred_at).toLocaleString()}</Text>
              </View>
            ))
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: COLORS.bg },
  container: { padding: 16 },
  title: { fontSize: 22, fontWeight: "700", color: COLORS.text },
  subtitle: { fontSize: 13, color: COLORS.textMuted, marginBottom: 12 },
  input: {
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 8,
    backgroundColor: COLORS.surface,
    fontSize: 14,
  },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginVertical: 10 },
  chip: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: "#cbd5e1",
    backgroundColor: COLORS.surface,
  },
  chipActive: { backgroundColor: COLORS.primary, borderColor: COLORS.primary },
  chipText: { fontSize: 12, color: "#334155" },
  chipTextActive: { color: "#fff", fontWeight: "600" },
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    padding: 14,
    borderWidth: 1,
    borderColor: COLORS.border,
  },
  item: { paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: COLORS.text },
  sourceBadge: {
    fontSize: 10,
    fontWeight: "700",
    color: COLORS.primary,
    backgroundColor: "#dbeafe",
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 6,
  },
  meta: { fontSize: 13, color: COLORS.textMuted, marginTop: 2 },
  dateText: { fontSize: 11, color: "#94a3b8", marginTop: 2 },
  error: { color: COLORS.danger, marginBottom: 8, fontSize: 13 },
});

