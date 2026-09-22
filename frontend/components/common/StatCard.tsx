type StatTone = "primary" | "secondary" | "success" | "warning" | "danger";

const TONE_CLASSES: Record<StatTone, string> = {
  primary: "text-primary",
  secondary: "text-secondary",
  success: "text-success",
  warning: "text-warning",
  danger: "text-danger",
};

export default function StatCard({
  label,
  value,
  tone = "primary",
}: {
  label: string;
  value: number | string;
  tone?: StatTone;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <div className="text-sm text-slate-500">{label}</div>
      <div className={`mt-1 text-3xl font-semibold ${TONE_CLASSES[tone]}`}>
        {value}
      </div>
    </div>
  );
}
