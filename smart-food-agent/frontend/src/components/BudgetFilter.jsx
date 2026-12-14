export default function BudgetFilter({ value, onChange }) {
  return (
    <label className="budget-filter">
      <span>Maximum budget</span>
      <div className="rupee-input">
        <span aria-hidden="true">₹</span>
        <input
          name="budget"
          type="number"
          min="1"
          step="1"
          inputMode="numeric"
          value={value}
          onChange={onChange}
          placeholder="300"
        />
      </div>
    </label>
  );
}