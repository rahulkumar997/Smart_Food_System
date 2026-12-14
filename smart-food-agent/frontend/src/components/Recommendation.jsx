function formatRupees(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "Not available";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

function formatRating(value, reviewCount) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "Rating not available";
  }

  const stars = "★".repeat(Math.round(Number(value)));
  const reviews =
    reviewCount === null || reviewCount === undefined
      ? "review count unavailable"
      : `${reviewCount} reviews`;

  return `${stars} ${Number(value).toFixed(1)} / 5 · ${reviews}`;
}

export default function Recommendation({
  recommendation,
  explanation = "",
  onSelect,
}) {
  if (!recommendation) return null;

  const score = Number(recommendation.comparison_score);
  const hasScore = Number.isFinite(score);

  return (
    <section className="recommendation-card" aria-labelledby="recommendation-title">
      <div>
        <span className="best-value-badge">BEST VALUE</span>
        <h2 id="recommendation-title">
          Recommended: {recommendation.food} at {recommendation.restaurant}
        </h2>
        <p>
          {recommendation.recommendation_reason ||
            "This option ranked highest using the available restaurant and menu data."}
        </p>
        <p className="reviews">
          Restaurant: {formatRating(recommendation.rating, recommendation.review_count)}
          {recommendation.food_rating == null
            ? ""
            : ` · Food: ${formatRating(
                recommendation.food_rating,
                recommendation.food_review_count
              )}`}
        </p>
        {explanation && (
          <p className="recommendation-explanation">{explanation}</p>
        )}
        <div className="facts">
          <div>
            <span>Food price</span>
            <strong>{formatRupees(recommendation.item_price)}</strong>
          </div>
          <div>
            <span>Delivery fee</span>
            <strong>{formatRupees(recommendation.delivery_fee)}</strong>
          </div>
          <div>
            <span>Estimated total</span>
            <strong>{formatRupees(recommendation.estimated_total)}</strong>
          </div>
          <div>
            <span>Delivery time</span>
            <strong>
              {recommendation.delivery_minutes == null
                ? "Not available"
                : `${recommendation.delivery_minutes} min`}
            </strong>
          </div>
        </div>
        {typeof onSelect === "function" && (
          <button
            className="select-food-button"
            type="button"
            onClick={() => onSelect(recommendation)}
          >
            Select recommended food
          </button>
        )}
      </div>
      <div className="recommendation-score" aria-label="Recommendation score">
        <strong>{hasScore ? score.toFixed(0) : "—"}</strong>
        <span>value score / 100</span>
      </div>
    </section>
  );
}