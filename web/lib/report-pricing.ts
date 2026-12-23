// Proposed service fees, excluding GST where applicable. No checkout is open.
export const valuationTiers = [
  { label: "Small business", turnover: "Annual turnover under NZ$2m", price: 1995, from: false },
  { label: "Medium business", turnover: "Annual turnover NZ$2m–$10m", price: 2995, from: false },
  { label: "Larger business", turnover: "Annual turnover over NZ$10m", price: 3995, from: true },
] as const;

export const creditPaperPrice = 1495;
export const formatPrice = (price: number) => price.toLocaleString("en-NZ");
