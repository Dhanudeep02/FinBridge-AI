import { useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import type { SupportedLanguage } from "../types/auth";

interface RegisterScreenProps {
  onSwitchToLogin: () => void;
}

const LANGUAGES: { code: SupportedLanguage; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi" },
  { code: "te", label: "Telugu" },
];

export function RegisterScreen({ onSwitchToLogin }: RegisterScreenProps) {
  const { register } = useMobileAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [language, setLanguage] = useState<SupportedLanguage>("en");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    setError(null);
    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        phone: phone.trim() || undefined,
        preferred_language: language,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Create Account</Text>
        <Text style={styles.subtitle}>FinBridge AI Mobile Registration</Text>

        <View style={styles.card}>
          <Text style={styles.label}>Full Name</Text>
          <TextInput
            style={styles.input}
            value={fullName}
            onChangeText={setFullName}
            placeholder="Asha Devi"
          />

          <Text style={styles.label}>Email</Text>
          <TextInput
            style={styles.input}
            autoCapitalize="none"
            keyboardType="email-address"
            value={email}
            onChangeText={setEmail}
            placeholder="asha@example.com"
          />

          <Text style={styles.label}>Phone (Optional)</Text>
          <TextInput
            style={styles.input}
            keyboardType="phone-pad"
            value={phone}
            onChangeText={setPhone}
            placeholder="+919876543210"
          />

          <Text style={styles.label}>Preferred Language</Text>
          <View style={styles.langRow}>
            {LANGUAGES.map((item) => (
              <Pressable
                key={item.code}
                style={[styles.langChip, language === item.code && styles.langChipActive]}
                onPress={() => setLanguage(item.code)}
              >
                <Text style={[styles.langText, language === item.code && styles.langTextActive]}>
                  {item.label}
                </Text>
              </Pressable>
            ))}
          </View>

          <Text style={styles.label}>Password</Text>
          <TextInput
            style={styles.input}
            secureTextEntry
            value={password}
            onChangeText={setPassword}
            placeholder="Min 8 chars (letters + digits)"
          />

          {error ? <Text style={styles.error}>{error}</Text> : null}

          <Pressable style={styles.button} onPress={() => void handleSubmit()} disabled={submitting}>
            <Text style={styles.buttonText}>{submitting ? "Creating..." : "Register"}</Text>
          </Pressable>

          <Pressable style={styles.linkButton} onPress={onSwitchToLogin}>
            <Text style={styles.linkText}>Already have an account? Login</Text>
          </Pressable>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f8fafc" },
  container: { padding: 20 },
  title: { fontSize: 24, fontWeight: "700", color: "#0f172a" },
  subtitle: { fontSize: 14, color: "#64748b", marginTop: 4, marginBottom: 16 },
  card: {
    backgroundColor: "#ffffff",
    borderRadius: 12,
    padding: 16,
    borderWidth: 1,
    borderColor: "#e2e8f0",
  },
  label: { fontSize: 13, fontWeight: "600", color: "#334155", marginBottom: 4, marginTop: 10 },
  input: {
    borderWidth: 1,
    borderColor: "#cbd5e1",
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
    backgroundColor: "#ffffff",
  },
  langRow: { flexDirection: "row", gap: 8, marginTop: 4 },
  langChip: {
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: "#cbd5e1",
  },
  langChipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  langText: { fontSize: 13, color: "#334155" },
  langTextActive: { color: "#ffffff", fontWeight: "600" },
  error: { color: "#b91c1c", marginTop: 10, fontSize: 13 },
  button: {
    backgroundColor: "#2563eb",
    paddingVertical: 12,
    borderRadius: 10,
    alignItems: "center",
    marginTop: 16,
  },
  buttonText: { color: "#ffffff", fontWeight: "600", fontSize: 15 },
  linkButton: { marginTop: 14, alignItems: "center" },
  linkText: { color: "#2563eb", fontSize: 14, fontWeight: "500" },
});

