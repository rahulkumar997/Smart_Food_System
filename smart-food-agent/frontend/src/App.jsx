import { lazy, Suspense, useState } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes } from "react-router-dom";
import "./styles.css";
import BudgetFilter from "./components/BudgetFilter.jsx";
import FoodComparison from "./components/FoodComparison.jsx";
import Recommendation from "./components/Recommendation.jsx";
import SupportChat from "./components/SupportChat.jsx";

const Auth = lazy(() => import("./pages/auth.jsx"));
const ProtectedRoute = lazy(() => import("./components/ProtectedRouts.jsx"));

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function rupees(value) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return "Not available";
  }

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value);
}

function FoodSearchPage() {
  const [form, setForm] = useState({
    food: "",
    location: "",
    budget: "",
    preferences: "",
    strict_total_budget: true,
  });
  const [results, setResults] = useState([]);
  const [recommendation, setRecommendation] = useState(null);
  const [recommendationExplanation, setRecommendationExplanation] = useState("");
  const [selectedFood, setSelectedFood] = useState(null);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function search(event) {
    event.preventDefault();
    setError("");
    setResults([]);
    setRecommendation(null);
    setRecommendationExplanation("");
    setSelectedFood(null);
    setLoading(true);
    setSearched(true);

    try {
      const response = await fetch(`${API_URL}/compare-food`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          food_name: form.food.trim(),
          location: form.location.trim(),
          max_budget: form.budget ? Number(form.budget) : null,
          strict_total_budget: form.strict_total_budget,
          preferences: form.preferences
            .split(",")
            .map((preference) => preference.trim())
            .filter(Boolean),
          max_results: 5,
        }),
      });

      const payload = await response.json().catch(() => null);
      if (!response.ok) {
        throw new Error(
          payload?.detail || `Search failed with HTTP ${response.status}.`
        );
      }

      if (!Array.isArray(payload?.results)) {
        throw new Error("The search API returned an unexpected response.");
      }

      setResults(payload.results);
      setRecommendation(payload.recommendation);
      setRecommendationExplanation(payload.recommendation_explanation || "");
    } catch (requestError) {
      setResults([]);
      setError(
        requestError instanceof TypeError
          ? `Could not reach the backend at ${API_URL}. Start FastAPI and check its CORS settings.`
          : requestError.message || "The search request failed."
      );
    } finally {
      setLoading(false);
    }
  }

  function updateField(event) {
    const { name, value, type, checked } = event.target;
    setForm({ ...form, [name]: type === "checkbox" ? checked : value });
  }

  return (
    <div className="app">
      <header className="navbar">
        <button className="brand" type="button" onClick={() => window.scrollTo(0, 0)}>
          <span className="brand-mark">S</span>
          <span><strong>SmartBite</strong> AI</span>
        </button>
        <nav aria-label="Primary navigation">
          <a className="active" href="#home">Home</a>
          <a href="#restaurants">Explore Restaurants</a>
          <a href="#recommendations">My Recommendations</a>
          <Link className="profile" to="/login">Login / Profile</Link>
        </nav>
      </header>

      <main>
        <section className="hero" id="home">
          <div className="hero-copy">
            <span className="eyebrow">SMARTER FOOD CHOICES</span>
            <h1>Find the Best Food <em>Within Your Budget</em></h1>
            <p>Let AI compare restaurants, prices and ratings for you.</p>
          </div>
          <div className="hero-art" aria-label="Food themed illustration">
            <div className="plate"><span>🥗</span></div>
          </div>
        </section>

        <form className="search-card" onSubmit={search}>
          <label>
            <span>Food name or cuisine</span>
            <input name="food" value={form.food} onChange={updateField} placeholder="Try chicken biryani" required />
          </label>
          <label>
            <span>Delivery location</span>
            <input name="location" value={form.location} onChange={updateField} placeholder="Enter your location" required />
          </label>
          <BudgetFilter value={form.budget} onChange={updateField} />
          <button className="search-button" type="submit" disabled={loading}>
            {loading ? "Searching..." : "Search Food"}
          </button>
          <div className="search-extras">
            <label>
              <span>Food preferences (comma separated)</span>
              <input
                name="preferences"
                value={form.preferences}
                onChange={updateField}
                placeholder="e.g. spicy, vegetarian"
              />
            </label>
            <label className="strict-budget">
              <input
                name="strict_total_budget"
                type="checkbox"
                checked={form.strict_total_budget}
                onChange={updateField}
              />
              <span>Budget includes delivery and other charges</span>
            </label>
          </div>
        </form>

        {error && <div className="state error" role="alert">{error}</div>}

        {searched && !loading && !error && results.length === 0 && (
          <div className="state">No matching food records found in Supabase. Try another dish or location, or check that restaurant and menu records have been added.</div>
        )}

        {results.length > 0 && (
          <>
            <Recommendation
              recommendation={recommendation}
              explanation={recommendationExplanation}
              onSelect={setSelectedFood}
            />

            <section className="results" id="restaurants">
              <div className="section-heading">
                <div>
                  <span className="eyebrow">YOUR RESULTS</span>
                  <h2>Best matches for you</h2>
                </div>
                <span className="demo-tag">Supabase data</span>
              </div>

              <div className="restaurant-grid">
                {results.map((item) => (
                  <article className="restaurant-card" key={item.menu_item_id}>
                    <div className="food-image">
                      {item.image_url ? (
                        <img src={item.image_url} alt={item.food} loading="lazy" />
                      ) : (
                        <span aria-label="Food image unavailable" role="img">🍽️</span>
                      )}
                    </div>
                    <div className="card-body">
                      {item.menu_item_id === recommendation?.menu_item_id && (
                        <span className="best-value-badge card-best-value">✦ Best Value</span>
                      )}
                      <div className="card-title">
                        <div>
                          <h3>{item.restaurant}</h3>
                          <p>{item.food}</p>
                        </div>
                        <span className="rating">
                          {item.comparison_score == null || !Number.isFinite(Number(item.comparison_score))
                            ? "—"
                            : `${Number(item.comparison_score).toFixed(0)} / 100`}
                        </span>
                      </div>
                      <p className="reviews">
                        Restaurant rating: {item.rating == null ? "Not available" : `${"★".repeat(Math.round(item.rating))} ${item.rating}/5`}
                        {item.food_rating == null ? "" : ` · Food ${item.food_rating}/5`}
                      </p>
                      <p className="reviews">
                        {item.review_count == null ? "Restaurant review count unavailable" : `${item.review_count} restaurant reviews`}
                        {item.food_review_count == null ? "" : ` · ${item.food_review_count} food reviews`}
                        {item.location ? ` · ${item.location}` : ""}
                      </p>
                      <div className="facts">
                        <div><span>Food price</span><strong>{rupees(item.item_price)}</strong></div>
                        <div><span>Delivery fee</span><strong>{rupees(item.delivery_fee)}</strong></div>
                        <div><span>Other charges</span><strong>{rupees(item.other_charges)}</strong></div>
                        <div><span>Delivery time</span><strong>{item.delivery_minutes == null ? "Not available" : `${item.delivery_minutes} min`}</strong></div>
                      </div>
                      <div className="total">
                        <span>Estimated total</span>
                        <strong>{rupees(item.estimated_total)}</strong>
                      </div>
                      <p className={`budget-status ${item.budget_status}`}>
                        {item.budget_status === "within_budget" ? "Within total budget" :
                          item.budget_status === "item_only_within_budget" ? "Item fits; total exceeds budget" :
                            item.budget_status === "total_unknown" ? "Total unknown: fees missing" :
                              "Budget not applied"}
                      </p>
                      <p className="unverified">
                        {item.price_verified && item.charges_verified
                          ? "Item price and charges marked verified"
                          : "Some price or charge data is unverified"}
                      </p>
                      <button
                        className="select-food-button"
                        type="button"
                        onClick={() => setSelectedFood(item)}
                      >
                        Select Food
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </section>

            {selectedFood && (
              <div className="state selection-state" role="status">
                Selected {selectedFood.food} at {selectedFood.restaurant}.
              </div>
            )}
            <FoodComparison
              restaurants={results}
              bestValueId={recommendation?.menu_item_id}
            />
          </>
        )}
      </main>
      <SupportChat />
    </div>
  );
}

export default function App() {
  if (
    !import.meta.env.VITE_SUPABASE_URL ||
    !import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
  ) {
    return (
      <main className="state error" role="alert">
        <h1>Supabase setup required</h1>
        <p>
          Add your Supabase project URL and publishable key to{" "}
          <code>frontend/.env.local</code>:
        </p>
        <pre>
          VITE_SUPABASE_URL=https://your-project.supabase.co
          {"\n"}VITE_SUPABASE_PUBLISHABLE_KEY=your-publishable-key
        </pre>
        <p>Restart the Vite server after saving the file.</p>
      </main>
    );
  }

  return (
    <BrowserRouter>
      <Suspense fallback={<main className="state">Loading page…</main>}>
        <Routes>
          <Route path="/login" element={<Auth />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <FoodSearchPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}