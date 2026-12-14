function findBest(restaurants, getValue, direction) {
  return restaurants.reduce((best, restaurant) => {
    const value = getValue(restaurant);
    if (!Number.isFinite(value)) return best;

    if (!best) return restaurant;

    const bestValue = getValue(best);
    const isBetter = direction === "higher" ? value > bestValue : value < bestValue;
    return isBetter ? restaurant : best;
  }, null);
}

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

export default function FoodComparison({ restaurants = [], bestValueId = null }) {
  if (restaurants.length === 0) return null;

  const bestRating = findBest(restaurants, (item) => item.rating, "higher");
  const lowestTotal = findBest(restaurants, (item) => item.estimated_total, "lower");
  const fastestDelivery = findBest(restaurants, (item) => item.delivery_minutes, "lower");
  const bestValue = restaurants.find((item) => item.menu_item_id === bestValueId) ?? null;

  const rows = [
    {
      label: "Restaurant rating",
      value: (item) =>
        Number.isFinite(item.rating) ? `${item.rating} ★` : "Not available",
      winner: bestRating,
    },
    {
      label: "Food rating",
      value: (item) =>
        Number.isFinite(item.food_rating) ? `${item.food_rating} ★` : "Not available",
    },
    {
      label: "Review count",
      value: (item) =>
        item.review_count == null ? "Not available" : item.review_count,
    },
    { label: "Food price", value: (item) => formatRupees(item.item_price) },
    { label: "Delivery fee", value: (item) => formatRupees(item.delivery_fee) },
    { label: "Other charges", value: (item) => formatRupees(item.other_charges) },
    {
      label: "Estimated total",
      value: (item) => formatRupees(item.estimated_total),
      winner: lowestTotal,
    },
    {
      label: "Budget status",
      value: (item) => item.budget_status.replaceAll("_", " "),
    },
    {
      label: "Delivery time",
      value: (item) =>
        Number.isFinite(item.delivery_minutes)
          ? `${item.delivery_minutes} min`
          : "Not available",
      winner: fastestDelivery,
    },
  ];

  return (
    <section className="comparison" id="recommendations">
      <div className="section-heading">
        <div>
          <span className="eyebrow">SIDE-BY-SIDE</span>
          <h2>Compare restaurants</h2>
        </div>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Feature</th>
              {restaurants.map((item) => (
                <th scope="col" key={item.menu_item_id}>
                  {item.food} · {item.restaurant}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.label}>
                <th scope="row">{row.label}</th>
                {restaurants.map((item) => (
                  <td
                    className={row.winner === item || (row.label === "Estimated total" && bestValue === item) ? "winner" : ""}
                    key={`${row.label}-${item.menu_item_id}`}
                  >
                    {row.value(item)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="badges">
        {bestRating && <span>★ Best rating: {bestRating.restaurant}</span>}
        {lowestTotal && <span>₹ Lowest price: {lowestTotal.restaurant}</span>}
        {fastestDelivery && <span>⚡ Fastest: {fastestDelivery.restaurant}</span>}
        {bestValue && <span className="best-value-badge">✦ Best value: {bestValue.restaurant}</span>}
      </div>
      <p className="unverified">
        Recommendation scores are calculated from available Supabase data.
        Missing ratings, review counts, charges, and delivery times are not invented.
      </p>
    </section>
  );
}