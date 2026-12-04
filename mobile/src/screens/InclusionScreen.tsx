import { useCallback, useEffect, useState } from "react";
import { Pressable, SafeAreaView, ScrollView, StyleSheet, Text, View } from "react-native";
import { useMobileAuth } from "../context/AuthContext";
import { formatMinorInr, mobileFinanceService } from "../services/financeService";
import type {
  BudgetGuidance,
  GlossaryTerm,
  LiteracyLesson,
  SimpleInclusionDashboard,
} from "../types/finance";

export function InclusionScreen() {
  const { accessToken, user } = useMobileAuth();
  const [lang, setLang] = useState<string>(user?.preferred_language ?? "en");
  const [simpleDash, setSimpleDash] = useState<SimpleInclusionDashboard | null>(null);
  const [guidance, setGuidance] = useState<BudgetGuidance | null>(null);
  const [lessons, setLessons] = useState<LiteracyLesson[]>([]);
  const [glossary, setGlossary] = useState<GlossaryTerm[]>([]);

  const load = useCallback(async () => {
    if (!accessToken) return;
    const [dash, guide, lessonList, glossaryList] = await Promise.all([
      mobileFinanceService.getSimpleDashboard(accessToken, lang),
      mobileFinanceService.getBudgetGuidance(accessToken),
      mobileFinanceService.listLessons(accessToken, lang),
      mobileFinanceService.listGlossary(accessToken, lang),
    ]);
    setSimpleDash(dash);
    setGuidance(guide);
    setLessons(lessonList);
    setGlossary(glossaryList);
  }, [accessToken, lang]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.container}>
        <Text style={styles.title}>Financial Inclusion</Text>
        <View style={styles.row}>
          {(["en", "hi", "te"] as const).map((code) => (
            <Pressable
              key={code}
              style={[styles.chip, lang === code && styles.chipActive]}
              onPress={() => setLang(code)}
            >
              <Text style={[styles.chipText, lang === code && styles.chipTextActive]}>
                {code.toUpperCase()}
              </Text>
            </Pressable>
          ))}
        </View>

        {simpleDash ? (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>Simple Summary ({simpleDash.status_label})</Text>
            <Text style={styles.itemMeta}>Money In: {formatMinorInr(simpleDash.money_in_minor)}</Text>
            <Text style={styles.itemMeta}>Money Out: {formatMinorInr(simpleDash.money_out_minor)}</Text>
            <Text style={styles.itemTitle}>Money Left: {formatMinorInr(simpleDash.money_left_minor)}</Text>
            <Text style={styles.body}>{simpleDash.plain_summary}</Text>
            <Text style={styles.tip}>Tip: {simpleDash.next_step_tip}</Text>
          </View>
        ) : null}

        {guidance ? (
          <View style={styles.card}>
            <Text style={styles.sectionTitle}>50/30/20 Budget Guide</Text>
            <Text style={styles.itemMeta}>Needs (50%): {formatMinorInr(guidance.suggested_needs_minor)}</Text>
            <Text style={styles.itemMeta}>Wants (30%): {formatMinorInr(guidance.suggested_wants_minor)}</Text>
            <Text style={styles.itemMeta}>Savings (20%): {formatMinorInr(guidance.suggested_savings_minor)}</Text>
            <Text style={styles.itemMeta}>{guidance.disclaimer}</Text>
          </View>
        ) : null}

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Literacy Lessons</Text>
          {lessons.map((lesson) => (
            <View key={lesson.slug} style={styles.item}>
              <Text style={styles.itemTitle}>{lesson.title}</Text>
              <Text style={styles.itemMeta}>{lesson.summary}</Text>
              {!lesson.completed ? (
                <Pressable
                  style={styles.smallBtn}
                  onPress={() => void mobileFinanceService.completeLesson(accessToken!, lesson.slug).then(load)}
                >
                  <Text style={styles.buttonText}>Mark Complete</Text>
                </Pressable>
              ) : (
                <Text style={styles.tip}>Completed</Text>
              )}
            </View>
          ))}
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Financial Glossary</Text>
          {glossary.map((g) => (
            <View key={g.term} style={styles.item}>
              <Text style={styles.itemTitle}>{g.term}</Text>
              <Text style={styles.itemMeta}>{g.explanation}</Text>
            </View>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f8fafc" },
  container: { padding: 16 },
  title: { fontSize: 22, fontWeight: "700", color: "#0f172a", marginBottom: 8 },
  row: { flexDirection: "row", gap: 8, marginBottom: 14 },
  chip: { paddingHorizontal: 12, paddingVertical: 6, borderRadius: 999, borderWidth: 1, borderColor: "#cbd5e1" },
  chipActive: { backgroundColor: "#2563eb", borderColor: "#2563eb" },
  chipText: { fontSize: 12, color: "#334155" },
  chipTextActive: { color: "#fff", fontWeight: "600" },
  card: { backgroundColor: "#fff", borderRadius: 12, padding: 14, borderWidth: 1, borderColor: "#e2e8f0", marginBottom: 14 },
  sectionTitle: { fontSize: 16, fontWeight: "700", marginBottom: 8, color: "#0f172a" },
  item: { paddingVertical: 8, borderBottomWidth: 1, borderBottomColor: "#f1f5f9" },
  itemTitle: { fontSize: 14, fontWeight: "600", color: "#0f172a" },
  itemMeta: { fontSize: 13, color: "#475569", marginTop: 2 },
  body: { fontSize: 13, color: "#0f172a", marginTop: 6 },
  tip: { fontSize: 12, color: "#166534", marginTop: 6, fontWeight: "600" },
  smallBtn: { backgroundColor: "#2563eb", paddingVertical: 6, paddingHorizontal: 10, borderRadius: 8, alignSelf: "flex-start", marginTop: 6 },
  buttonText: { color: "#fff", fontWeight: "600", fontSize: 12 },
});

