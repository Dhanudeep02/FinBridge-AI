import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { formatMinorInr, majorToMinor, mobileFinanceService } from "../services/financeService";
import type {
  BusinessDashboard,
  InvoiceRecord,
  NotificationItem,
  ProductRecord,
  ReminderRecord,
} from "../types/finance";

export function BusinessScreen() {
  const { accessToken, memberships } = useMobileAuth();
  const { eventVersion } = useMobileRealtime();
  const orgId = memberships[0]?.organization_id ?? null;

  const [dashboard, setDashboard] = useState<BusinessDashboard | null>(null);
  const [products, setProducts] = useState<ProductRecord[]>([]);
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [reminders, setReminders] = useState<ReminderRecord[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  const [prodName, setProdName] = useState("");
  const [prodSku, setProdSku] = useState("");
  const [prodPrice, setProdPrice] = useState("");
  const [saleQty, setSaleQty] = useState("1");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!accessToken || !orgId) return;
    try {
      const [dash, prods, invs, rems, notifs] = await Promise.all([
        mobileFinanceService.getBusinessDashboard(accessToken, orgId),
        mobileFinanceService.listProducts(accessToken, orgId),
        mobileFinanceService.listInvoices(accessToken, orgId),
        mobileFinanceService.listReminders(accessToken, orgId),
        mobileFinanceService.listNotifications(accessToken, orgId),
      ]);
      setDashboard(dash);
      setProducts(prods);
      setInvoices(invs);
      setReminders(rems);
      setNotifications(notifs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load business workspace");
    }
  }, [accessToken, orgId]);

  useEffect(() => {
    void load();
  }, [load, eventVersion]);

  if (!orgId) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.container}>
          <Text style={styles.title}>Business Automation</Text>
          <Text style={styles.subtitle}>
            Create or join an organization on the Profile tab to manage sales, invoices, and inventory.
          </Text>
        </View>
      </SafeAreaView>
    );
  }

  const handleAddProduct = async () => {
    if (!accessToken) return;
    setError(null);
    setNotice(null);
    try {
      await mobileFinanceService.createProduct(accessToken, orgId, {
        name: prodName.trim(),
        sku: prodSku.trim(),
        selling_price_minor: majorToMinor(prodPrice),
        cost_price_minor: 0,
        current_stock: 10,
        reorder_level: 5,
      });
      setProdName("");
      setProdSku("");
      setProdPrice("");
      setNotice("Product added.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add product");
    }
  };

  const handleQuickSale = async (product: ProductRecord) => {
    if (!accessToken) return;
    setError(null);
    setNotice(null);
    try {
      await mobileFinanceService.recordSale(accessToken, orgId, {
        customer_name: "Walk-in Customer",
        create_invoice: true,
        mark_paid: true,
        items: [
          {
            product_id: product.id,
            description: product.name,
            quantity: Number.parseInt(saleQty, 10) || 1,
          },
        ],
      });
      setNotice(`Sold ${product.name} & updated stock.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sale failed");
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>{dashboard?.organization_name ?? "Business Automation"}</Text>
        <Text style={styles.subtitle}>
          Revenue: {dashboard ? formatMinorInr(dashboard.total_revenue_minor) : "—"} • Sales:{" "}
          {dashboard?.sales_count ?? 0}
        </Text>

        {notice ? <Text style={styles.success}>{notice}</Text> : null}
        {error ? <Text style={styles.error}>{error}</Text> : null}

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Add Inventory Product</Text>
          <TextInput style={styles.input} value={prodName} onChangeText={setProdName} placeholder="Product name" />
          <TextInput style={styles.input} value={prodSku} onChangeText={setProdSku} placeholder="SKU (e.g. RICE-5KG)" />
          <TextInput style={styles.input} keyboardType="decimal-pad" value={prodPrice} onChangeText={setProdPrice} placeholder="Selling price (INR)" />
          <Pressable style={styles.button} onPress={() => void handleAddProduct()}>
            <Text style={styles.buttonText}>Add Product</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Inventory &amp; Quick Sale</Text>
          <TextInput style={styles.input} keyboardType="number-pad" value={saleQty} onChangeText={setSaleQty} placeholder="Sale quantity" />
          {products.map((p) => (
            <View key={p.id} style={styles.item}>
              <Text style={styles.itemTitle}>
                {p.name} ({p.sku}) — {formatMinorInr(p.selling_price_minor)}
              </Text>
              <Text style={styles.itemMeta}>
                Stock: {p.current_stock} {p.is_low_stock ? "• LOW STOCK" : ""}
              </Text>
              <Pressable style={styles.smallBtn} onPress={() => void handleQuickSale(p)}>
                <Text style={styles.buttonText}>Quick Sell</Text>
              </Pressable>
            </View>
          ))}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Invoices ({invoices.length}) &amp; Alerts ({notifications.length})</Text>
          {invoices.slice(0, 4).map((inv) => (
            <View key={inv.id} style={styles.item}>
              <Text style={styles.itemTitle}>
                {inv.invoice_number} — {formatMinorInr(inv.total_minor)} ({inv.payment_status})
              </Text>
              {inv.payment_status === "unpaid" ? (
                <Pressable
                  style={styles.smallBtn}
                  onPress={() => void mobileFinanceService.markInvoicePaid(accessToken!, orgId, inv.id).then(load)}
                >
                  <Text style={styles.buttonText}>Mark Paid</Text>
                </Pressable>
              ) : null}
            </View>
          ))}
          {reminders.map((r) => (
            <Text key={r.id} style={styles.itemMeta}>
              Reminder: {r.title} ({formatMinorInr(r.amount_minor)}) due {r.next_due_date}
            </Text>
          ))}
          {notifications.slice(0, 4).map((n) => (
            <Text key={n.id} style={styles.itemMeta}>
              Alert: {n.title} — {n.message}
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
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 14, borderWidth: 1, borderColor: "#e2e8f0", marginBottom: 14 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 8, color: "#0f172a" },
  input: { borderWidth: 1, borderColor: "#cbd5e1", borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 14, marginTop: 8 },
  button: { backgroundColor: "#2563eb", paddingVertical: 11, borderRadius: 10, alignItems: "center", marginTop: 12 },
  smallBtn: { backgroundColor: "#16a34a", paddingVertical: 6, paddingHorizontal: 10, borderRadius: 8, alignSelf: "flex-start", marginTop: 6 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 13 },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 12, color: "#64748b", marginTop: 4 },
  success: { color: "#166534", marginBottom: 8, fontSize: 13 },
  error: { color: "#b91c1c", marginBottom: 8, fontSize: 13 },
});

