import { useState } from "react";
import { ActivityIndicator, Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import { StatusBar } from "expo-status-bar";
import { MobileAuthProvider, useMobileAuth } from "./context/AuthContext";
import { MobileRealtimeProvider, useMobileRealtime } from "./context/RealtimeContext";
import { AiInsightsScreen } from "./screens/AiInsightsScreen";
import { BusinessScreen } from "./screens/BusinessScreen";
import { ExpensesScreen } from "./screens/ExpensesScreen";
import { FinanceScreen } from "./screens/FinanceScreen";
import { HomeScreen } from "./screens/HomeScreen";
import { InclusionScreen } from "./screens/InclusionScreen";
import { LoginScreen } from "./screens/LoginScreen";
import { PaymentsScreen } from "./screens/PaymentsScreen";
import { ProfileScreen } from "./screens/ProfileScreen";
import { RegisterScreen } from "./screens/RegisterScreen";
import { TransactionsScreen } from "./screens/TransactionsScreen";

type TabKey =
  | "home"
  | "transactions"
  | "payments"
  | "finance"
  | "expenses"
  | "business"
  | "inclusion"
  | "ai"
  | "profile";

const TABS: { key: TabKey; label: string }[] = [
  { key: "home", label: "Home" },
  { key: "transactions", label: "Txns" },
  { key: "payments", label: "Pay" },
  { key: "finance", label: "Finance" },
  { key: "expenses", label: "Expenses" },
  { key: "business", label: "Business" },
  { key: "inclusion", label: "Learn" },
  { key: "ai", label: "AI" },
  { key: "profile", label: "Profile" },
];

function MobileNavigator() {
  const { isAuthenticated, loading } = useMobileAuth();
  const { status: wsStatus, lastEvent } = useMobileRealtime();
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [activeTab, setActiveTab] = useState<TabKey>("home");

  if (loading) {
    return (
      <SafeAreaView style={styles.centered}>
        <ActivityIndicator size="large" color="#2563eb" />
        <Text style={styles.loadingText}>Restoring secure session...</Text>
      </SafeAreaView>
    );
  }

  if (!isAuthenticated) {
    return authMode === "login" ? (
      <LoginScreen onSwitchToRegister={() => setAuthMode("register")} />
    ) : (
      <RegisterScreen onSwitchToLogin={() => setAuthMode("login")} />
    );
  }

  const wsLabel =
    wsStatus === "connected"
      ? "Live WS Connected"
      : wsStatus === "reconnecting"
        ? "WS Reconnecting..."
        : wsStatus === "connecting"
          ? "WS Connecting..."
          : "WS Disconnected";

  return (
    <View style={styles.root}>
      <SafeAreaView style={styles.statusBanner}>
        <Text style={styles.statusText}>{wsLabel}</Text>
        {lastEvent ? (
          <Text style={styles.statusEvent}>
            {lastEvent.source.toUpperCase()}: {lastEvent.event_type}
          </Text>
        ) : null}
      </SafeAreaView>
      <View style={styles.content}>
        {activeTab === "home" ? <HomeScreen onNavigateTab={setActiveTab} /> : null}
        {activeTab === "transactions" ? <TransactionsScreen /> : null}
        {activeTab === "payments" ? <PaymentsScreen /> : null}
        {activeTab === "finance" ? <FinanceScreen /> : null}
        {activeTab === "expenses" ? <ExpensesScreen /> : null}
        {activeTab === "business" ? <BusinessScreen /> : null}
        {activeTab === "inclusion" ? <InclusionScreen /> : null}
        {activeTab === "ai" ? <AiInsightsScreen /> : null}
        {activeTab === "profile" ? <ProfileScreen /> : null}
      </View>
      <View style={styles.tabBarWrap}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.tabBar}>
          {TABS.map((tab) => (
            <Pressable
              key={tab.key}
              accessibilityRole="tab"
              accessibilityState={{ selected: activeTab === tab.key }}
              style={[styles.tabButton, activeTab === tab.key && styles.tabButtonActive]}
              onPress={() => setActiveTab(tab.key)}
            >
              <Text style={[styles.tabText, activeTab === tab.key && styles.tabTextActive]}>
                {tab.label}
              </Text>
            </Pressable>
          ))}
        </ScrollView>
      </View>
    </View>
  );
}

export default function App() {
  return (
    <MobileAuthProvider>
      <MobileRealtimeProvider>
        <MobileNavigator />
        <StatusBar style="dark" />
      </MobileRealtimeProvider>
    </MobileAuthProvider>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#f8fafc" },
  statusBanner: {
    backgroundColor: "#0f172a",
    paddingHorizontal: 14,
    paddingVertical: 6,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  statusText: { color: "#86efac", fontSize: 12, fontWeight: "600" },
  statusEvent: { color: "#cbd5e1", fontSize: 11 },
  content: { flex: 1 },
  centered: { flex: 1, justifyContent: "center", alignItems: "center", backgroundColor: "#f8fafc" },
  loadingText: { marginTop: 12, color: "#475569", fontSize: 14 },
  tabBarWrap: {
    borderTopWidth: 1,
    borderTopColor: "#e2e8f0",
    backgroundColor: "#ffffff",
  },
  tabBar: { flexDirection: "row", paddingHorizontal: 6 },
  tabButton: { paddingVertical: 13, paddingHorizontal: 14, alignItems: "center" },
  tabButtonActive: { borderTopWidth: 2, borderTopColor: "#2563eb" },
  tabText: { fontSize: 13, color: "#64748b", fontWeight: "600" },
  tabTextActive: { color: "#2563eb" },
});
