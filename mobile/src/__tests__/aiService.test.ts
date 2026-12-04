import { describe, expect, it, vi } from "vitest";
import { mobileAiService } from "../services/aiService";

describe("mobileAiService", () => {
  it("classifies expense descriptions and handles insufficient forecast data", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            predicted_category: "Food",
            confidence: 0.89,
            classification_source: "ml",
            explanation: "Matched groceries",
            model_version: "1.0.0",
            disclaimer: "Assistive only.",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            insufficient_data: true,
            message: "Insufficient historical data for expense forecasting.",
            predicted_total_minor: null,
            lower_bound_minor: null,
            upper_bound_minor: null,
            explanation: "Need 14 days.",
            disclaimer: "Assistive only.",
          }),
          { status: 200 }
        )
      );

    const cls = await mobileAiService.classifyExpense(
      "jwt",
      { description: "Fresh groceries" },
      fetchMock as unknown as typeof fetch,
      "http://localhost:8000/api/v1"
    );
    expect(cls.predicted_category).toBe("Food");
    expect(cls.confidence).toBe(0.89);

    const fcst = await mobileAiService.getExpenseForecast(
      "jwt",
      30,
      fetchMock as unknown as typeof fetch,
      "http://localhost:8000/api/v1"
    );
    expect(fcst.insufficient_data).toBe(true);
    expect(fcst.predicted_total_minor).toBeNull();
  });
});

