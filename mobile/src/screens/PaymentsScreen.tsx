import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { formatMinorInr, majorToMinor, mobileFinanceService } from "../services/financeService";
import type { PaymentRecord } from "../types/finance";

const METHODS = ["sandbox_upi", "sandbox_card", "sandbox_wallet", "cash"] as const;

export function PaymentsScreen() {
  const { accessToken } = useMobileAuth();
  const { eventVersion, recentEvents } = useMobileRealtime();
  const [amount, setAmount] = useState("250");
  const [method, setMethod] = useState<string>("sandbox_upi");
  const [note, setNote] = useState("");
  const [search, setSearch] = useState("");
  const [payments, setPayments] = useState<PaymentRecord[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken) return;
    try {
      setPayments(await mobileFinanceService.listPayments(accessToken, search.trim() || undefined));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load payments");
    }
  }, [accessToken, search]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  const handleCreate = async () => {
    if (!accessToken) return;
    const minor = majorToMinor(amount);
    if (minor <= 0) {
      setError("Enter a valid positive amount.");
      return;
    }
    setError(null);
    setNotice(null);
    try {
      const order = await mobileFinanceService.createSandboxOrder(accessToken, {
        amount_minor: minor,
        payment_method: method,
        reference_note: note.trim() || undefined,
      });
      setNote("");
      setNotice(`Sandbox order ${order.provider_order_id} created.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Order failed");
    }
  };

  const handleVerify = async (id: string, outcome: "captured" | "failed") => {
    if (!accessToken) return;
    setError(null);
    try {
      await mobileFinanceService.verifySandboxPayment(accessToken, id, outcome);
      setNotice(`Payment ${outcome}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Digital Payments (Sandbox)</Text>
        <Text style={styles.subtitle}>Test-only payments — no real money or PINs</Text>

        <View style={styles.card}>
          <Text style={styles.label}>Amount (INR)</Text>
          <TextInput style={styles.input} keyboardType="decimal-pad" value={amount} onChangeText={setAmount} />

          <Text style={styles.label}>Method</Text>
          <View style={styles.row}>
            {METHODS.map((m) => (
              <Pressable
                key={m}
                style={[styles.chip, method === m && styles.chipActive]}
                onPress={() => setMethod(m)}
              >
                <Text style={[styles.chipText, method === m && styles.chipTextActive]}>{m}</Text>
              </Pressable>
            ))}
          </View>

          <Text style={styles.label}>Reference Note</Text>
          <TextInput style={styles.input} value={note} onChangeText={setNote} placeholder="Optional note" />

          {notice ? <Text style={styles.success}>{notice}</Text> : null}
          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Pressable style={styles.button} onPress={() => void handleCreate()}>
            <Text style={styles.buttonText}>Create Sandbox Order</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Payment History &amp; Live Events ({recentEvents.length})</Text>
          <TextInput
            style={styles.input}
            value={search}
            onChangeText={setSearch}
            placeholder="Search order ID or note..."
          />
          {payments.length === 0 ? (
            <Text style={styles.empty}>No sandbox payments recorded yet.</Text>
          ) : (
            payments.map((p) => (
              <View key={p.id} style={styles.item}>
                <Text style={styles.itemTitle}>
                  {formatMinorInr(p.amount_minor)} • {p.payment_method} ({p.payment_status})
                </Text>
                <Text style={styles.itemMeta}>
                  {p.is_sandbox ? "[SANDBOX] " : ""}
                  {p.provider_order_id}
                </Text>
                {p.payment_status === "created" ? (
                  <View style={styles.row}>
                    <Pressable style={styles.smallBtn} onPress={() => void handleVerify(p.id, "captured")}>
                      <Text style={styles.buttonText}>Capture</Text>
                    </Pressable>
                    <Pressable style={styles.secondaryBtn} onPress={() => void handleVerify(p.id, "failed")}>
                      <Text style={styles.buttonText}>Fail</Text>
                    </Pressable>
                  </View>
                ) : null}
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
  subtitle: { fontSize: 13, color: "#64748b", marginBottom: 14 },
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 14, borderWidth: 1, borderColor: "#e2e8f0", marginBottom: 14 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 8, color: "#0f172a" },
  label: { fontSize: 13, fontWeight: "600", color: "#334155", marginTop: 8, marginBottom: 4 },
  input: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 14 },
  row: { flexDirection: "row", flexWrap: "wrap", gap: 6, marginTop: 6 },
  chip: { paddingHorizontal: 10, paddingVertical: 6, borderRadius: 999, borderWidth: 1, borderColor: "#cbd5e1" },
  chipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  chipText: { fontSize: 12, color: "#334155" },
  chipTextActive: { color: "#fff", fontWeight: "600" },
  button: { backgroundColor: "#2563eb", paddingVertical: 11, borderRadius: 10, alignItems: "center", marginTop: 12 },
  smallBtn: { backgroundColor: "#16a34a", paddingVertical: 6, paddingHorizontal: 10, borderRadius: 8 },
  secondaryBtn: { backgroundColor: "#475569", paddingVertical: 6, paddingHorizontal: 10, borderRadius: 8 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 13 },
  item: { paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 12, color: "#64748b", marginTop: 2 },
  empty: { color: "#64748b", marginTop: 10, fontSize: 13 },
  success: { color: "#166534", marginTop: 8, fontSize: 13 },
  error: { color: "#b91c1c", marginTop: 8, fontSize: 13 },
});

