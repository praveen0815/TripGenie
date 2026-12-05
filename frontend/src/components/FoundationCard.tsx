interface FoundationCardProps {
  label: string
  value: string
}

export function FoundationCard({ label, value }: FoundationCardProps) {
  return (
    <div className="rounded-2xl border border-slate-200 p-5">
      <p className="text-sm font-medium text-slate-500">{label}</p>
      <p className="mt-1 font-semibold text-slate-900">{value}</p>
    </div>
  )
}
