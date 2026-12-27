import { Check, Clock } from 'lucide-react'
import { Card } from '../../components/ui/Card.jsx'
import Badge from '../../components/ui/Badge.jsx'
import { useApi } from '../../lib/useApi.js'

const STEPS = ['Submitted', 'In progress', 'Resolved', 'Closed']
// DB status -> index of the current step
const STEP = { open: 0, in_progress: 1, resolved: 2, closed: 3, cancelled: 0 }
const LABEL = { open: 'Open', in_progress: 'In progress', resolved: 'Resolved', closed: 'Closed', cancelled: 'Cancelled' }
const TONE = { open: 'amber', in_progress: 'indigo', resolved: 'emerald', closed: 'zinc', cancelled: 'rose' }

export default function MyTickets() {
  // GET /user/v1/tickets
  const { data: res, loading, error } = useApi('/user/v1/tickets')
  const tickets = res?.data ?? []

  if (loading) return <p className="text-sm text-zinc-500">Loading your tickets…</p>
  if (error) return <p className="text-sm text-rose-600" role="alert">{error}</p>
  if (tickets.length === 0) return <Card className="text-center text-sm text-zinc-500">You’re all caught up. No open maintenance requests for this unit.</Card>

  return (
    <div className="space-y-4">
      {tickets.map((t) => {
        const step = STEP[t.status] ?? 0
        return (
          <Card key={t.ticket_id}>
            <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-zinc-500">
              <Badge tone={TONE[t.status]}>{LABEL[t.status] ?? t.status}</Badge>
              <span className="font-mono">{String(t.ticket_id).slice(0, 8).toUpperCase()}</span>
              <span className="capitalize">· {t.category}</span>
              {t.urgency && <span className="capitalize">· {t.urgency}</span>}
            </div>
            <h2 className="text-lg font-semibold">{t.issue_description}</h2>
            <p className="mb-3 text-sm text-zinc-500">Submitted {new Date(t.created_at).toLocaleString()}</p>
            {t.status === 'cancelled'
              ? <p className="mb-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">This request was cancelled. Contact your property team if you still need help.</p>
              : t.repair_date
                ? <p className="mb-4 rounded-lg bg-indigo-50 p-3 text-sm text-indigo-700">Repair scheduled: {new Date(t.repair_date).toLocaleString()}</p>
                : <p className="mb-4 text-sm text-zinc-500">Your property manager is reviewing the repair.</p>}
            {t.status !== 'cancelled' && (
              <ol className="space-y-3">
                {STEPS.map((s, i) => (
                  <li key={s} className="flex items-center gap-3 text-sm">
                    <span className={`grid h-6 w-6 place-items-center rounded-full ${i < step ? 'bg-indigo-600 text-white' : i === step ? 'border-2 border-indigo-600 text-indigo-600' : 'border border-zinc-300'}`}>
                      {i < step ? <Check size={14} /> : i === step ? <Clock size={12} /> : null}
                    </span>
                    <span className={i > step ? 'text-zinc-400' : ''}>{s}</span>
                  </li>
                ))}
              </ol>
            )}
          </Card>
        )
      })}
    </div>
  )
}
