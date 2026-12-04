import { useCallback, useEffect, useState } from "react";
import { Card } from "../components/common/Card";
import { StatusBadge } from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { financeService, formatMinorInr } from "../services/financeService";
import type {
  BudgetGuidance,
  GlossaryTerm,
  LiteracyLesson,
  SimpleInclusionDashboard,
} from "../types/finance";

export function InclusionPage() {
  const { accessToken, user } = useAuth();
  const [lang, setLang] = useState<string>(user?.preferred_language ?? "en");
  const [searchTerm, setSearchTerm] = useState("");
  const [simpleDash, setSimpleDash] = useState<SimpleInclusionDashboard | null>(null);
  const [guidance, setGuidance] = useState<BudgetGuidance | null>(null);
  const [lessons, setLessons] = useState<LiteracyLesson[]>([]);
  const [glossary, setGlossary] = useState<GlossaryTerm[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const [dash, guide, lessonList, glossaryList] = await Promise.all([
        financeService.getSimpleDashboard(accessToken, lang),
        financeService.getBudgetGuidance(accessToken),
        financeService.listLessons(accessToken, lang),
        financeService.listGlossary(accessToken, { lang, search: searchTerm || undefined }),
      ]);
      setSimpleDash(dash);
      setGuidance(guide);
      setLessons(lessonList);
      setGlossary(glossaryList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inclusion resources");
    } finally {
      setLoading(false);
    }
  }, [accessToken, lang, searchTerm]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  async function handleComplete(slug: string) {
    if (!accessToken) return;
    await financeService.completeLesson(accessToken, slug);
    await loadData();
  }

  return (
    <div className="fb-stack">
      <div className="fb-filter-row">
        <label className="fb-field-inline">
          <span>Language</span>
          <select value={lang} onChange={(e) => setLang(e.target.value)} aria-label="Inclusion language">
            <option value="en">English</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="te">Telugu (తెలుగు)</option>
          </select>
        </label>
      </div>

      {error ? <p className="fb-error-text">{error}</p> : null}

      <div className="fb-grid">
        <Card
          title="Simple Money Summary"
          subtitle="Clear everyday overview of your personal money"
          actions={
            simpleDash ? (
              <StatusBadge
                tone={simpleDash.money_left_minor >= 0 ? "success" : "warning"}
                label={simpleDash.status_label}
              />
            ) : null
          }
        >
          {loading || !simpleDash ? (
            <p>Loading simple summary...</p>
          ) : (
            <div className="fb-stack-sm">
              <div className="fb-kpi-grid">
                <div className="fb-kpi-card">
                  <span className="fb-kpi-label">Money In</span>
                  <strong className="fb-kpi-value">{formatMinorInr(simpleDash.money_in_minor)}</strong>
                </div>
                <div className="fb-kpi-card">
                  <span className="fb-kpi-label">Money Out</span>
                  <strong className="fb-kpi-value">{formatMinorInr(simpleDash.money_out_minor)}</strong>
                </div>
                <div className="fb-kpi-card">
                  <span className="fb-kpi-label">Money Left</span>
                  <strong className="fb-kpi-value">{formatMinorInr(simpleDash.money_left_minor)}</strong>
                </div>
              </div>
              <p>{simpleDash.plain_summary}</p>
              <p className="fb-success-text">
                <strong>Tip:</strong> {simpleDash.next_step_tip}
              </p>
            </div>
          )}
        </Card>

        <Card title="50 / 30 / 20 Budget Guide" subtitle="Educational reference based on recorded monthly income">
          {guidance ? (
            <div className="fb-stack-sm">
              <dl className="fb-meta-list">
                <div>
                  <dt>50% Needs</dt>
                  <dd>{formatMinorInr(guidance.suggested_needs_minor)}</dd>
                </div>
                <div>
                  <dt>30% Wants</dt>
                  <dd>{formatMinorInr(guidance.suggested_wants_minor)}</dd>
                </div>
                <div>
                  <dt>20% Savings</dt>
                  <dd>{formatMinorInr(guidance.suggested_savings_minor)}</dd>
                </div>
              </dl>
              <p>{guidance.guidance_note}</p>
              <p className="fb-card-subtitle">{guidance.disclaimer}</p>
            </div>
          ) : null}
        </Card>
      </div>

      <div className="fb-grid">
        <Card
          title="Financial Literacy Lessons"
          subtitle={
            simpleDash
              ? `Completed ${simpleDash.lessons_completed} of ${simpleDash.total_lessons}`
              : undefined
          }
        >
          <ul className="fb-module-list">
            {lessons.map((lesson) => (
              <li key={lesson.slug} className="fb-module-item">
                <div className="fb-row-between">
                  <strong>{lesson.title}</strong>
                  <StatusBadge
                    tone={lesson.completed ? "success" : "neutral"}
                    label={lesson.completed ? "Completed" : `${lesson.read_minutes} min`}
                  />
                </div>
                <p>{lesson.summary}</p>
                <ul>
                  {lesson.key_points.map((pt) => (
                    <li key={pt}>{pt}</li>
                  ))}
                </ul>
                {!lesson.completed ? (
                  <button
                    type="button"
                    className="fb-button"
                    onClick={() => void handleComplete(lesson.slug)}
                  >
                    Mark Lesson Complete
                  </button>
                ) : null}
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Financial Terms Glossary" subtitle="Simple explanations of everyday terms">
          <input
            type="search"
            className="fb-input-inline"
            placeholder="Search terms (e.g. Budget, Profit)..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
          <ul className="fb-module-list fb-section-block">
            {glossary.map((item) => (
              <li key={item.term} className="fb-module-item">
                <strong>{item.term}</strong>
                <span>{item.explanation}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}

