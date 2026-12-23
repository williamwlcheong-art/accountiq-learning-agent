# Methodology and primary sources

Reviewed on 2 October 2026. These notes explain the model's decisions; dataset values belong in the versioned source registry, not in this skill.

## Total risk and financing

[Damodaran: Total Beta in Practice, slides 6–9](https://pages.stern.nyu.edu/~adamodar/pdfiles/blog/TotalBetaInPractice.pdf) derives total unlevered beta from the business's market unlevered beta divided by its market correlation. It then relevers for the chosen capital structure before computing equity cost and weighted capital cost. A target or industry market-value financing ratio can be used; book equity is not a substitute for market equity.

With decimal rates and a reviewed market-value debt/equity ratio:

```
total_beta_U = market_beta_U / correlation
total_beta_L = total_beta_U * (1 + (1 - tax_rate) * debt_to_equity)
cost_of_equity = risk_free_rate + total_beta_L * equity_risk_premium
debt_weight = debt_to_equity / (1 + debt_to_equity)
WACC = cost_of_equity * (1 - debt_weight)
       + current_cost_of_debt * (1 - tax_rate) * debt_weight
```

The relevering expression uses the conventional negligible-debt-beta approximation. With a stated zero-debt financing convention, the unlevered operating rate is `risk_free_rate + total_beta_U * equity_risk_premium`. Do not mix percent inputs and decimal rates.

## Investor premise and beta near one

[Damodaran: private-company equity cost](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/valquestions/totalbeta.htm) makes the total-risk adjustment depend on the owner or buyer's diversification. Market beta can be appropriate for a diversified buyer or IPO; the mere absence of a listing does not require a particular numerical beta.

The [January 2026 US total-beta table](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/totalbeta.html) includes total unlevered betas of 0.77 for Rubber & Tires and 0.97 for Utility (General). These illustrate why a floor above one is invalid; they are not substitute inputs for the supplied Australia/NZ/Canada dataset.

## Dataset and terminal assumptions

[Damodaran: dataset breakdown](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/databreakdown.html) explains the trade-off between broad sectors and small samples, links the industry-membership catalogue, and identifies Australia, New Zealand and Canada as one regional population. A company classified in that region can operate elsewhere.

[Damodaran: terminal reinvestment](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/valquestions/termvalueexreturns.htm) links sustainable growth to reinvestment and return on capital. When used, `terminal_reinvestment_rate = terminal_growth / terminal_ROIC` makes the cash-flow cost of growth explicit. Do not quietly increase perpetual growth while leaving its required investment unchanged.

## Collision-repair mapping evidence

The [AMA FY25 annual report](https://amagroupltd.com/wp-content/uploads/2025/08/FY25-Annual-Report.pdf), published in August 2025, describes passenger/heavy-vehicle collision repairs and related services in Australia/NZ (printed pages 10–11). The [Boyd 2024 annual report](https://s25.q4cdn.com/123825503/files/doc_financials/2024/ar/BGSI-Annual-Report-2024-FINAL.pdf), with March 2025 filings, describes collision repair, auto glass and related services in Canada/US (printed page 7). When their membership is verified in the matching `indname` snapshot, these activities support a repair-business mapping to Business & Consumer Services. The selected sector remains broader than collision repair and these large listed groups are not identical to an owner-operated workshop.
