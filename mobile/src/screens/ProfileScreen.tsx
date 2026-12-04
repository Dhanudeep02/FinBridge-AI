import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { useMobileRealtime } from "../context/RealtimeContext";
import { mobileAuthService } from "../services/authService";
import { getApiBaseUrl } from "../services/healthService";
import type { BusinessInvitation, Organization, SupportedLanguage } from "../types/auth";

export function ProfileScreen() {
  const { user, accessToken, logout, refreshProfile } = useMobileAuth();
  const { status: wsStatus } = useMobileRealtime();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [language, setLanguage] = useState<SupportedLanguage>(
    (user?.preferred_language as SupportedLanguage) ?? "en"
  );
  const [orgName, setOrgName] = useState("");
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [invites, setInvites] = useState<BusinessInvitation[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setFullName(user.full_name);
      setPhone(user.phone ?? "");
      setLanguage((user.preferred_language as SupportedLanguage) ?? "en");
    }
  }, [user]);

  const loadOrgs = useCallback(async () => {
    if (!accessToken) return;
    try {
      const [orgList, inviteList] = await Promise.all([
        mobileAuthService.listOrganizations(accessToken),
        mobileAuthService.listMyInvitations(accessToken),
      ]);
      setOrgs(orgList);
      setInvites(inviteList);
    } catch {
      // Handled gracefully
    }
  }, [accessToken]);

  useEffect(() => {
    void loadOrgs();
  }, [loadOrgs]);

  const handleSaveProfile = async () => {
    if (!accessToken) return;
    setNotice(null);
    setError(null);
    try {
      await mobileAuthService.updateProfile(accessToken, {
        full_name: fullName.trim(),
        phone: phone.trim() || null,
      });
      await mobileAuthService.updateLanguage(accessToken, language);
      await refreshProfile();
      setNotice("Profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  };

  const handleCreateOrg = async () => {
    if (!accessToken || !orgName.trim()) return;
    setError(null);
    try {
      await mobileAuthService.createOrganization(accessToken, {
        name: orgName.trim(),
        business_type: "retail",
        currency: "INR",
      });
      setOrgName("");
      await Promise.all([loadOrgs(), refreshProfile()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create organization");
    }
  };

  const handleAcceptInvite = async (invitationId: string) => {
    if (!accessToken) return;
    try {
      await mobileAuthService.acceptInvitation(accessToken, invitationId);
      await Promise.all([loadOrgs(), refreshProfile()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to accept invitation");
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Profile &amp; Workspaces</Text>
        <Text style={styles.subtitle}>
          {user?.email} • Role: {user?.platform_role}
        </Text>

        <View style={styles.card}>
          <Text style={styles.label}>Full Name</Text>
          <TextInput style={styles.input} value={fullName} onChangeText={setFullName} />

          <Text style={styles.label}>Phone</Text>
          <TextInput style={styles.input} value={phone} onChangeText={setPhone} />

          <Text style={styles.label}>Language ({language.toUpperCase()})</Text>
          <View style={styles.row}>
            {(["en", "hi", "te"] as SupportedLanguage[]).map((code) => (
              <Pressable
                key={code}
                style={[styles.chip, language === code && styles.chipActive]}
                onPress={() => setLanguage(code)}
              >
                <Text style={[styles.chipText, language === code && styles.chipTextActive]}>
                  {code.toUpperCase()}
                </Text>
              </Pressable>
            ))}
          </View>

          {notice ? <Text style={styles.success}>{notice}</Text> : null}
          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Pressable style={styles.button} onPress={() => void handleSaveProfile()}>
            <Text style={styles.buttonText}>Save Profile</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Organizations ({orgs.length})</Text>
          {orgs.map((org) => (
            <View key={org.id} style={styles.listItem}>
              <Text style={styles.itemTitle}>{org.name}</Text>
              <Text style={styles.itemMeta}>
                Role: {org.caller_role} • {org.business_type}
              </Text>
            </View>
          ))}

          {invites.map((inv) => (
            <View key={inv.id} style={styles.listItem}>
              <Text style={styles.itemTitle}>
                Invite: {inv.organization_name ?? "Organization"} ({inv.role})
              </Text>
              <Pressable
                style={styles.smallButton}
                onPress={() => void handleAcceptInvite(inv.id)}
              >
                <Text style={styles.buttonText}>Accept Invite</Text>
              </Pressable>
            </View>
          ))}

          <Text style={styles.label}>Create Business Organization</Text>
          <TextInput
            style={styles.input}
            value={orgName}
            onChangeText={setOrgName}
            placeholder="Organization name"
          />
          <Pressable style={styles.button} onPress={() => void handleCreateOrg()}>
            <Text style={styles.buttonText}>Create Organization</Text>
          </Pressable>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>App Settings &amp; Diagnostics</Text>
          <Text style={styles.itemMeta}>WebSocket Status: {wsStatus}</Text>
          <Text style={styles.itemMeta}>API Endpoint: {getApiBaseUrl()}</Text>
          <Text style={styles.itemMeta}>Active Language: {language.toUpperCase()}</Text>
        </View>

        <Pressable style={styles.logoutButton} onPress={() => void logout()}>
          <Text style={styles.buttonText}>Logout</Text>
        </Pressable>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f8fafc" },
  container: { padding: 20 },
  title: { fontSize: 22, fontWeight: "700", color: "#0f172a" },
  subtitle: { fontSize: 13, color: "#64748b", marginTop: 4, marginBottom: 16 },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    marginBottom: 16,
  },
  sectionTitle: { fontSize: 16, fontWeight: "700", color: "#0f172a", marginBottom: 8 },
  label: { fontSize: 13, fontWeight: "600", color: "#334155", marginBottom: 4, marginTop: 10 },
  input: {
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
  },
  row: { flexDirection: "row", gap: 8, marginTop: 4 },
  chip: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: "#cbd5e1",
  },
  chipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  chipText: { fontSize: 12, color: "#334155" },
  chipTextActive: { color: "#ffffff", fontWeight: "600" },
  listItem: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 12, color: "#64748b" },
  success: { color: "#166534", marginTop: 10, fontSize: 13 },
  error: { color: "#b91c1c", marginTop: 10, fontSize: 13 },
  button: {
    backgroundColor: "#2563eb",
    paddingVertical: 12,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 14,
  },
  smallButton: {
    backgroundColor: "#2563eb",
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    alignItems: "center",
    marginTop: 6,
  },
  logoutButton: {
    backgroundColor: "#334155",
    paddingVertical: 12,
    borderRadius: 10,
    alignItems: "center",
    marginBottom: 24,
  },
  buttonText: { color: "#ffffff", fontWeight: "600", fontSize: 14 },
});

